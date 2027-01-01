"""Unexpected scheduler callback exceptions do not strand pending work."""
import pytest
from rundows.operations.queue import OperationQueue


def test_immediate_start_exception_releases_active_slot():
    q = OperationQueue()
    def broken():
        raise RuntimeError("start failed")
    with pytest.raises(RuntimeError, match="start failed"):
        q.submit(1, broken)
    assert not q.busy()
    started = []
    assert q.submit(2, lambda: started.append(2))
    assert started == [2]
    assert q.finish(2)


def test_queued_callback_exceptions_do_not_strand_later_tasks():
    q = OperationQueue()
    events = []
    q.submit(1, lambda: events.append(1))
    def broken(task_id):
        events.append(task_id)
        raise RuntimeError("start failed")
    q.submit(2, lambda: broken(2))
    q.submit(3, lambda: broken(3))
    q.submit(4, lambda: events.append(4))
    with pytest.raises(RuntimeError, match="start failed"):
        q.finish(1)
    assert events == [1, 2, 3, 4]
    assert q.active_id == 4
    assert q.finish(4)
    assert not q.busy()


def test_after_all_pending_starts_fail_queue_is_reusable():
    q = OperationQueue()
    q.submit(1, lambda: None)
    q.submit(2, lambda: (_ for _ in ()).throw(ValueError("broken")))
    with pytest.raises(ValueError, match="broken"):
        q.finish(1)
    assert not q.busy()
    assert not q.pending
    assert q.submit(3, lambda: None)
    assert q.finish(3)
