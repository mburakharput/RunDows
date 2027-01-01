"""Duplicate submission must never start or queue the same operation twice."""
import pytest

from rundows.operations.queue import OperationQueue


def test_duplicate_running_operation_is_rejected_without_restart():
    queue = OperationQueue()
    started = []
    assert queue.submit(10, lambda: started.append(10))
    with pytest.raises(ValueError, match="already queued or running"):
        queue.submit(10, lambda: started.append("duplicate"))
    assert queue.active_id == 10
    assert started == [10]
    assert queue.finish(10)
    assert not queue.busy()


def test_duplicate_pending_operation_does_not_change_fifo_order():
    queue = OperationQueue()
    started = []
    queue.submit(10, lambda: started.append(10))
    assert not queue.submit(20, lambda: started.append(20))
    assert not queue.submit(30, lambda: started.append(30))
    with pytest.raises(ValueError, match="already queued or running"):
        queue.submit(20, lambda: started.append("duplicate"))
    assert [task_id for task_id, _ in queue.pending] == [20, 30]
    assert queue.finish(10)
    assert queue.finish(20)
    assert queue.finish(30)
    assert started == [10, 20, 30]


def test_cancelled_pending_id_may_be_submitted_again():
    queue = OperationQueue()
    started = []
    queue.submit(10, lambda: started.append(10))
    queue.submit(20, lambda: started.append("old"))
    assert queue.cancel_pending(20)
    assert not queue.submit(20, lambda: started.append("new"))
    assert queue.finish(10)
    assert started == [10, "new"]
