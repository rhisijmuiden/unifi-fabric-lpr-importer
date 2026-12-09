"""Background jobs: batches of console changes with progress and a report.

A job runs in a worker thread with its own database session, so a large
import does not block the request that started it.
"""

import logging
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from .. import db as app_db
from ..config import get_settings
from ..models import Job
from . import notify

log = logging.getLogger(__name__)

MAX_LOG = 2000
# Log entries are written to the database at most this often (seconds), so a big
# job does not rewrite its whole log JSON on every step.
FLUSH_INTERVAL = 1.0

# Jobs that change the consoles run one at a time, so two imports never create
# the same Access user or group twice. Later jobs wait in the "queued" state.
CONSOLE_KINDS = {"scan", "assign", "remove", "import"}
_console_lock = threading.Lock()


@dataclass
class Actor:
    """Who caused a change: a signed-in user, an API key or the system."""

    type: str
    name: str
    ip: str = ""

    def audit(self) -> dict[str, str]:
        return {"actor_type": self.type, "actor": self.name, "ip": self.ip}


class JobContext:
    def __init__(self, db: Session, job: Job, actor: Actor):
        self.db = db
        self.job = job
        self.actor = actor
        self._pending: list[dict[str, Any]] = []
        self._logged = len(job.log or [])
        self._last_flush = time.monotonic()
        # Counters kept here too: a db.rollback() in a job body would otherwise drop
        # the steps counted since the last commit.
        self._counts = {"processed": job.processed or 0, "succeeded": job.succeeded or 0, "failed": job.failed or 0}

    def add_total(self, count: int) -> None:
        self.job.total += count
        self.db.commit()

    def step(self, ok: bool, message: str, **details: Any) -> None:
        self._counts["processed"] += 1
        self._counts["succeeded" if ok else "failed"] += 1
        self.apply_counts()
        self.note(message, ok, **details)

    def apply_counts(self) -> None:
        for field, value in self._counts.items():
            setattr(self.job, field, value)

    def note(self, message: str, ok: bool = True, **details: Any) -> None:
        if self._logged + len(self._pending) < MAX_LOG:
            self._pending.append({"at": datetime.now(timezone.utc).isoformat(), "ok": ok, "message": message, **details})
        if not ok or time.monotonic() - self._last_flush >= FLUSH_INTERVAL:
            self.flush()

    def take_pending(self) -> list[dict[str, Any]]:
        """Entries not written yet; the caller becomes responsible for storing them."""
        pending, self._pending = self._pending, []
        return pending

    def flush(self) -> None:
        """Write buffered log entries and counters in one commit."""
        if self._pending:
            self.job.log = [*(self.job.log or []), *self._pending][:MAX_LOG]
            self._logged = len(self.job.log)
            self._pending = []
        self.apply_counts()
        self.db.commit()
        self._last_flush = time.monotonic()


JobFn = Callable[[JobContext], dict[str, Any] | None]


def start(db: Session, kind: str, actor: Actor, params: dict[str, Any], fn: JobFn, inline: bool = False, idempotency_key: str | None = None) -> Job:
    """Run fn as a job in a worker thread, or right away when `inline` (command line)."""
    job = Job(kind=kind, actor_type=actor.type, actor=actor.name, params=params, idempotency_key=idempotency_key)
    db.add(job)
    db.commit()
    if inline or get_settings().jobs_inline:
        _run(job.id, actor, fn)
        db.refresh(job)
    else:
        threading.Thread(target=_run, args=(job.id, actor, fn), daemon=True, name=f"job-{job.id}").start()
    return job


def _run(job_id: int, actor: Actor, fn: JobFn) -> None:
    db = next(app_db.get_db())
    lock = None
    try:
        job = db.get(Job, job_id)
        assert job is not None
        if job.kind in CONSOLE_KINDS:
            lock = _console_lock
            lock.acquire()
        job.status = "running"
        db.commit()
        ctx = JobContext(db, job, actor)
        try:
            result = fn(ctx) or {}
            ctx.flush()
            job.params = {**job.params, "result": result}
            job.status = "done"
        except Exception as exc:  # report every failure in the job instead of losing it
            log.exception("job %s failed", job_id)
            pending = ctx.take_pending()
            db.rollback()
            job = db.get(Job, job_id)
            ctx.job = job
            ctx.apply_counts()
            job.status = "failed"
            entries = [*(job.log or []), *pending][:MAX_LOG]
            job.log = [*entries, {"at": datetime.now(timezone.utc).isoformat(), "ok": False, "message": str(exc)}]
        job.finished_at = datetime.now(timezone.utc)
        db.commit()
        if lock is not None:
            lock.release()
            lock = None
        notify.job_finished(db, job)
    finally:
        if lock is not None:
            lock.release()
        db.close()


def to_dict(job: Job, with_log: bool = True) -> dict[str, Any]:
    data = {
        "id": job.id,
        "kind": job.kind,
        "status": job.status,
        "actor_type": job.actor_type,
        "actor": job.actor,
        "total": job.total,
        "processed": job.processed,
        "succeeded": job.succeeded,
        "failed": job.failed,
        "result": (job.params or {}).get("result"),
        "created_at": job.created_at.isoformat() if job.created_at else None,
        "finished_at": job.finished_at.isoformat() if job.finished_at else None,
    }
    if with_log:
        data["log"] = job.log
    return data
