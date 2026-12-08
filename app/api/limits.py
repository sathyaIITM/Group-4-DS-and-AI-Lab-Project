"""Abuse and cost limits for the public deployment (milestone 6, task C3).

- a rate limit per client address: at most `RATE_LIMIT_PER_MIN` questions in any 60 seconds;
- a daily cap on questions for the whole service: `DAILY_QUESTION_CAP` (the day is the calendar
  day in India, IST);
- an optional shared access code: when `ACCESS_CODE` is set, each question must carry it in the
  `X-Access-Code` header.

The question length limit (2,000 characters) is in the request model of `app.api.main`. Counters
live in memory: one API process serves the VM, and a restart resets them (the daily cap is a cost
guard, not an accounting record). Behind Caddy the client address is the first entry of
`X-Forwarded-For`, which Caddy sets from the connection.
"""

from __future__ import annotations

import hmac
import os
import threading
import time
from collections import deque
from datetime import UTC, datetime, timedelta

from fastapi import HTTPException, Request

IST = timedelta(hours=5, minutes=30)


def _int_env(name: str, default: int) -> int:
    """An integer from the environment, or the default when unset or empty."""
    value = os.environ.get(name, "").strip()
    return int(value) if value else default


class Limiter:
    """Per-client sliding-window rate limit and a daily cap on questions."""

    def __init__(self, per_minute: int, daily_cap: int, access_code: str = "") -> None:
        self.per_minute = per_minute
        self.daily_cap = daily_cap
        self.access_code = access_code
        self._lock = threading.Lock()
        self._recent: dict[str, deque[float]] = {}
        self._day = ""
        self._today = 0

    @classmethod
    def from_env(cls) -> Limiter:
        """Limits from `RATE_LIMIT_PER_MIN` (10), `DAILY_QUESTION_CAP` (300), `ACCESS_CODE`."""
        return cls(
            per_minute=_int_env("RATE_LIMIT_PER_MIN", 10),
            daily_cap=_int_env("DAILY_QUESTION_CAP", 300),
            access_code=os.environ.get("ACCESS_CODE", ""),
        )

    def reset(self) -> None:
        """Forget all counts (tests and scripts)."""
        with self._lock:
            self._recent.clear()
            self._day, self._today = "", 0

    @staticmethod
    def _ist_day() -> str:
        return (datetime.now(UTC) + IST).date().isoformat()

    def requests_today(self) -> int:
        """Questions accepted since midnight IST."""
        with self._lock:
            return self._today if self._day == self._ist_day() else 0

    def check(self, client: str, code: str | None) -> None:
        """Accept one question from `client` or raise an HTTP error with a plain message."""
        if self.access_code and not hmac.compare_digest(code or "", self.access_code):
            raise HTTPException(
                status_code=401,
                detail="This demo needs an access code. Ask the team for the code.",
            )
        now = time.monotonic()
        with self._lock:
            day = self._ist_day()
            if day != self._day:
                self._day, self._today = day, 0
            if self.daily_cap > 0 and self._today >= self.daily_cap:
                raise HTTPException(
                    status_code=429,
                    detail=(
                        f"The daily limit of {self.daily_cap} questions has been reached. "
                        "Please try again tomorrow (the count resets at midnight IST)."
                    ),
                )
            window = self._recent.setdefault(client, deque())
            while window and now - window[0] >= 60:
                window.popleft()
            if self.per_minute > 0 and len(window) >= self.per_minute:
                wait = max(1, int(60 - (now - window[0])) + 1)
                raise HTTPException(
                    status_code=429,
                    detail=(
                        f"Too many questions: at most {self.per_minute} a minute. "
                        f"Please wait {wait} seconds."
                    ),
                    headers={"Retry-After": str(wait)},
                )
            window.append(now)
            self._today += 1


def client_address(request: Request) -> str:
    """The client's address: the first `X-Forwarded-For` entry behind Caddy, else the peer."""
    forwarded = request.headers.get("x-forwarded-for", "")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"
