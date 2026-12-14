from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.db import models
from django.db.models.functions import Lower


class Role(models.TextChoices):
    ADMIN = "admin"
    TA = "ta"
    INTERVIEWER = "interviewer"


class AccountManager(BaseUserManager):
    def create_account(self, email, name, role, password=None):
        account = self.model(email=email, name=name, role=role)
        if password:
            account.set_password(password)
        else:
            account.set_unusable_password()
        account.save(using=self._db)
        return account


class Account(AbstractBaseUser):
    """A person who signs in. Interviewers are accounts with role = interviewer."""

    email = models.EmailField(max_length=254, unique=True)
    name = models.CharField(max_length=150)
    role = models.CharField(max_length=20, choices=Role.choices)
    is_active = models.BooleanField(default=True)
    failed_login_count = models.IntegerField(default=0)
    locked_until = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    # Bumped whenever an invite/reset link is sent or a password is set; part of the link token.
    link_version = models.IntegerField(default=0)

    USERNAME_FIELD = "email"
    EMAIL_FIELD = "email"
    REQUIRED_FIELDS = ["name", "role"]

    objects = AccountManager()

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(email=Lower("email")), name="account_email_lower"
            ),
            models.CheckConstraint(
                condition=models.Q(role__in=Role.values), name="account_role_valid"
            ),
            models.CheckConstraint(
                condition=models.Q(failed_login_count__gte=0), name="account_failed_count_gte_0"
            ),
        ]

    def save(self, *args, **kwargs):
        self.email = self.email.strip().lower()
        super().save(*args, **kwargs)

    @property
    def has_password(self):
        return self.has_usable_password()
