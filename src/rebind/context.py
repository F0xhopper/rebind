"""What a stage is given besides the book: a way to report, to be stopped, and to spend money under a cap.

Stages never import the API or the worker. The worker passes in a context; so does the command line; so do tests.
"""

from __future__ import annotations

import random
import threading
import time
from collections.abc import Callable
from typing import Any

from .book import Book
from .errors import Cancelled, CapReached, ProviderCredit, ProviderDown


class Context:
    def __init__(
        self,
        book: Book,
        cap_usd: float,
        cancelled: Callable[[], bool] = lambda: False,
        say: Callable[[str], None] = lambda s: None,
        free: bool = False,
    ):
        self.free = free  # finish with what has been paid for, and spend nothing more
        self.book, self.cap, self._cancelled, self.say = book, cap_usd, cancelled, say
        self._lock, self._spent, self._held = threading.Lock(), book.spent(), 0.0
        self._last = 0.0

    def check_cancelled(self) -> None:
        if self._cancelled():
            raise Cancelled("Stopped on request. Everything done so far is kept.")

    def progress(self, stage: str, done: int, total: int) -> None:
        now = time.monotonic()
        if done == total or now - self._last > 1:
            self._last = now
            self.book.event("progress", stage=stage, done=done, total=total, spent_usd=round(self._spent, 4))
            self.say(f"{stage}: {done}/{total}  ${self._spent:.3f}")

    def hold(self, usd: float) -> None:
        """Set money aside before a paid call, so that calls running at the same time cannot pass the cap together."""
        if self.free:
            raise CapReached("Some pages have not been read yet, and this run may not spend anything.")
        with self._lock:
            if self._spent + self._held + usd > self.cap:
                raise CapReached(f"The cap of ${self.cap:.2f} would be passed (${self._spent:.2f} spent). Raise it to carry on.")
            self._held += usd

    def settle_hold(self, held: float, usd: float, engine: str, what: str, **extra: Any) -> None:
        with self._lock:
            self._held -= held
            self._spent += usd
        if usd:
            self.book.spend(usd, engine, what, **extra)

    @property
    def spent(self) -> float:
        return self._spent


class Limiter:
    """One per provider for the whole process: caps calls in flight, and makes everybody wait when the provider says so."""

    def __init__(self, name: str, at_once: int, tries: int = 6):
        self.name, self.tries = name, tries
        self._slots, self._lock, self._until = threading.BoundedSemaphore(at_once), threading.Lock(), 0.0

    def back_off(self, seconds: float) -> None:
        with self._lock:
            self._until = max(self._until, time.monotonic() + seconds)

    def _wait(self) -> None:
        while (left := self._until - time.monotonic()) > 0:
            time.sleep(min(left, 1.0))

    def call(
        self,
        fn: Callable[[], Any],
        classify: Callable[[Exception], tuple[str, float | None]],
        check: Callable[[], None] = lambda: None,
        say: Callable[[str], None] = lambda s: None,
    ) -> Any:
        """Run fn. classify(error) says 'credit', 'retry' (with the wait the server asked for) or 'fail'."""
        for attempt in range(self.tries):
            check()
            self._wait()
            try:
                with self._slots:
                    return fn()
            except Exception as e:
                verdict, wait = classify(e)
                if verdict == "credit":
                    raise ProviderCredit(
                        f"The {self.name} account is out of credit. Add credit and run the book again, or finish it for free with what has been read."
                        ""
                    ) from e
                if verdict != "retry":
                    raise
                if attempt == self.tries - 1:
                    raise ProviderDown(f"{self.name} is not answering ({type(e).__name__}). Run the book again later.") from e
                pause = wait if wait is not None else min(60, 2**attempt) + random.random()
                if pause > 5:
                    say(f"{self.name} asked for a pause of {pause:.0f} s ({type(e).__name__}, {str(e)[:120]})")
                self.back_off(pause)
