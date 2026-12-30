"""Yield the private simulator to a waiting headset launcher between cases."""
from contextlib import contextmanager
import errno
import msvcrt
from pathlib import Path
import time

# Lock ranges in one empty local file. Windows releases locks on process
# exit, including abnormal exits. No stale "busy" marker to delete.
lock_path=Path(__file__).resolve().parents[1]/'work/fc-session.lock'
REQUEST,SESSION=0,1


class Busy(RuntimeError):
    pass


@contextmanager
def hold(offset,seconds=0):
    lock_path.parent.mkdir(exist_ok=True)
    deadline=time.monotonic()+seconds
    waiting=False
    with lock_path.open('a+b',buffering=0) as handle:
        handle.seek(offset)
        while True:
            try:
                msvcrt.locking(handle.fileno(),msvcrt.LK_NBLCK,1)
                break
            except OSError as error:
                if error.errno not in (errno.EACCES,errno.EAGAIN,errno.EDEADLK):
                    raise
                if time.monotonic()>=deadline:
                    raise Busy('Another headset launch or simulator case is active.') from error
                if not waiting:
                    print('Finishing the current simulator test. Your game will launch next.',flush=True)
                    waiting=True
                time.sleep(.25)
        try:
            yield
        finally:
            handle.seek(offset)
            msvcrt.locking(handle.fileno(),msvcrt.LK_UNLCK,1)


@contextmanager
def simulator():
    # Never wait behind a request to play. End the batch after releasing
    # the current case and let MO2 finish restoring the user's settings.
    with hold(SESSION):
        with hold(REQUEST):
            pass
        yield


@contextmanager
def headset():
    with hold(REQUEST),hold(SESSION,seconds=900):
        yield
