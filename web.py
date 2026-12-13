import logging
import os
import secrets
import threading
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

from jobs import llm_eval, tasks
from scheduler.scheduler import Scheduler
from scheduler.storage import Storage

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
ROOT = Path(__file__).resolve().parent
storage = Storage(os.getenv("DB_PATH", ROOT / "web.db"))
save_lock = threading.Lock()

# "Run Python script" is left out on purpose: on a public site it would let people run code.
BUILT_IN = {"Disk usage check": tasks.disk_usage,
            "Source code backup": tasks.backup_source,
            "System information": tasks.system_info}


def kinds():
    return list(BUILT_IN) + [f"eval:{name}" for name in llm_eval.suites()]


def get_func(kind):
    if kind not in kinds():
        return None
    if kind.startswith("eval:"):
        return llm_eval.eval_task(kind[len("eval:"):], storage)
    return BUILT_IN[kind]


def task_name(func):
    names = {f: name for name, f in BUILT_IN.items()}
    return getattr(func, "task_name", names.get(func))


def save():
    with save_lock:
        storage.save_jobs([(j.name, task_name(j.func), j.interval, j.repeat, j.paused)
                           for j in scheduler.jobs if j.next_run is not None])


def record(job, ok):
    message = job.message if ok else f"Failed: {job.message}"
    storage.log_run(job.last_run.isoformat(timespec="seconds"), job.name,
                    "success" if ok else "failed", round(job.last_duration, 3), message)
    save()


scheduler = Scheduler(on_done=record)


@asynccontextmanager
async def lifespan(_app):
    scheduler.clear()
    for name, kind, interval, repeat, paused in storage.load_jobs():
        func = get_func(kind)
        if func:
            scheduler.add_job(name, func, interval, bool(repeat)).paused = bool(paused)
    # DEMO_EVERY (seconds) recreates one eval job after a free host wipes the database
    demo = os.getenv("DEMO_EVERY")
    if demo and os.getenv("LLM_API_KEY") and not scheduler.jobs:
        scheduler.add_job("Scheduled model check", get_func("eval:cases.json"), demo)
    scheduler.start()
    yield
    scheduler.stop()


app = FastAPI(lifespan=lifespan)


def admin(x_admin_token: str = Header("")):
    expected = os.getenv("ADMIN_TOKEN", "")
    if not expected or not secrets.compare_digest(x_admin_token.encode(), expected.encode()):
        raise HTTPException(401, "Wrong or missing admin token.")


class NewJob(BaseModel):
    name: str
    kind: str
    interval: str
    repeat: bool = True


@app.get("/")
def home():
    return FileResponse(ROOT / "static" / "index.html")


@app.get("/api/state")
def state():
    jobs = [{"id": j.job_id, "name": j.name, "schedule": j.interval, "status": j.status,
             "next": None if j.paused or j.next_run is None
             else j.next_run.isoformat(timespec="seconds"),
             "ok": j.run_count, "failed": j.fail_count} for j in scheduler.jobs]
    return {"kinds": kinds(), "jobs": jobs, "runs": storage.history()[:30],
            "evals": storage.eval_history(), "min_score": llm_eval.MIN_SCORE}


@app.post("/api/jobs", dependencies=[Depends(admin)])
def add_job(new: NewJob):
    func = get_func(new.kind)
    if func is None:
        raise HTTPException(400, "Unknown task.")
    try:
        scheduler.add_job(new.name, func, new.interval, new.repeat)
    except ValueError as error:
        raise HTTPException(400, str(error))
    save()
    return {"ok": True}


@app.post("/api/jobs/{job_id}/pause", dependencies=[Depends(admin)])
def pause(job_id: int):
    scheduler.toggle_pause(job_id)
    save()
    return {"ok": True}


@app.delete("/api/jobs/{job_id}", dependencies=[Depends(admin)])
def delete(job_id: int):
    scheduler.remove_job(job_id)
    save()
    return {"ok": True}
