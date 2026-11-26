import concurrent.futures
import threading

class QueueManager:
    """
    Background Task & Worker Pool Manager.
    Pre-generates TTS audio files and caches render states asynchronously
    without blocking the user interface.
    """
    def __init__(self, max_workers=6):
        self.executor = concurrent.futures.ThreadPoolExecutor(max_workers=max_workers)
        self.futures = {}
        self.lock = threading.Lock()

    def submit_task(self, task_id, fn, *args, **kwargs):
        """Submit a background job and register its future."""
        with self.lock:
            future = self.executor.submit(fn, *args, **kwargs)
            self.futures[task_id] = future
            return future

    def is_task_done(self, task_id):
        """Check if submitted background task has finished."""
        with self.lock:
            future = self.futures.get(task_id)
            if future:
                return future.done()
            return True

    def get_task_result(self, task_id):
        """Retrieve task result non-blockingly if done, else None."""
        with self.lock:
            future = self.futures.get(task_id)
            if future and future.done():
                try:
                    return future.result()
                except Exception as e:
                    return None
            return None

    def shutdown(self, wait=False):
        """Shut down the executor."""
        self.executor.shutdown(wait=wait)

