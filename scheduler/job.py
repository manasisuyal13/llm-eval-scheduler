import logging
import time
from datetime import datetime, timedelta

DAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
MAX_RETRIES = 3


class Job:
    def __init__(self, name, func, interval, job_id, repeat=True):
        """interval: seconds ("30"), daily ("09:00") or weekly ("mon 09:00")."""
        name = name.strip()
        if not name:
            raise ValueError("Job name cannot be empty.")
        self.name, self.func, self.job_id, self.repeat = name, func, job_id, repeat
        self.interval = str(interval).strip().lower()
        self.seconds = 0
        self.at = self.day = None
        try:
            if ":" in self.interval:
                *day, clock = self.interval.split()
                if len(day) > 1:
                    raise ValueError
                self.day = DAYS.index(day[0]) if day else None
                self.at = datetime.strptime(clock, "%H:%M").time()
            else:
                self.seconds = int(self.interval)
                if self.seconds <= 0:
                    raise ValueError
        except ValueError:
            raise ValueError("Use seconds (30), daily (09:00) or weekly (mon 09:00).")
        now = datetime.now()
        self.next_run = self.next_time(now) if self.at else now
        self.last_run = None
        self.last_duration = 0.0
        self.run_count = self.fail_count = self.attempt = 0
        self.running = self.paused = False
        self.message = ""

    def next_time(self, after):
        if self.at is None:
            return after + timedelta(seconds=self.seconds)
        run = datetime.combine(after.date(), self.at)
        while run <= after or (self.day is not None and run.weekday() != self.day):
            run += timedelta(days=1)
        return run

    @property
    def status(self):
        if self.running:
            return "Running"
        if self.next_run is None:
            return "Done"
        if self.paused:
            return "Paused"
        return f"Retry {self.attempt}" if self.attempt else "Waiting"

    def is_due(self, now):
        return (not self.running and not self.paused
                and self.next_run is not None and now >= self.next_run)

    def mark_dispatched(self, now):
        """Call before starting the thread so the job cannot be launched twice."""
        self.running = True
        self.next_run = self.next_time(now) if self.repeat else None

    def execute(self):
        start = time.time()
        try:
            self.message = self.func() or ""
            self.run_count += 1
            self.attempt = 0
            logging.info("Job '%s' succeeded.", self.name)
        except Exception as error:
            self.message = str(error)
            self.fail_count += 1
            logging.exception("Job '%s' failed.", self.name)
            if self.attempt < MAX_RETRIES:
                self.attempt += 1
                delay = 5 * 2 ** (self.attempt - 1)  # 5s, 10s, 20s
                self.next_run = datetime.now() + timedelta(seconds=delay)
            else:
                self.attempt = 0
        finally:
            self.last_run = datetime.now()
            self.last_duration = time.time() - start
            self.running = False
