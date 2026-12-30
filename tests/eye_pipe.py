"""Bounded, ordered writer for immutable final-eye samples.

Starting a hardware encoder can block its first writes for several frames.
Keep sampling from the compositor on time. A saturated queue or partial write
fails the recording. Never fabricate or discard a frame to keep up.
"""
import queue
import threading


class EyePipe:
    def __init__(self,process,bytes_per_frame,budget=288*1024*1024):
        if bytes_per_frame<=0 or bytes_per_frame>budget:raise ValueError('Invalid eye frame size')
        self.process=process
        self.size=bytes_per_frame
        self.pending=queue.Queue(maxsize=max(1,min(32,budget//bytes_per_frame-1)))
        self.peak=self.written=self.queued=0
        self.error=None
        self.worker=threading.Thread(target=self._write,daemon=True)
        self.worker.start()

    def _write(self):
        try:
            while True:
                frame=self.pending.get()
                if frame is None:return
                if self.process.stdin.write(frame)!=self.size:raise IOError('Short final-eye write')
                self.written+=1
                del frame
        except BaseException as e:self.error=e

    def push(self,pixels):
        if self.error:raise RuntimeError('Final-eye encoder failed') from self.error
        if len(pixels)!=self.size:raise RuntimeError('Incomplete frame in video queue')
        try:self.pending.put_nowait(pixels)
        except queue.Full:raise RuntimeError('Encoder cannot keep up, fail the take')
        self.peak=max(self.peak,self.pending.qsize())
        self.queued+=1

    def finish(self):
        try:
            if not self.error:self.pending.put(None,timeout=2)
        except queue.Full:pass
        self.worker.join(5)
        if self.worker.is_alive():
            self.process.kill()
            self.worker.join(2)
            raise RuntimeError('Encoder stalled during final-eye drain')
        if self.error:raise RuntimeError('Final-eye write failed') from self.error
        if self.queued!=self.written:raise RuntimeError('Final-eye frame count mismatch')
