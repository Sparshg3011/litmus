import queue
import threading
import uuid

from agent.reproduce import reproduce, reproduce_adhoc


class RunManager:
    """One live reproduction per run_id, events fanned out through a queue."""

    def __init__(self):
        self.runs = {}
        self._active = 0
        self._lock = threading.Lock()

    def active(self) -> int:
        with self._lock:
            return self._active

    def _spawn(self, target, cleanup=None) -> str:
        run_id = uuid.uuid4().hex[:12]
        q = queue.Queue()
        with self._lock:
            self.runs[run_id] = q
            self._active += 1

        def work():
            try:
                target(notify=q.put)
            except Exception as e:
                q.put({"stage": "crashed", "error": str(e)})
            finally:
                if cleanup:
                    cleanup()
                q.put(None)
                with self._lock:
                    self._active -= 1

        threading.Thread(target=work, daemon=True).start()
        return run_id

    def start(self, paper_id: str) -> str:
        return self._spawn(lambda notify: reproduce(paper_id, notify=notify))

    def start_adhoc(self, pdf_path: str, dataset_path: str, cleanup=None) -> str:
        return self._spawn(
            lambda notify: reproduce_adhoc(pdf_path, dataset_path, notify=notify),
            cleanup=cleanup,
        )

    def stream(self, run_id: str):
        with self._lock:
            q = self.runs.get(run_id)
        if q is None:
            return
        # a client can disconnect mid-run: the finally still drops the run so
        # the map never leaks, and the worker thread ends on its own.
        try:
            while True:
                event = q.get()
                if event is None:
                    break
                yield event
        finally:
            with self._lock:
                self.runs.pop(run_id, None)


manager = RunManager()
