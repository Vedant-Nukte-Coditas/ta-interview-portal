from datetime import datetime

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from ninja import Schema
from pydantic import field_validator


class LoginIn(Schema):
    email: str
    password: str


class PasswordSetIn(Schema):
    uid: str
    token: str
    new_password: str


class DetailOut(Schema):
    detail: str


class MeOut(Schema):
    id: int
    name: str
    email: str
    role: str
    office_time_zone: str


def me_out(account) -> MeOut:
    return MeOut(
        id=account.id,
        name=account.name,
        email=account.email,
        role=account.role,
        office_time_zone=settings.TIME_ZONE,
    )


def valid_email(value):
    value = value.strip()
    try:
        validate_email(value)
    except ValidationError:
        raise ValueError("Enter a valid email address.") from None
    return value


class PasswordResetIn(Schema):
    email: str

    @field_validator("email")
    @classmethod
    def email_valid(cls, value):
        return valid_email(value)


class TaMemberIn(Schema):
    name: str
    email: str

    @field_validator("name")
    @classmethod
    def name_required(cls, value):
        value = value.strip()
        if not value or len(value) > 150:
            raise ValueError("Enter a name of up to 150 characters.")
        return value

    @field_validator("email")
    @classmethod
    def email_valid(cls, value):
        return valid_email(value)


class TaMemberOut(Schema):
    id: int
    name: str
    email: str
    is_active: bool
    has_password: bool
    created_at: datetime
