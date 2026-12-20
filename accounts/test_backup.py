from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from uuid import uuid4

from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import IntegrityError
from django.test import Client, TransactionTestCase
from django.urls import reverse
from django.utils import timezone

from projects.models import Activity, Assignment, AssignmentRole, Project, ProjectAudit
from .backup import BackupError, MODELS, restore, unpack
from .models import AccountAudit, User


class BackupTests(TransactionTestCase):
    def setUp(self):
        password = uuid4().hex
        self.admin = User.objects.create(email="admin@example.test", role="admin", first_name="Admin")
        self.admin.set_password(password)
        self.admin.save()
        self.worker = User.objects.create(email="worker@example.test", first_name="Editor")
        self.client.force_login(self.admin)
        self.url = reverse("backup")
        secret = uuid4().hex
        self.form = dict(password=password, secret=secret, confirm=secret)

    def download(self):
        response = self.client.post(self.url, self.form)
        self.assertEqual(response["Content-Type"], "application/octet-stream")
        self.assertIn("no-store", response["Cache-Control"])
        self.assertIn(".mvpbak", response["Content-Disposition"])
        self.assertNotIn(self.admin.email.encode(), response.content)
        return response.content

    def test_access(self):
        self.assertContains(self.client.get(reverse("account")), self.url)
        self.assertContains(self.client.get(self.url), "csrfmiddlewaretoken")
        strict = Client(enforce_csrf_checks=True)
        strict.force_login(self.admin)
        self.assertEqual(strict.post(self.url, self.form).status_code, 403)
        self.client.force_login(self.worker)
        self.assertNotContains(self.client.get(reverse("account")), self.url)
        self.assertEqual(self.client.get(self.url).status_code, 403)
        self.assertEqual(self.client.post(self.url, self.form).status_code, 403)
        self.client.logout()
        self.assertEqual(self.client.get(self.url).status_code, 302)

    def test_credentials(self):
        for changes in [dict(password="wrong"), dict(confirm="wrong"), dict(secret="a", confirm="a"),
                        dict(secret=self.form["password"], confirm=self.form["password"])]:
            response = self.client.post(self.url, self.form | changes)
            self.assertTrue(response.context["form"].errors)
            self.assertNotIn("Content-Disposition", response)
            self.assertNotContains(response, self.form["password"])

    def test_authentication_and_damage(self):
        payload = self.download()
        with self.assertRaises(BackupError):
            unpack(payload, "wrong")
        with self.assertRaises(BackupError):
            unpack(payload[:-1], self.form["secret"])

    def test_roundtrip(self):
        today = timezone.localdate()
        AccountAudit.objects.create(actor=self.admin, target=self.worker, action="buat")
        project = Project.objects.create(name="Produksi", pk=650)
        job = Assignment.objects.create(project=project, worker=self.worker, fee=1234567,
                                        paid_on=today, payment_method="tunai",
                                        payment_recorded_at=timezone.now(), payment_recorded_by=self.admin)
        AssignmentRole.objects.create(assignment=job, name="Editor")
        activity = Activity.objects.create(project=project, name="Edit", starts_on=today, ends_on=today)
        ProjectAudit.objects.create(actor=self.admin, project=project, activity=activity,
                                    action="tambah-kegiatan", request_id=uuid4(), changes={"tes": [1]})

        def rows():
            return [list(model.objects.order_by("pk").values()) for model in MODELS]

        expected = rows()
        with TemporaryDirectory() as folder, patch(
            "accounts.management.commands.restore_backup.getpass", return_value=self.form["secret"]
        ):
            path = Path(folder) / "uji.mvpbak"
            path.write_bytes(self.download())
            call_command("restore_backup", str(path), "--check", stdout=StringIO())
            with self.assertRaisesMessage(CommandError, "harus kosong"):
                call_command("restore_backup", str(path))
            self.assertEqual(rows(), expected)
            call_command("flush", interactive=False, verbosity=0)
            call_command("restore_backup", str(path), stdout=StringIO())
        self.assertEqual(rows(), expected)
        self.assertEqual(self.client.get(self.url).status_code, 302)
        self.assertTrue(self.client.login(email=self.admin.email, password=self.form["password"]))
        self.assertEqual(self.client.get(reverse("report")).status_code, 200)
        self.assertGreater(Project.objects.create(name="Baru").pk, project.pk)

    def test_rollback(self):
        project = Project.objects.create(name="Produksi")
        Assignment.objects.create(project=project, worker=self.worker, fee=100)
        data = unpack(self.download(), self.form["secret"])
        data[Assignment._meta.label][0]["worker_id"] = self.admin.pk
        call_command("flush", interactive=False, verbosity=0)
        with self.assertRaises(IntegrityError):
            restore(data)
        self.assertFalse(any(model.objects.exists() for model in MODELS))
