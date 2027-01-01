"""Asking for work, taking it, and saying how it went."""

from __future__ import annotations

import time
from pathlib import Path

from sqlalchemy import CursorResult, delete, or_, select, true, update
from sqlalchemy.exc import IntegrityError

from ..book import Book
from ..errors import RebindError
from .db import Job, open_db

LEASE = 30.0
MAX_TRIES = 4  # a job that takes its worker down this often is not given to another


class WrongState(RebindError):
    code = "wrong_state"


class Queue:
    def __init__(self, work: Path):
        self.work = work
        self.sessions = open_db(work / "rebind.db")

    def add(self, book: str, kind: str, options: dict | None = None) -> Job:
        try:
            with self.sessions.begin() as s:
                job = Job(
                    book=book,
                    kind=kind,
                    options=options or {},
                    state="queued",
                    cancel=False,
                    lease_until=0.0,
                    tries=0,
                    created=time.time(),
                )
                s.add(job)
            return job
        except IntegrityError as e:
            raise WrongState("Rebind is already working on this book.", state="running") from e

    def last(self, book: str) -> Job | None:
        with self.sessions.begin() as s:
            return s.scalars(select(Job).where(Job.book == book).order_by(Job.id.desc()).limit(1)).first()

    def cancel(self, book: str) -> Job:
        """A waiting job stops at once; a running one is asked to, and stops after the page it is on."""
        with self.sessions.begin() as s:
            job = s.scalars(select(Job).where(Job.book == book, Job.state.in_(("queued", "running")))).first()
            if not job:
                raise WrongState("Nothing is running for this book.")
            if job.state == "queued":
                job.state, job.reason, job.finished = "paused", "cancelled", time.time()
            job.cancel = True
            return job

    def forget(self, book: str) -> None:
        with self.sessions.begin() as s:
            s.execute(delete(Job).where(Job.book == book))

    # the worker's side

    def take(self, worker: str, light: bool = False) -> Job | None:
        """The oldest job that nobody has, or whose worker has gone quiet. A light worker leaves reading books to others."""
        now = time.time()
        with self.sessions.begin() as s:
            job = s.scalars(
                select(Job)
                .where(or_(Job.state == "queued", (Job.state == "running") & (Job.lease_until < now)))
                .where(Job.kind != "run" if light else true())
                .order_by(Job.kind != "run", Job.id)
                .limit(1)
            ).first()
            if not job:
                return None
            if job.tries >= MAX_TRIES:
                job.state, job.finished = "failed", now
                job.error = {"code": "worker_lost", "message": "The worker stopped several times on this book."}
                return None
            job.state, job.worker, job.lease_until, job.tries = "running", worker, now + LEASE, job.tries + 1
            return job

    def renew(self, job: int, worker: str) -> tuple[bool, bool]:
        """Keep the lease. Returns whether it is still ours, and whether somebody asked the job to stop."""
        with self.sessions.begin() as s:
            done = s.execute(
                update(Job)
                .where(Job.id == job, Job.worker == worker, Job.state == "running")
                .values(lease_until=time.time() + LEASE)
            )
            stop = s.scalar(select(Job.cancel).where(Job.id == job))
            return isinstance(done, CursorResult) and done.rowcount == 1, bool(stop)

    def hand_back(self, job: int, worker: str) -> None:
        """A worker that is closing gives its job to the next one, without it counting as a failure."""
        with self.sessions.begin() as s:
            s.execute(
                update(Job)
                .where(Job.id == job, Job.worker == worker, Job.state == "running")
                .values(state="queued", lease_until=0.0, tries=Job.tries - 1)
            )

    def finish(self, job: int, worker: str, state: str, reason: str | None = None, error: dict | None = None) -> bool:
        with self.sessions.begin() as s:
            r = s.execute(
                update(Job)
                .where(Job.id == job, Job.worker == worker, Job.state == "running")
                .values(state=state, reason=reason, error=error, finished=time.time(), lease_until=0.0)
            )
            return isinstance(r, CursorResult) and r.rowcount == 1


def state_of(book: Book, job: Job | None) -> tuple[str, str | None, dict | None]:
    """The book's state, its reason and its error. Work done from the command line after the last job counts too."""
    built, collected = book.read_json("stages", "build.json"), book.read_json("stages", "collect.json")
    if job and job.state in ("queued", "running"):
        return ("collecting" if job.kind == "collect" else "running"), None, None
    if job and job.state in ("paused", "failed") and (built or {"at": 0})["at"] < (job.finished or 0):
        return job.state, job.reason, job.error
    return ("built" if built else "ready" if collected else "collecting"), None, None
