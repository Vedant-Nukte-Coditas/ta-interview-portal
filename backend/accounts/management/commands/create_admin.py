from getpass import getpass

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.core.validators import validate_email

from accounts.models import Account, Role


class Command(BaseCommand):
    help = "Create an admin account. This is the only way admins are created."

    def handle(self, *args, **options):
        email = input("Email: ").strip().lower()
        name = input("Name: ").strip()
        try:
            validate_email(email)
        except ValidationError:
            raise CommandError("Enter a valid email address.") from None
        if not name:
            raise CommandError("Name is required.")
        if Account.objects.filter(email=email).exists():
            raise CommandError("An account with this email already exists.")

        password = getpass("Password: ")
        if password != getpass("Password (again): "):
            raise CommandError("Passwords do not match.")
        try:
            validate_password(password)
        except ValidationError as e:
            raise CommandError(" ".join(e.messages)) from None

        Account.objects.create_account(email, name, Role.ADMIN, password)
        self.stdout.write(self.style.SUCCESS(f"Admin {email} created."))
