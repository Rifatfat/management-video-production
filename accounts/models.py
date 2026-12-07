from asgiref.sync import sync_to_async
from django.contrib.auth.base_user import BaseUserManager
from django.contrib.auth.hashers import check_password, make_password
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.db.models.functions import Lower


class UserManager(BaseUserManager):
    use_in_migrations = True

    @classmethod
    def normalize_email(cls, email):
        return super().normalize_email(email).strip().lower()

    def get_by_natural_key(self, email):
        return super().get_by_natural_key(self.normalize_email(email))


class User(AbstractUser):
    class Role(models.TextChoices):
        ADMIN = "admin", "Admin"
        WORKER = "pekerja", "Pekerja"

    username = None
    email = models.EmailField("Email", unique=True)
    first_name = models.CharField("Nama", max_length=150)
    role = models.CharField("Peran", max_length=7, choices=Role, default=Role.WORKER)
    whatsapp = models.CharField("WhatsApp", max_length=16, blank=True)
    must_change_password = models.BooleanField(default=False)
    account_version = models.PositiveIntegerField(default=0)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["first_name"]
    objects = UserManager()

    class Meta:
        constraints = [
            models.UniqueConstraint(Lower("email"), name="account_email_unique_ci"),
            models.CheckConstraint(
                condition=models.Q(role__in=["admin", "pekerja"]),
                name="account_role_valid",
            ),
        ]

    def save(self, *args, **kwargs):
        self.email = UserManager.normalize_email(self.email)
        return super().save(*args, **kwargs)

    def check_password(self, raw_password):
        previous_hash = self.password
        hash_is_current = True

        def upgrade(password):
            nonlocal hash_is_current
            upgraded_hash = make_password(password)
            # An upgrade may only replace the hash this login verified.
            updated = type(self)._base_manager.db_manager(hints={"instance": self}).filter(
                pk=self.pk, password=previous_hash,
            ).update(password=upgraded_hash)
            hash_is_current = bool(updated)
            if hash_is_current:
                self.password = upgraded_hash

        return check_password(raw_password, previous_hash, setter=upgrade) and hash_is_current

    async def acheck_password(self, raw_password):
        return await sync_to_async(self.check_password)(raw_password)


class AccountAudit(models.Model):
    class Action(models.TextChoices):
        CREATE = "buat", "Membuat akun"
        RESET = "reset", "Mereset password"
        DISABLE = "nonaktifkan", "Menonaktifkan akun"
        CHANGE_PASSWORD = "ganti-password", "Mengganti password"
        BOOTSTRAP = "bootstrap", "Membuat akun admin"

    actor = models.ForeignKey(User, on_delete=models.PROTECT, related_name="+")
    target = models.ForeignKey(User, on_delete=models.PROTECT, related_name="account_history")
    action = models.CharField(max_length=16, choices=Action)
    created_at = models.DateTimeField(auto_now_add=True)
    request_id = models.UUIDField(null=True)
    request_data = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ["-created_at", "-pk"]
        constraints = [
            models.UniqueConstraint(
                fields=["actor", "request_id"], name="account_audit_unique_request",
            ),
        ]

