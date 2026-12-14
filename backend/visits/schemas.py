from datetime import datetime

from ninja import Schema
from pydantic import ValidationInfo, field_validator, model_validator

from accounts.schemas import valid_email


class InterviewerRef(Schema):
    id: int
    name: str


class InterviewerOut(Schema):
    id: int
    name: str
    email: str
    is_active: bool
    has_password: bool


class VisitOut(Schema):
    id: int
    candidate_email: str
    candidate_name: str
    candidate_phone: str
    role: str
    checked_in_at: datetime
    checked_in_by: InterviewerRef
    interviewer: InterviewerRef | None
    status: str


def _ref(account) -> InterviewerRef:
    return InterviewerRef(id=account.id, name=account.name)


def visit_out(visit) -> VisitOut:
    """Build the API shape. Fetch visits with select_related on candidate and both accounts."""
    return VisitOut(
        id=visit.id,
        candidate_email=visit.candidate.email,
        candidate_name=visit.candidate_name,
        candidate_phone=visit.candidate_phone,
        role=visit.role,
        checked_in_at=visit.checked_in_at,
        checked_in_by=_ref(visit.checked_in_by),
        interviewer=_ref(visit.interviewer) if visit.interviewer else None,
        status=visit.status,
    )


_MAX_LENGTH = {"name": 200, "phone": 32, "role": 200}


class CheckInIn(Schema):
    email: str
    name: str
    phone: str
    role: str
    interviewer_id: int | None = None

    @field_validator("email")
    @classmethod
    def email_valid(cls, value):
        return valid_email(value).lower()

    @field_validator("name", "phone", "role")
    @classmethod
    def trimmed(cls, value, info: ValidationInfo):
        value = value.strip()
        limit = _MAX_LENGTH[info.field_name]
        if not value or len(value) > limit:
            raise ValueError(f"Enter a value of up to {limit} characters.")
        return value


class LastVisitOut(Schema):
    name: str
    phone: str


def _trimmed_name(value):
    value = value.strip()
    if not value or len(value) > 200:
        raise ValueError("Enter a name of up to 200 characters.")
    return value


class InterviewerCreateIn(Schema):
    name: str
    email: str

    @field_validator("name")
    @classmethod
    def name_valid(cls, value):
        return _trimmed_name(value)

    @field_validator("email")
    @classmethod
    def email_valid(cls, value):
        return valid_email(value).lower()


class InterviewerUpdateIn(Schema):
    name: str | None = None
    email: str | None = None

    @field_validator("name")
    @classmethod
    def name_valid(cls, value):
        return None if value is None else _trimmed_name(value)

    @field_validator("email")
    @classmethod
    def email_valid(cls, value):
        return None if value is None else valid_email(value).lower()

    @model_validator(mode="after")
    def at_least_one(self):
        if self.name is None and self.email is None:
            raise ValueError("Send a name or an email to change.")
        return self


class AssignInterviewerIn(Schema):
    interviewer_id: int
