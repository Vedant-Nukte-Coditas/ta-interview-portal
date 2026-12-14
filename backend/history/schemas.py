from datetime import date, datetime
from typing import Generic, Literal, TypeVar

from ninja import Field, Schema
from pydantic import ConfigDict, field_validator, model_validator

T = TypeVar("T")
PAGE_SIZE = 50
OutcomeName = Literal[
    "finished_within_limit",
    "finished_during_extension",
    "auto_checkout_after_second_extension",
    "left_before_interview",
]


class AccountRef(Schema):
    id: int
    name: str


class InterviewerRefOut(Schema):
    id: int
    name: str
    is_active: bool


class CheckedOutBy(Schema):
    id: int
    name: str
    role: str


class ReminderOut(Schema):
    number: int
    attempted_at: datetime
    status: str


class VisitRowTA(Schema):
    """Every recorded field, so the detail dialog opens from the row."""

    id: int
    status: str
    candidate_email: str
    candidate_name: str
    candidate_phone: str
    role: str
    checked_in_at: datetime
    checked_in_by: AccountRef
    interviewer: InterviewerRefOut | None
    interview_started_at: datetime | None
    limit_at: datetime | None
    extensions_used: int
    reminders: list[ReminderOut]
    checked_out_at: datetime | None
    checked_out_by: CheckedOutBy | None
    checked_out_by_system: bool
    outcome: str | None
    total_interview_time_seconds: int | None


class VisitRowInterviewer(Schema):
    """A separate schema, not VisitRowTA minus fields: email and phone cannot leak by accident."""

    id: int
    candidate_name: str
    role: str
    checked_in_at: datetime
    interview_started_at: datetime | None
    checked_out_at: datetime
    extensions_used: int
    outcome: str
    total_interview_time_seconds: int | None


class Page(Schema, Generic[T]):
    items: list[T]
    total: int
    page: int
    page_size: int


def _seconds(duration):
    return None if duration is None else int(duration.total_seconds())


def ta_row(v) -> VisitRowTA:
    """Build the row. Fetch visits with the history queryset so this costs no extra queries."""
    who = v.checked_out_by
    return VisitRowTA(
        id=v.id,
        status=v.status,
        candidate_email=v.candidate.email,
        candidate_name=v.candidate_name,
        candidate_phone=v.candidate_phone,
        role=v.role,
        checked_in_at=v.checked_in_at,
        checked_in_by=AccountRef(id=v.checked_in_by.id, name=v.checked_in_by.name),
        interviewer=(
            InterviewerRefOut(
                id=v.interviewer.id, name=v.interviewer.name, is_active=v.interviewer.is_active
            )
            if v.interviewer
            else None
        ),
        interview_started_at=v.interview_started_at,
        limit_at=v.limit_at,
        extensions_used=v.extensions_used,
        reminders=[
            ReminderOut(number=r.number, attempted_at=r.attempted_at, status=r.status)
            for r in sorted(v.reminders.all(), key=lambda r: r.number)
        ],
        checked_out_at=v.checked_out_at,
        checked_out_by=CheckedOutBy(id=who.id, name=who.name, role=who.role) if who else None,
        checked_out_by_system=v.checked_out_by_system,
        outcome=v.outcome,
        total_interview_time_seconds=_seconds(v.total_interview_time),
    )


def interviewer_row(v) -> VisitRowInterviewer:
    return VisitRowInterviewer(
        id=v.id,
        candidate_name=v.candidate_name,
        role=v.role,
        checked_in_at=v.checked_in_at,
        interview_started_at=v.interview_started_at,
        checked_out_at=v.checked_out_at,
        extensions_used=v.extensions_used,
        outcome=v.outcome,
        total_interview_time_seconds=_seconds(v.total_interview_time),
    )


class DateRangeIn(Schema):
    """Office-time calendar dates, inclusive at both ends."""

    from_: date | None = Field(None, alias="from")
    to: date | None = None

    @model_validator(mode="after")
    def from_not_after_to(self):
        if self.from_ and self.to and self.from_ > self.to:
            raise ValueError("'from' must not be after 'to'.")
        return self


class PagedRangeIn(DateRangeIn):
    page: int = Field(1, ge=1)


class HistoryFilterIn(PagedRangeIn):
    candidate: str | None = None
    interviewer: int | None = None
    role: str | None = None
    outcome: OutcomeName | None = None


class VisitEditIn(Schema):
    """The four editable fields. Any other key is a 400, so nothing else can change."""

    model_config = ConfigDict(extra="forbid")

    candidate_name: str | None = None
    candidate_phone: str | None = None
    role: str | None = None
    interviewer_id: int | None = None

    @field_validator("candidate_name", "candidate_phone", "role")
    @classmethod
    def trimmed_not_empty(cls, value):
        if value is None:
            return value
        value = value.strip()
        if not value:
            raise ValueError("Enter a value.")
        return value

    @model_validator(mode="after")
    def at_least_one_and_no_nulls(self):
        sent = self.model_fields_set
        if not sent:
            raise ValueError("Send at least one field to change.")
        for name in sent:
            if getattr(self, name) is None:
                raise ValueError(f"{name} cannot be empty.")
        return self
