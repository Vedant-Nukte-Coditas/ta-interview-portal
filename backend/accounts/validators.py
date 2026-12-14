from django.core.exceptions import ValidationError


class LetterAndNumberValidator:
    """Password needs at least one letter and at least one digit."""

    def validate(self, password, user=None):
        if not (any(c.isalpha() for c in password) and any(c.isdigit() for c in password)):
            raise ValidationError(
                "This password needs at least one letter and one number.",
                code="password_letter_number",
            )

    def get_help_text(self):
        return "Your password must contain at least one letter and one number."
