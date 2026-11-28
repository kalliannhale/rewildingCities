
from collections.abc import Callable
from contextlib import AbstractContextManager
from threading import Lock

_refresh_lock = Lock()


def refresh_after_update(
    plot: str,
    refresh: Callable[[str], None],
    plot_lock: Callable[[str], AbstractContextManager[None]],
) -> None:
    """Wait for the plot lock, then serialize and run the refresh callback.

    Call only after the writer has released its plot lock; the lock is not
    reentrant. Errors from the callback propagate to the caller.
    """
    with _refresh_lock:
        with plot_lock(plot):
            refresh(plot)