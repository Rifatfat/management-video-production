from getpass import getpass
from pathlib import Path

from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import DatabaseError

from accounts.backup import BackupError, MAX_FILE, restore, unpack


class Command(BaseCommand):
    help = "Periksa backup atau pulihkan ke database kosong setelah migrate."

    def add_arguments(self, parser):
        parser.add_argument("file", type=Path)
        parser.add_argument("--check", action="store_true", help="Periksa file tanpa menulis data.")

    def handle(self, *args, **options):
        try:
            with options["file"].open("rb") as source:
                payload = source.read(MAX_FILE + 1)
            data = unpack(payload, getpass("Frasa sandi backup: "))
            if not options["check"]:
                restore(data)
        except BackupError as exc:
            raise CommandError(str(exc)) from None
        except OSError:
            raise CommandError("File tidak bisa dibaca.") from None
        except (DatabaseError, ValidationError, ValueError, TypeError):
            raise CommandError("Pemulihan gagal. Periksa migrasi, relasi dan akses database.") from None
        result = "File valid" if options["check"] else "Pemulihan berhasil"
        self.stdout.write(f"{result} ({sum(map(len, data.values()))} baris).")
