import queue
import threading
import uuid

from agent.reproduce import reproduce, reproduce_adhoc


class RunManager:
    """One live reproduction per run_id, events fanned out through a queue."""

    def __init__(self):
        self.runs = {}

    def _spawn(self, target) -> str:
        run_id = uuid.uuid4().hex[:12]
        q = queue.Queue()
        self.runs[run_id] = q

        def work():
            try:
                target(notify=q.put)
            except Exception as e:
                q.put({"stage": "crashed", "error": str(e)})
            finally:
                q.put(None)

        threading.Thread(target=work, daemon=True).start()
        return run_id

    def start(self, paper_id: str) -> str:
        return self._spawn(lambda notify: reproduce(paper_id, notify=notify))

    def start_adhoc(self, pdf_path: str, dataset_path: str) -> str:
        return self._spawn(lambda notify: reproduce_adhoc(pdf_path, dataset_path, notify=notify))

    def stream(self, run_id: str):
        q = self.runs[run_id]
        while True:
            event = q.get()
            if event is None:
                break
            yield event
        del self.runs[run_id]


manager = RunManager()
