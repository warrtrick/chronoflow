import random, uuid
from datetime import timedelta
from sqlalchemy import select
from .actions import execute
from .clock import Clock, SystemClock
from .definition import validate
from .models import Attempt, Dependency, Run, Step, Workflow

class ChronoFlow:
    def __init__(self, session_factory, clock: Clock | None = None): self.sessions, self.clock = session_factory, clock or SystemClock()
    def register(self, name, definition, cron=None, concurrency_limit=1):
        validate(definition); now = self.clock.now()
        with self.sessions.begin() as s:
            item = Workflow(name=name, definition=definition, cron_expression=cron, concurrency_limit=concurrency_limit, created_at=now, updated_at=now); s.add(item); s.flush(); return item.id
    def trigger(self, name, payload=None, idempotency_key=None, trigger_type="manual", scheduled_for=None):
        now, payload, scheduled_for = self.clock.now(), payload or {}, scheduled_for or self.clock.now()
        with self.sessions.begin() as s:
            workflow = s.scalar(select(Workflow).where(Workflow.name == name))
            if not workflow: raise KeyError(name)
            if idempotency_key:
                existing = s.scalar(select(Run).where(Run.idempotency_key == idempotency_key))
                if existing: return existing.id
            run = Run(workflow_id=workflow.id, trigger_type=trigger_type, idempotency_key=idempotency_key, input=payload, status="QUEUED", scheduled_for=scheduled_for, queued_at=now, created_at=now); s.add(run); s.flush(); ids = {}
            for spec in workflow.definition["steps"]:
                step = Step(run_id=run.id, step_key=spec["key"], action_type=spec["action"], definition=spec, status="READY" if not spec.get("depends_on") else "BLOCKED", max_attempts=spec.get("max_attempts", 1), base_backoff_ms=spec.get("base_backoff_ms", 1000), max_backoff_ms=spec.get("max_backoff_ms", 60000), timeout_ms=spec.get("timeout_ms", 30000), available_at=now, queued_at=now, input=payload); s.add(step); s.flush(); ids[spec["key"]] = step.id
            for spec in workflow.definition["steps"]:
                for dep in spec.get("depends_on", []): s.add(Dependency(step_id=ids[spec["key"]], depends_on_step_id=ids[dep]))
            return run.id
    def work_once(self, worker_id=None):
        worker_id, now = worker_id or str(uuid.uuid4()), self.clock.now()
        with self.sessions.begin() as s:
            step = s.scalar(select(Step).where(Step.status == "READY", Step.available_at <= now).order_by(Step.id).with_for_update(skip_locked=True).limit(1))
            if not step: return False
            step.status, step.worker_id, step.started_at, step.attempt_number = "RUNNING", worker_id, now, step.attempt_number + 1; step.lease_expires_at = now + timedelta(milliseconds=step.timeout_ms)
            attempt = Attempt(step_id=step.id, attempt_number=step.attempt_number, status="RUNNING", started_at=now, worker_id=worker_id); s.add(attempt); s.flush(); run = s.get(Run, step.run_id)
            outputs = {x.step_key: x.output for x in s.scalars(select(Step).where(Step.run_id == run.id, Step.status == "SUCCEEDED"))}
            try:
                result = execute(step.action_type, step.definition, step.input or run.input, outputs); step.output, step.status, step.finished_at, step.lease_expires_at = result, "SUCCEEDED", self.clock.now(), None; attempt.status, attempt.finished_at, attempt.output = "SUCCEEDED", step.finished_at, result; self._advance(s, run)
            except Exception as exc:
                step.error, attempt.status, attempt.error, attempt.finished_at, step.lease_expires_at = str(exc), "FAILED", str(exc), self.clock.now(), None
                if step.attempt_number < step.max_attempts:
                    delay = min(step.max_backoff_ms, step.base_backoff_ms * 2 ** (step.attempt_number - 1)) * random.uniform(.5, 1.5); step.status, step.available_at = "RETRY_WAITING", self.clock.now() + timedelta(milliseconds=delay)
                else: step.status, run.status = "DEAD_LETTERED", "DEAD_LETTERED"
            return True
    def _advance(self, s, run):
        steps = list(s.scalars(select(Step).where(Step.run_id == run.id)))
        for step in steps:
            if step.status == "BLOCKED":
                deps = s.scalars(select(Dependency).where(Dependency.step_id == step.id)).all()
                if all(s.get(Step, d.depends_on_step_id).status == "SUCCEEDED" for d in deps): step.status = "READY"
        if all(x.status == "SUCCEEDED" for x in steps): run.status, run.started_at, run.finished_at = "SUCCEEDED", run.started_at or self.clock.now(), self.clock.now()
        elif run.status == "QUEUED": run.status, run.started_at = "RUNNING", self.clock.now()
    def promote_retries(self):
        now = self.clock.now()
        with self.sessions.begin() as s:
            for step in s.scalars(select(Step).where(Step.status == "RETRY_WAITING", Step.available_at <= now)).all(): step.status = "READY"
    def reap(self):
        now, count = self.clock.now(), 0
        with self.sessions.begin() as s:
            for step in s.scalars(select(Step).where(Step.status == "RUNNING", Step.lease_expires_at < now)).all(): step.status, step.worker_id, step.lease_expires_at, step.available_at = "READY", None, None, now; count += 1
        return count
    def replay(self, run_id, step_key):
        with self.sessions.begin() as s:
            step, run = s.scalar(select(Step).where(Step.run_id == run_id, Step.step_key == step_key)), s.get(Run, run_id)
            if not step: raise KeyError(step_key)
            step.status, step.attempt_number, step.error, step.available_at, step.lease_expires_at, run.status = "READY", 0, None, self.clock.now(), None, "RUNNING"
