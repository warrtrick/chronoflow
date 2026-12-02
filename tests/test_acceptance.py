from datetime import datetime, timezone, timedelta
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from chronoflow.db import Base
from chronoflow.models import Run, Step
from chronoflow.service import ChronoFlow
class FakeClock:
    def __init__(self): self.value = datetime(2026, 1, 1, tzinfo=timezone.utc)
    def now(self): return self.value
def setup():
    e = create_engine("sqlite://", future=True); Base.metadata.create_all(e); return sessionmaker(bind=e, expire_on_commit=False), FakeClock()
def test_noop_pipeline_completes():
    sf, clock = setup(); cf = ChronoFlow(sf, clock); cf.register("hello", {"steps": [{"key": "a", "action": "noop"}, {"key": "b", "action": "noop", "depends_on": ["a"]}]}); run = cf.trigger("hello", {"x": 1}); assert cf.work_once("w1"); assert cf.work_once("w2")
    with sf() as s: assert s.get(Run, run).status == "SUCCEEDED"
def test_idempotency_coalesces():
    sf, clock = setup(); cf = ChronoFlow(sf, clock); cf.register("x", {"steps": [{"key": "a", "action": "noop"}]}); assert cf.trigger("x", idempotency_key="same") == cf.trigger("x", idempotency_key="same")
def test_lease_reclaimed():
    sf, clock = setup(); cf = ChronoFlow(sf, clock); cf.register("x", {"steps": [{"key": "a", "action": "noop", "timeout_ms": 10}]}); cf.trigger("x")
    with sf.begin() as s:
        step = s.scalar(select(Step)); step.status = "RUNNING"; step.lease_expires_at = clock.now() + timedelta(milliseconds=10)
    clock.value += timedelta(milliseconds=11); assert cf.reap() == 1; assert cf.work_once("w2")
