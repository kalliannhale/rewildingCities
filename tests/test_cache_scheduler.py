from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from threading import Event, Lock

import pytest

from canopy.cache.scheduler import refresh_after_update


def test_refresh_waits_for_plot_lock():
    lock = Lock()
    waiting = Event()
    refreshed = Event()

    @contextmanager
    def plot_lock(plot):
        assert plot == "maine"
        waiting.set()
        with lock:
            yield

    with ThreadPoolExecutor(max_workers=1) as executor:
        with lock:
            future = executor.submit(
                refresh_after_update, "maine", lambda plot: refreshed.set(), plot_lock
            )
            assert waiting.wait(2)
            assert not refreshed.is_set()
        future.result(timeout=2)

    assert refreshed.is_set()


def test_refresh_failure_propagates_and_releases_locks():
    lock = Lock()

    @contextmanager
    def plot_lock(plot):
        with lock:
            yield

    def fail(plot):
        raise ValueError("refresh failed")

    with pytest.raises(ValueError, match="refresh failed"):
        refresh_after_update("maine", fail, plot_lock)

    refreshed = []
    refresh_after_update("maine", refreshed.append, plot_lock)
    assert refreshed == ["maine"]
