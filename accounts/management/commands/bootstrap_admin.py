from getpass import getpass

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.core.validators import validate_email
from django.db import IntegrityError, transaction
from django.views.decorators.debug import sensitive_variables

from accounts.models import AccountAudit, User


class Command(BaseCommand):
    help = "Buat akun admin usaha. Password dimasukkan melalui prompt."

    @sensitive_variables("password")
    def handle(self, *args, **options):
        email = User.objects.normalize_email(input("Email admin: "))
        name = input("Nama admin: ").strip()
        if not name or len(name) > 150 or len(email) > 254:
            raise CommandError("Masukkan nama dan email yang valid.")

        user = User(email=email, first_name=name, role=User.Role.ADMIN)
        try:
            validate_email(email)
            password = getpass("Password: ")
            if password != getpass("Ulangi password: "):
                raise CommandError("Kedua password harus sama.")
            validate_password(password, user)
        except ValidationError as error:
            raise CommandError(" ".join(error.messages)) from error

        user.set_password(password)
        try:
            with transaction.atomic():
                user.save()
                AccountAudit.objects.create(
                    actor=user, target=user, action=AccountAudit.Action.BOOTSTRAP,
                )
        except IntegrityError:
            if not User.objects.filter(email__iexact=email).exists():
                raise
            raise CommandError("Email ini sudah digunakan.") from None

        self.stdout.write(self.style.SUCCESS("Akun admin dibuat."))

