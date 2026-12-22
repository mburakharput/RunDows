"""The FIFO queue must not recurse through synchronous startup failures."""
from rundows.operations.queue import OperationQueue


def test_many_synchronous_failures_do_not_recurse_or_block_next_task():
    queue = OperationQueue()
    started = []
    queue.submit(0, lambda: started.append(0))

    def fail_immediately(task_id):
        started.append(task_id)
        assert queue.finish(task_id)

    for task_id in range(1, 1201):
        assert not queue.submit(task_id, lambda task_id=task_id: fail_immediately(task_id))
    assert not queue.submit(1201, lambda: started.append(1201))

    assert queue.finish(0)
    assert started == list(range(1202))
    assert queue.active_id == 1201
    assert queue.finish(1201)
    assert not queue.busy()


def test_cancellation_during_draining_preserves_fifo():
    queue = OperationQueue()
    started = []
    queue.submit(1, lambda: started.append(1))

    def second():
        started.append(2)
        assert queue.cancel_pending(3)
        assert queue.finish(2)

    queue.submit(2, second)
    queue.submit(3, lambda: started.append(3))
    queue.submit(4, lambda: started.append(4))
    assert queue.finish(1)
    assert started == [1, 2, 4]
    assert queue.finish(4)
    assert not queue.busy()
