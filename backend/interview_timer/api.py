from datetime import datetime

from ninja import Router, Schema

from accounts.models import Role
from accounts.permissions import require_role

from . import services

router = Router()


class StartOut(Schema):
    id: int
    interview_started_at: datetime
    limit_at: datetime
    extensions_used: int


@router.post("/visits/{visit_id}/start", response=StartOut)
def start_interview(request, visit_id: int):
    require_role(request, Role.TA, Role.ADMIN)
    return services.start_interview(visit_id)
