from croniter import croniter
from sqlalchemy import select
from .models import Workflow
class CronScheduler:
    def __init__(self, service): self.service = service
    def enqueue_due(self, through=None):
        through = through or self.service.clock.now(); count = 0
        with self.service.sessions() as s: workflows = s.scalars(select(Workflow).where(Workflow.enabled, Workflow.cron_expression.is_not(None))).all()
        for workflow in workflows:
            occurrence = croniter(workflow.cron_expression, through).get_prev(ret_type=type(through))
            try: self.service.trigger(workflow.name, trigger_type="cron", scheduled_for=occurrence); count += 1
            except Exception: pass
        return count
