from datetime import datetime, timedelta

import pytest

from scheduler.job import Job
from scheduler.storage import Storage


def make(**kwargs):
    return Job(**{"name": "t", "func": lambda: None, "interval": 5, "job_id": 1, **kwargs})


def test_running_job_is_not_due_again():
    job, now = make(), datetime.now()
    assert job.is_due(now)
    job.mark_dispatched(now)
    assert not job.is_due(now + timedelta(seconds=10))


def test_one_time_job_runs_once():
    job = make(repeat=False)
    job.mark_dispatched(datetime.now())
    job.execute()
    assert job.status == "Done"


def test_failed_job_is_retried():
    job = make(func=lambda: 1 / 0, repeat=False)
    job.mark_dispatched(datetime.now())
    job.execute()
    assert (job.fail_count, job.status) == (1, "Retry 1")


def test_weekly_schedule():
    job = make(interval="mon 09:00")
    assert job.next_run is not None
    assert (job.next_run.weekday(), job.next_run.hour) == (0, 9)


@pytest.mark.parametrize("bad", [{"name": " "}, {"interval": 0}, {"interval": "25:00"},
                                 {"interval": "mon tue 09:00"}])
def test_invalid_input(bad):
    with pytest.raises(ValueError):
        make(**bad)


def test_jobs_are_saved(tmp_path):
    storage = Storage(tmp_path / "test.db")
    storage.save_jobs([("a", "Disk usage check", 5, True, False)])
    assert storage.load_jobs() == [("a", "Disk usage check", 5, 1, 0)]
