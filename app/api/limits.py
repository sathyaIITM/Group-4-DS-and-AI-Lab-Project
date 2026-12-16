"""Abuse and cost limits for the public deployment (milestone 6, task C3).

- a rate limit per client address: at most `RATE_LIMIT_PER_MIN` questions in any 60 seconds;
- a daily cap on questions for the whole service: `DAILY_QUESTION_CAP` (the day is the calendar
  day in India, IST);
- an optional shared access code: when `ACCESS_CODE` is set, each question must carry it in the
  `X-Access-Code` header.

The question length limit (2,000 characters) is in the request model of `app.api.main`. Counters
are kept in a SQLite file (`LIMITS_STORE`, default `outputs/runs/limits.sqlite`, on the API's
volume), so every API worker on the host shares them and a restart keeps them (final review,
15 Dec 2026; until then they lived in the memory of one process). `LIMITS_STORE=memory` keeps
them in memory (tests). Behind Caddy the client address is the first entry of `X-Forwarded-For`,
which Caddy sets from the connection.
"""

from __future__ import annotations

import hmac
import os
import sqlite3
import threading
import time
from collections import deque
from contextlib import closing
from datetime import UTC, datetime, timedelta
from pathlib import Path

from fastapi import HTTPException, Request

IST = timedelta(hours=5, minutes=30)


def _int_env(name: str, default: int) -> int:
    """An integer from the environment, or the default when unset or empty."""
    value = os.environ.get(name, "").strip()
    return int(value) if value else default


class Limiter:
    """Per-client sliding-window rate limit and a daily cap on questions."""

    def __init__(
        self,
        per_minute: int,
        daily_cap: int,
        access_code: str = "",
        store: str | Path | None = None,
    ) -> None:
        self.per_minute = per_minute
        self.daily_cap = daily_cap
        self.access_code = access_code
        self._lock = threading.Lock()
        self._recent: dict[str, deque[float]] = {}
        self._day = ""
        self._today = 0
        self.store = Path(store).resolve() if store else None
        if self.store is not None:
            with closing(self._connect()) as db:
                db.execute("CREATE TABLE IF NOT EXISTS accepted (client TEXT, ts REAL, day TEXT)")
                db.execute("CREATE INDEX IF NOT EXISTS accepted_day ON accepted (day)")

    @classmethod
    def from_env(cls) -> Limiter:
        """Limits from `RATE_LIMIT_PER_MIN` (10), `DAILY_QUESTION_CAP` (300), `ACCESS_CODE`;
        counters in `LIMITS_STORE` (a SQLite path, or `memory`)."""
        store = os.environ.get("LIMITS_STORE", "outputs/runs/limits.sqlite").strip()
        return cls(
            per_minute=_int_env("RATE_LIMIT_PER_MIN", 10),
            daily_cap=_int_env("DAILY_QUESTION_CAP", 300),
            access_code=os.environ.get("ACCESS_CODE", ""),
            store=None if store in {"", "memory"} else store,
        )

    def _connect(self) -> sqlite3.Connection:
        if self.store is None:
            raise RuntimeError("no limits store configured")
        self.store.parent.mkdir(parents=True, exist_ok=True)
        new = not self.store.exists()
        db = sqlite3.connect(self.store, timeout=10, isolation_level=None)
        if new:
            db.execute("CREATE TABLE IF NOT EXISTS accepted (client TEXT, ts REAL, day TEXT)")
        return db

    def reset(self) -> None:
        """Forget all counts (tests and scripts)."""
        if self.store is not None:
            with closing(self._connect()) as db:
                db.execute("DELETE FROM accepted")
        with self._lock:
            self._recent.clear()
            self._day, self._today = "", 0

    @staticmethod
    def _ist_day() -> str:
        return (datetime.now(UTC) + IST).date().isoformat()

    def requests_today(self) -> int:
        """Questions accepted since midnight IST."""
        if self.store is not None:
            with closing(self._connect()) as db:
                row = db.execute(
                    "SELECT count(*) FROM accepted WHERE day = ?", (self._ist_day(),)
                ).fetchone()
            return int(row[0])
        with self._lock:
            return self._today if self._day == self._ist_day() else 0

    def _daily_error(self) -> HTTPException:
        return HTTPException(
            status_code=429,
            detail=(
                f"The daily limit of {self.daily_cap} questions has been reached. "
                "Please try again tomorrow (the count resets at midnight IST)."
            ),
        )

    def _rate_error(self, wait: int) -> HTTPException:
        return HTTPException(
            status_code=429,
            detail=(
                f"Too many questions: at most {self.per_minute} a minute. "
                f"Please wait {wait} seconds."
            ),
            headers={"Retry-After": str(wait)},
        )

    def _check_store(self, client: str) -> None:
        """The same rules on the shared SQLite counters, in one write transaction."""
        now, day = time.time(), self._ist_day()
        db = self._connect()
        try:
            db.execute("BEGIN IMMEDIATE")  # one writer at a time across workers
            db.execute("DELETE FROM accepted WHERE ts < ?", (now - 2 * 86400,))
            today = db.execute("SELECT count(*) FROM accepted WHERE day = ?", (day,)).fetchone()[0]
            if self.daily_cap > 0 and today >= self.daily_cap:
                raise self._daily_error()
            recent = [
                r[0]
                for r in db.execute(
                    "SELECT ts FROM accepted WHERE client = ? AND ts > ? ORDER BY ts",
                    (client, now - 60),
                )
            ]
            if self.per_minute > 0 and len(recent) >= self.per_minute:
                raise self._rate_error(max(1, int(60 - (now - recent[0])) + 1))
            db.execute("INSERT INTO accepted VALUES (?, ?, ?)", (client, now, day))
            db.execute("COMMIT")
        except BaseException:
            if db.in_transaction:
                db.execute("ROLLBACK")
            raise
        finally:
            db.close()

    def check(self, client: str, code: str | None) -> None:
        """Accept one question from `client` or raise an HTTP error with a plain message."""
        if self.access_code and not hmac.compare_digest(code or "", self.access_code):
            raise HTTPException(
                status_code=401,
                detail="This demo needs an access code. Ask the team for the code.",
            )
        if self.store is not None:
            self._check_store(client)
            return
        now = time.monotonic()
        with self._lock:
            day = self._ist_day()
            if day != self._day:
                self._day, self._today = day, 0
            if self.daily_cap > 0 and self._today >= self.daily_cap:
                raise self._daily_error()
            window = self._recent.setdefault(client, deque())
            while window and now - window[0] >= 60:
                window.popleft()
            if self.per_minute > 0 and len(window) >= self.per_minute:
                raise self._rate_error(max(1, int(60 - (now - window[0])) + 1))
            window.append(now)
            self._today += 1


def client_address(request: Request) -> str:
    """The client's address: the first `X-Forwarded-For` entry behind Caddy, else the peer."""
    forwarded = request.headers.get("x-forwarded-for", "")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"
