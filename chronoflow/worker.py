import time
class Worker:
    def __init__(self, service, worker_id): self.service, self.worker_id = service, worker_id
    def run_once(self):
        self.service.promote_retries(); self.service.reap(); return self.service.work_once(self.worker_id)
    def run_forever(self, poll_seconds=1):
        while True:
            self.run_once(); time.sleep(poll_seconds)
