import json
import os
import zlib
from datetime import date, time
from uuid import UUID

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt
from django.core.exceptions import PermissionDenied
from django.core.management.color import no_style
from django.db import connection, transaction
from django.db.migrations.recorder import MigrationRecorder
from django.views.decorators.debug import sensitive_variables

from projects.models import Activity, Assignment, AssignmentRole, Project, ProjectAudit
from .models import AccountAudit, User
from .snapshots import consistent_read

MODELS = (User, AccountAudit, Project, Assignment, AssignmentRole, Activity, ProjectAudit)
MAGIC = b"MVPBACKUP\x01"
MAX_FILE = 4_000_000
MAX_RAW = 32_000_000


class BackupError(ValueError):
    pass


def encode(value):
    # Pertahankan mikrodetik untuk audit dan pemeriksaan versi.
    if isinstance(value, (date, time)):
        return value.isoformat()
    if isinstance(value, UUID):
        return str(value)
    raise TypeError(type(value).__name__)


@consistent_read
@sensitive_variables()
def snapshot(admin):
    if not User.objects.filter(pk=admin.pk, role=User.Role.ADMIN, is_active=True,
                               must_change_password=False, password=admin.password).exists():
        raise PermissionDenied
    if User.groups.through.objects.exists() or User.user_permissions.through.objects.exists():
        raise BackupError("Ada izin Django khusus. Gunakan backup PostgreSQL lengkap.")
    raw = bytearray(b"{")
    for index, model in enumerate(MODELS):
        if index:
            raw.extend(b",")
        raw.extend(json.dumps(model._meta.label).encode() + b":[")
        rows = model.objects.order_by("pk").values().iterator(chunk_size=250)
        for number, row in enumerate(rows):
            if number:
                raw.extend(b",")
            raw.extend(json.dumps(row, default=encode, ensure_ascii=False).encode())
            if len(raw) > MAX_RAW:
                raise BackupError("Data terlalu besar. Gunakan backup PostgreSQL lengkap.")
        raw.extend(b"]")
    raw.extend(b"}")
    return raw


@sensitive_variables()
def cipher(secret, salt):
    key = Scrypt(salt=salt, length=32, n=2**15, r=8, p=1).derive(secret.encode())
    return AESGCM(key)


@sensitive_variables()
def export_backup(admin, secret):
    raw = snapshot(admin)
    salt, nonce = os.urandom(16), os.urandom(12)
    payload = MAGIC + salt + nonce + cipher(secret, salt).encrypt(nonce, zlib.compress(raw), MAGIC)
    if len(payload) > MAX_FILE or len(raw) > MAX_RAW:
        raise BackupError("Data terlalu besar. Gunakan backup PostgreSQL lengkap.")
    return payload


@sensitive_variables()
def unpack(payload, secret):
    if not payload.startswith(MAGIC) or len(payload) > MAX_FILE:
        raise BackupError("Format atau ukuran backup tidak didukung.")
    body = payload[len(MAGIC):]
    try:
        compressed = cipher(secret, body[:16]).decrypt(body[16:28], body[28:], MAGIC)
        stream = zlib.decompressobj()
        raw = stream.decompress(compressed, MAX_RAW + 1)
        if not stream.eof or stream.unused_data or len(raw) > MAX_RAW:
            raise ValueError
        data = json.loads(raw)
    except (InvalidTag, ValueError, zlib.error) as exc:
        raise BackupError("Frasa sandi salah atau file rusak.") from exc
    if not isinstance(data, dict) or set(data) != {m._meta.label for m in MODELS}:
        raise BackupError("Daftar tabel tidak cocok.")
    for model in MODELS:
        fields = {f.attname for f in model._meta.concrete_fields}
        rows = data[model._meta.label]
        if not isinstance(rows, list) or any(
            not isinstance(row, dict) or set(row) != fields or type(row["id"]) is not int
            for row in rows
        ):
            raise BackupError("Skema backup tidak cocok.")
    return data


@transaction.atomic
def restore(data):
    if ("projects", "0004_integrity_guards") not in MigrationRecorder(connection).applied_migrations():
        raise BackupError("Jalankan migrate di database tujuan terlebih dahulu.")
    tables = ", ".join(connection.ops.quote_name(m._meta.db_table) for m in MODELS)
    with connection.cursor() as cursor:
        cursor.execute(f"LOCK TABLE {tables} IN SHARE ROW EXCLUSIVE MODE NOWAIT")
        if any(model.objects.exists() for model in MODELS):
            raise BackupError("Database tujuan harus kosong. Tidak ada data yang ditimpa.")
        for model in MODELS:
            for row in data[model._meta.label]:
                # Simpan nilai asli termasuk auto_now dan auto_now_add.
                model(**row).save_base(raw=True, force_insert=True)
        connection.check_constraints()
        for sql in connection.ops.sequence_reset_sql(no_style(), MODELS):
            cursor.execute(sql)
