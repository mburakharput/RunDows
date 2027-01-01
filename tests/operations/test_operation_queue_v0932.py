"""Serial RunDows worker queue: FIFO, cancellation, no premature next start."""
from rundows.operations.queue import OperationQueue

def test_serial_execution_is_fifo():
    queue=OperationQueue()
    calls=[]
    assert queue.submit(1,lambda:calls.append("install"))
    assert not queue.submit(2,lambda:calls.append("upgrade"))
    assert not queue.submit(3,lambda:calls.append("driver"))
    assert calls==["install"]
    assert queue.finish(1)
    assert calls==["install","upgrade"]
    assert queue.finish(2)
    assert calls==["install","upgrade","driver"]
    assert queue.finish(3)
    assert not queue.busy()

def test_pending_cancellation_never_starts():
    queue=OperationQueue()
    calls=[]
    queue.submit(1,lambda:calls.append(1))
    queue.submit(2,lambda:calls.append(2))
    queue.submit(3,lambda:calls.append(3))
    assert queue.cancel_pending(2)
    assert not queue.cancel_pending(2)
    assert not queue.cancel_pending(1)
    assert not queue.finish(2)
    queue.finish(1)
    assert calls==[1,3]
    queue.finish(3)

def test_queue_reserves_active_before_callback():
    queue=OperationQueue()
    observed=[]
    queue.submit(1,lambda:observed.append(queue.active_id))
    queue.submit(2,lambda:observed.append(queue.active_id))
    queue.finish(1)
    assert observed==[1,2]
