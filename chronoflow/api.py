from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from .db import session_factory
from .service import ChronoFlow
app = FastAPI(title="ChronoFlow")
service = ChronoFlow(session_factory())
class Trigger(BaseModel):
    input: dict = Field(default_factory=dict)
    idempotency_key: str | None = None
class Registration(BaseModel):
    definition: dict
    cron: str | None = None
    concurrency_limit: int = 1
@app.post("/workflows/{name}")
def register(name: str, body: Registration): return {"id": service.register(name, body.definition, body.cron, body.concurrency_limit)}
@app.post("/workflows/{name}/runs")
def trigger(name: str, body: Trigger):
    try: return {"id": service.trigger(name, body.input, body.idempotency_key)}
    except KeyError: raise HTTPException(404, "workflow not found")
@app.post("/runs/{run_id}/replay/{step_key}")
def replay(run_id: int, step_key: str): service.replay(run_id, step_key); return {"ok": True}
