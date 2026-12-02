from datetime import datetime
from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint, Boolean, Index
from sqlalchemy.orm import Mapped, mapped_column
from .db import Base
class Workflow(Base):
    __tablename__ = "workflows"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200), unique=True)
    definition: Mapped[dict] = mapped_column(JSON)
    cron_expression: Mapped[str | None] = mapped_column(String(100))
    concurrency_limit: Mapped[int] = mapped_column(Integer, default=1)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True)); updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
class Run(Base):
    __tablename__ = "workflow_runs"
    __table_args__ = (UniqueConstraint("workflow_id", "scheduled_for", "trigger_type", name="uq_cron_occurrence"), Index("ix_runs_due", "status", "scheduled_for"))
    id: Mapped[int] = mapped_column(primary_key=True); workflow_id: Mapped[int] = mapped_column(ForeignKey("workflows.id")); trigger_type: Mapped[str] = mapped_column(String(20)); idempotency_key: Mapped[str | None] = mapped_column(String(200), unique=True); input: Mapped[dict] = mapped_column(JSON, default=dict); status: Mapped[str] = mapped_column(String(20), default="QUEUED"); scheduled_for: Mapped[datetime] = mapped_column(DateTime(timezone=True)); queued_at: Mapped[datetime] = mapped_column(DateTime(timezone=True)); started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True)); finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True)); created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
class Step(Base):
    __tablename__ = "workflow_steps"
    __table_args__ = (UniqueConstraint("run_id", "step_key", name="uq_run_step"), Index("ix_steps_claim", "status", "available_at", "lease_expires_at"))
    id: Mapped[int] = mapped_column(primary_key=True); run_id: Mapped[int] = mapped_column(ForeignKey("workflow_runs.id")); step_key: Mapped[str] = mapped_column(String(200)); action_type: Mapped[str] = mapped_column(String(40)); definition: Mapped[dict] = mapped_column(JSON); status: Mapped[str] = mapped_column(String(20), default="BLOCKED"); attempt_number: Mapped[int] = mapped_column(Integer, default=0); max_attempts: Mapped[int] = mapped_column(Integer, default=1); base_backoff_ms: Mapped[int] = mapped_column(Integer, default=1000); max_backoff_ms: Mapped[int] = mapped_column(Integer, default=60000); timeout_ms: Mapped[int] = mapped_column(Integer, default=30000); available_at: Mapped[datetime] = mapped_column(DateTime(timezone=True)); lease_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True)); worker_id: Mapped[str | None] = mapped_column(String(100)); input: Mapped[dict | None] = mapped_column(JSON); output: Mapped[dict | None] = mapped_column(JSON); error: Mapped[str | None] = mapped_column(Text); queued_at: Mapped[datetime] = mapped_column(DateTime(timezone=True)); started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True)); finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
class Dependency(Base):
    __tablename__ = "step_dependencies"
    step_id: Mapped[int] = mapped_column(ForeignKey("workflow_steps.id"), primary_key=True); depends_on_step_id: Mapped[int] = mapped_column(ForeignKey("workflow_steps.id"), primary_key=True)
class Attempt(Base):
    __tablename__ = "step_attempts"
    id: Mapped[int] = mapped_column(primary_key=True); step_id: Mapped[int] = mapped_column(ForeignKey("workflow_steps.id")); attempt_number: Mapped[int] = mapped_column(Integer); status: Mapped[str] = mapped_column(String(20)); started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True)); finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True)); error: Mapped[str | None] = mapped_column(Text); output: Mapped[dict | None] = mapped_column(JSON); worker_id: Mapped[str | None] = mapped_column(String(100))
