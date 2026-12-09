"""Small helpers for the async agent: awaiting values that may or may not be awaitable, and
running a coroutine from synchronous code (scripts, evaluation runners, tests).

The agent's network calls (hosted LLM, Jev, Kev) are asynchronous; the graph runs with
`ainvoke`/`astream`. Synchronous entry points (`invoke_graph`, `LlmClient.structured`,
`router.route`, the inference functions without the `a` prefix) run the same coroutine with
`asyncio.run`, so both paths execute one implementation and give the same results.
"""

from __future__ import annotations

import asyncio
import inspect
from collections.abc import Coroutine
from typing import Any


async def resolve(value: Any) -> Any:
    """`await value` when it is awaitable, else the value itself. Backends and transports may be
    synchronous (test doubles, scripts) or asynchronous (the deployed clients)."""
    if inspect.isawaitable(value):
        return await value
    return value


def run_sync[T](coroutine: Coroutine[Any, Any, T]) -> T:
    """Run a coroutine to completion from synchronous code.

    Each call gets its own event loop, so worker threads (the evaluation runners run questions
    in parallel threads) each run their own. Calling it from inside a running event loop is a
    programming error: async code must await the `a`-prefixed function instead.
    """
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coroutine)
    coroutine.close()
    msg = "run_sync() called inside a running event loop; await the async function instead"
    raise RuntimeError(msg)
