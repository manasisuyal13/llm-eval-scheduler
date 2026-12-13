import itertools
import logging
import threading
from datetime import datetime
from typing import Optional

from scheduler.job import Job


class Scheduler:
    def __init__(self, tick=0.5, on_done=None):
        self.tick = tick
        self.on_done = on_done  # called after every run
        self._jobs = {}
        self._ids = itertools.count(1)
        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None

    @property
    def jobs(self):
        with self._lock:
            return list(self._jobs.values())

    @property
    def is_running(self):
        return self._thread is not None and self._thread.is_alive()

    def add_job(self, name, func, interval, repeat=True):
        with self._lock:
            job = Job(name, func, interval, next(self._ids), repeat)
            self._jobs[job.job_id] = job
        return job

    def remove_job(self, job_id):
        with self._lock:
            self._jobs.pop(job_id, None)

    def toggle_pause(self, job_id):
        with self._lock:
            job = self._jobs.get(job_id)
            if job:
                job.paused = not job.paused

    def clear(self):
        with self._lock:
            self._jobs.clear()

    def start(self):
        if self.is_running:
            return False
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()
        return True

    def stop(self):
        thread = self._thread
        if thread is None or not thread.is_alive():
            return False
        self._stop_event.set()
        thread.join()
        return True

    def _run(self, job):
        fails_before = job.fail_count
        job.execute()
        if self.on_done:
            try:
                self.on_done(job, job.fail_count == fails_before)
            except Exception:
                logging.exception("Could not record job '%s'.", job.name)

    def _loop(self):
        while not self._stop_event.is_set():
            now = datetime.now()
            for job in self.jobs:
                if job.is_due(now):
                    job.mark_dispatched(now)
                    threading.Thread(target=self._run, args=(job,), daemon=True).start()
            self._stop_event.wait(self.tick)
