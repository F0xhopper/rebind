"""The worker: a process of its own that takes jobs and runs the stages. It can be killed at any moment; the next one carries on."""

from __future__ import annotations

import os
import signal
import socket
import threading
import time
from pathlib import Path

from .. import library
from ..build import build, run
from ..context import Context
from ..errors import Paused, RebindError
from ..ingest import collect
from .db import Job
from .queue import LEASE, Queue


def alive(work: Path) -> None:
    (work / "worker.alive").touch()


def work_once(q: Queue, name: str) -> bool:
    """Take one job, if there is one, and see it through."""
    job = q.take(name)
    if not job:
        return False
    stop, lost, over = threading.Event(), threading.Event(), threading.Event()

    def beat() -> None:
        failures = 0
        while not over.wait(2):
            alive(q.work)
            try:
                ours, asked = q.renew(job.id, name)
                failures = 0
            except Exception:
                failures += 1
                if failures * 2 > LEASE / 2:  # cannot say it is alive, so somebody else may have the job
                    lost.set()
                continue
            if not ours:
                lost.set()
            if asked:
                stop.set()

    threading.Thread(target=beat, daemon=True).start()
    try:
        state, reason, error = do(q, job, lambda: stop.is_set() or lost.is_set())
    finally:
        over.set()
    if not lost.is_set():
        q.finish(job.id, name, state, reason, error)
        try:
            library.find(job.book, q.work).event("state", state=state, reason=reason, error=error)
        except RebindError:
            pass
    return True


def do(q: Queue, job: Job, cancelled) -> tuple[str, str | None, dict | None]:
    try:
        book = library.find(job.book, q.work)
        ctx = Context(book, float(job.options.get("cap_usd", 0)), cancelled)
        book.event("state", state="collecting" if job.kind == "collect" else "running")
        {"collect": collect, "run": run, "build": build}[job.kind](book, ctx)
        return "done", None, None
    except Paused as e:
        return "paused", e.reason, {"code": e.code, "message": e.message}
    except RebindError as e:
        return (
            "failed",
            None,
            {"code": e.code, "message": e.message, **{k: v for k, v in e.extra.items() if k in ("pages", "messages")}},
        )
    except Exception as e:
        import traceback

        traceback.print_exc()
        return "failed", None, {"code": "internal_error", "message": f"{type(e).__name__}: {e}"[:500]}


def serve(work: Path) -> None:
    """Run until told to stop. A stop finishes nothing by force: the lease runs out and another worker carries on."""
    q = Queue(work)
    name = f"{socket.gethostname().split('.')[0]}-{os.getpid()}"
    going = True

    def end(*_args) -> None:
        nonlocal going
        going = False
        raise SystemExit(0)

    signal.signal(signal.SIGTERM, end)
    parent = os.getppid()
    while going:
        if os.environ.get("REBIND_WORKER_CHILD") and os.getppid() != parent:
            return  # the server that started this worker has gone
        alive(work)
        if not work_once(q, name):
            time.sleep(0.5)
