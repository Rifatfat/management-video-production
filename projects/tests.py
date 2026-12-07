from concurrent.futures import ThreadPoolExecutor
from datetime import date
from secrets import token_urlsafe
from threading import Barrier
from unittest.mock import patch
from uuid import uuid4

from django.conf import settings
from django.db import DatabaseError, IntegrityError, connection, connections, transaction
from django.test import Client, TransactionTestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import User

from .models import Assignment, Project, ProjectAudit
from .selectors import project_rows


class ProjectAcceptanceTests(TransactionTestCase):
    def setUp(self):
        self.assertEqual(connection.vendor, "postgresql")
        self.assertEqual(connection.pg_version // 10000, 17)
        self.admin, self.actor = self.session("admin", User.Role.ADMIN)
        self.worker, self.budi = self.session("budi")
        self.citra = self.user("citra")
        self.dina = self.user("dina")

    def user(self, name, role=User.Role.WORKER):
        return User.objects.create(email=f"{name}@example.test", first_name=name.title(), role=role)

    def session(self, name, role=User.Role.WORKER):
        user = self.user(name, role)
        password = token_urlsafe(24)
        user.set_password(password)
        user.save(update_fields=["password"])
        browser = Client()
        self.assertEqual(browser.post(reverse("login"), {
            "username": user.email, "password": password,
        }).status_code, 302)
        return browser, user

    def data(self, **overrides):
        return {
            "name": "Company Profile", "client": "Klien Uji", "brief": "Brief bersama",
            "received_on": "2025-11-04", "starts_on": "2025-11-05", "deadline": "2025-11-20",
            "drive_url": "https://drive.google.com/drive/folders/example",
            "calendar_color": "biru", "internal_notes": "Catatan Rahasia 123",
            **overrides,
        }

    def create_project(self, **overrides):
        response = self.admin.post(reverse("project_create"), {
            **self.data(**overrides), "request_id": str(uuid4()),
        })
        self.assertEqual(response.status_code, 302)
        project = Project.objects.latest("pk")
        self.assertRedirects(response, self.detail(project))
        return project

    def detail(self, project):
        return reverse("project_detail", args=[project.pk])

    def action_url(self, project, operation, assignment=None):
        if assignment is not None:
            return reverse("assignment_action", args=[project.pk, assignment.pk, operation])
        return reverse("project_action", args=[project.pk, operation])

    def change(self, project, operation, assignment=None, browser=None, **data):
        project.refresh_from_db()
        return (browser or self.admin).post(self.action_url(project, operation, assignment), {
            "request_id": str(uuid4()), "version": project.version, **data,
        })

    def assign(self, project, worker, fee=1500000, role="Editor"):
        self.assertRedirects(self.change(
            project, "tambah-pekerja", worker=worker.pk, fee=fee, role=role,
        ), self.detail(project))
        return project.assignments.get(worker=worker)

    def test_ac03_ac04_worker_routes_and_project_payload(self):
        self.assertNotEqual(
            self.admin.cookies[settings.SESSION_COOKIE_NAME].value,
            self.worker.cookies[settings.SESSION_COOKIE_NAME].value,
        )
        project = self.create_project()
        private = self.create_project(name="Project Eksklusif")
        budi = self.assign(project, self.budi)
        self.assign(project, self.citra, fee=523456, role="Talent")
        self.assign(private, self.citra)
        Assignment.objects.filter(pk=budi.pk).update(paid_on=date(2025, 12, 5))

        for url in (reverse("home"), reverse("project_list")):
            response = self.worker.get(url)
            self.assertContains(response, project.name)
            self.assertNotContains(response, private.name)
        home = self.worker.get(reverse("home"))
        self.assertEqual(home.context["fee"], {"total": 1500000, "paid": 1500000, "unpaid": 0})
        self.assertContains(home, "Rp1.500.000")
        self.assertContains(home, "5 Des 2025")
        for secret in ("523456", "523.456", "2.023.456", "2023456", "Catatan Rahasia", self.citra.email):
            self.assertNotContains(home, secret)
        listing = self.worker.get(reverse("project_list"), {"worker": self.citra.pk, "payment": "unpaid"})
        self.assertContains(listing, project.name)
        self.assertIsNone(listing.context["fee"])
        self.assertNotContains(listing, self.citra.email)
        self.assertNotContains(listing, private.name)
        filters = {"worker": self.citra.pk, "payment": "unpaid", "q": project.name}
        admin_listing = self.admin.get(reverse("project_list"), filters)
        self.assertEqual(admin_listing.context["fee"], {"total": 523456, "paid": 0, "unpaid": 523456})
        self.assertNotContains(admin_listing, private.name)
        self.assertEqual(self.admin.get(reverse("project_list"), {**filters, "payment": "paid"}).context["projects"], [])
        response = self.worker.get(self.detail(project))
        for value in ("Rp1.500.000", "Sudah dibayar", "5 Des 2025", "Brief bersama", "Citra", "Talent"):
            self.assertContains(response, value)
        for secret in ("523456", "523.456", "2.023.456", "2023456", "Catatan Rahasia", self.citra.email):
            self.assertNotContains(response, secret)
        self.assertNotIn("internal_notes", response.context["project"])
        self.assertEqual(response.context["team"][1], {"name": "Citra", "roles": ["Talent"]})
        self.assertEqual(self.worker.get(self.detail(private)).status_code, 404)
        self.assertEqual(self.worker.get(reverse("project_create")).status_code, 403)
        self.assertEqual(self.worker.post(self.action_url(project, "status"), {}).status_code, 403)
        self.assertEqual(self.worker.get(reverse("report_pdf")).status_code, 403)

    def test_ac05_ac08_one_fee_per_worker_and_database_uniqueness(self):
        project = self.create_project()
        same_name = self.create_project()
        self.assertEqual(project.name, same_name.name)
        self.assertNotEqual(project.pk, same_name.pk)
        budi = self.assign(project, self.budi)
        self.assign(project, self.citra, fee=500000, role="Talent")
        self.assertRedirects(
            self.change(project, "tambah-peran", budi, role="Videografer"), self.detail(project),
        )
        budi.refresh_from_db()
        self.assertEqual(budi.fee, 1500000)
        self.assertEqual(list(budi.roles.values_list("name", flat=True)), ["Editor", "Videografer"])
        self.assertEqual(project.assignments.count(), 2)
        home = self.admin.get(reverse("home"))
        self.assertEqual(home.context["fee"], {"total": 2000000, "paid": 0, "unpaid": 2000000})
        self.assertContains(home, "Rp2.000.000")
        self.assertEqual(self.change(project, "tambah-peran", budi, role="eDItor").status_code, 409)
        self.assertEqual(self.change(
            project, "tambah-pekerja", worker=self.budi.pk, role="Editor", fee=0,
        ).status_code, 409)
        with self.assertRaises(IntegrityError), transaction.atomic():
            Assignment.objects.create(project=project, worker=self.budi, fee=0)

    def test_ac06_worker_correction_and_permanent_lock(self):
        project = self.create_project()
        assignment = self.assign(project, self.budi)
        self.assertRedirects(self.change(
            project, "koreksi-pekerja", assignment, worker=self.dina.pk,
        ), self.detail(project))
        assignment.refresh_from_db()
        self.assertEqual(assignment.worker_id, self.dina.pk)
        self.assertEqual(assignment.fee, 1500000)
        self.assertTrue(assignment.roles.filter(name="Editor").exists())
        self.assertEqual(self.worker.get(self.detail(project)).status_code, 404)
        self.assertRedirects(self.change(project, "hapus-pekerja", assignment), self.detail(project))
        assignment = self.assign(project, self.citra)
        for status in ("berjalan", "belum-mulai"):
            self.assertRedirects(self.change(project, "status", status=status), self.detail(project))
        for archived in (timezone.now(), None):
            Project.objects.filter(pk=project.pk).update(archived_at=archived)
            self.assertEqual(self.change(project, "hapus-pekerja", assignment).status_code, 409)
            self.assertEqual(self.change(
                project, "koreksi-pekerja", assignment, worker=self.budi.pk,
            ).status_code, 409)
        self.assertTrue(project.has_started)
        self.assertTrue(project.assignments.filter(pk=assignment.pk, worker=self.citra).exists())

    def test_ac07_ac09_reopen_and_pause_preserve_fee_and_dates(self):
        project = self.create_project()
        assignment = self.assign(project, self.budi)
        Assignment.objects.filter(pk=assignment.pk).update(paid_on=date(2025, 12, 5))
        self.assertRedirects(self.change(project, "status", status="selesai"), self.detail(project))
        self.assertEqual(self.change(
            project, "tambah-pekerja", worker=self.citra.pk, fee=1, role="Editor",
        ).status_code, 409)
        self.assertEqual(self.change(project, "status", status="belum-mulai").status_code, 409)
        self.assertRedirects(self.change(project, "status", status="berjalan"), self.detail(project))
        self.assign(project, self.citra, fee=0, role="Talent")
        self.assertRedirects(self.change(project, "status", status="ditunda"), self.detail(project))
        self.assertRedirects(self.change(project, "status", status="belum-mulai"), self.detail(project))
        self.assertEqual(self.change(project, "hapus-pekerja", assignment).status_code, 409)
        project.refresh_from_db()
        assignment.refresh_from_db()
        self.assertEqual(assignment.paid_on, date(2025, 12, 5))
        self.assertEqual(assignment.fee, 1500000)
        self.assertEqual(project.starts_on, date(2025, 11, 5))
        self.assertEqual(project.deadline, date(2025, 11, 20))
        self.assertTrue(project.has_started)
        self.assertEqual(project.assignments.count(), 2)
        self.assertContains(self.admin.get(self.detail(project)), "Tanpa bayaran")

    def test_ac10_wib_default_old_entry_and_project_edit(self):
        self.assertContains(
            self.admin.get(reverse("project_create")), f'value="{timezone.localdate().isoformat()}"',
        )
        project = self.create_project()
        created_at = project.created_at
        self.assertEqual(project.received_on, date(2025, 11, 4))
        self.assertEqual(timezone.localtime(created_at).date(), timezone.localdate())
        self.assertContains(self.admin.get(reverse("project_list"), {"month": "2025-11"}), project.name)
        self.assertNotContains(self.admin.get(reverse("project_list"), {"month": "2025-12"}), project.name)
        self.assertRedirects(
            self.change(project, "ubah", **self.data(received_on="2025-10-01")), self.detail(project),
        )
        project.refresh_from_db()
        self.assertEqual(project.received_on, date(2025, 10, 1))
        self.assertEqual(project.created_at, created_at)
        self.assertGreater(project.updated_at, created_at)

    def test_worker_deactivation_warning_and_negative_fee(self):
        project = self.create_project()
        self.assign(project, self.budi)
        self.assertRedirects(self.change(project, "status", status="berjalan"), self.detail(project))
        disable_url = reverse("update_worker", args=[self.budi.pk, "nonaktifkan"])
        self.assertContains(self.admin.get(disable_url), project.name)
        data = {"request_id": str(uuid4()), "version": self.budi.account_version}
        self.assertContains(self.admin.post(disable_url, data), project.name, status_code=400)
        self.assertEqual(self.admin.post(disable_url, {**data, "confirm_running": "on"}).status_code, 302)
        other = self.create_project(name="Project Baru")
        self.assertEqual(self.change(
            other, "tambah-pekerja", worker=self.budi.pk, fee=0, role="Editor",
        ).status_code, 409)
        self.assertEqual(self.change(
            other, "tambah-pekerja", worker=self.dina.pk, fee=-1, role="Editor",
        ).status_code, 400)
        self.assertTrue(project.assignments.filter(worker=self.budi).exists())
        self.assertEqual(self.worker.get(self.detail(project)).status_code, 302)

    def test_retries_and_atomic_audit(self):
        request_id = str(uuid4())
        data = {**self.data(), "request_id": request_id}
        url = reverse("project_create")
        first = self.admin.post(url, data)
        self.assertEqual(first.status_code, 302)
        retry = self.admin.post(url, data)
        self.assertEqual(retry.url, first.url)
        self.assertEqual(Project.objects.count(), 1)
        self.assertEqual(ProjectAudit.objects.count(), 1)
        self.assertEqual(self.admin.post(url, {**data, "name": "Perubahan"}).status_code, 409)

        project = Project.objects.get()
        assignment = self.assign(project, self.citra)
        project.refresh_from_db()
        remove_url = self.action_url(project, "hapus-pekerja", assignment)
        remove = {"request_id": str(uuid4()), "version": project.version}
        for _ in range(2):
            self.assertRedirects(self.admin.post(remove_url, remove), self.detail(project))
        project.refresh_from_db()
        saved_version = project.version
        self.assertEqual(project.history.filter(action="hapus-pekerja").count(), 1)
        with patch("projects.views.ProjectAudit.objects.create", side_effect=DatabaseError):
            with self.assertRaises(DatabaseError):
                self.change(project, "tambah-pekerja", worker=self.budi.pk, fee=100, role="Editor")
        project.refresh_from_db()
        self.assertEqual(project.version, saved_version)
        self.assertFalse(project.assignments.exists())

    def test_two_admins_cannot_overwrite_same_project_version(self):
        project = self.create_project()
        other, _ = self.session("admin-lain", User.Role.ADMIN)
        ready = Barrier(2)
        url = self.action_url(project, "status")

        def update(params):
            browser, status = params
            try:
                with connection.cursor() as cursor:
                    cursor.execute("SELECT pg_backend_pid()")
                    pid = cursor.fetchone()[0]
                ready.wait(timeout=10)
                response = browser.post(url, {
                    "request_id": str(uuid4()), "version": project.version, "status": status,
                })
                return pid, response.status_code
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as pool:
            first, second = pool.map(update, [(self.admin, "berjalan"), (other, "ditunda")])
        self.assertNotEqual(first[0], second[0])
        self.assertCountEqual([first[1], second[1]], [302, 409])
        project.refresh_from_db()
        self.assertEqual(project.version, 1)
        self.assertEqual(project.history.filter(action="status").count(), 1)

    def test_project_list_fee_uses_same_snapshot_when_another_admin_archives(self):
        project = self.create_project()
        self.assign(project, self.budi, fee=500000)
        other, _ = self.session("admin-lain", User.Role.ADMIN)

        def archive():
            try:
                return self.change(project, "arsipkan", browser=other, confirm_archive="on").status_code
            finally:
                connections.close_all()

        def rows_then_archive(*args):
            rows = project_rows(*args)
            with ThreadPoolExecutor(max_workers=1) as pool:
                self.assertEqual(pool.submit(archive).result(timeout=10), 302)
            return rows

        with patch("projects.views.project_rows", side_effect=rows_then_archive):
            response = self.admin.get(reverse("project_list"))

        self.assertEqual([row["id"] for row in response.context["projects"]], [project.pk])
        self.assertEqual(response.context["fee"], {"total": 500000, "paid": 0, "unpaid": 500000})

        active = self.admin.get(reverse("project_list")).context
        self.assertEqual(active["projects"], [])
        self.assertEqual(active["fee"], {"total": 0, "paid": 0, "unpaid": 0})
        archived = self.admin.get(reverse("project_archive"), {"payment": "unpaid"}).context
        self.assertEqual([row["id"] for row in archived["projects"]], [project.pk])
        self.assertEqual(archived["fee"], {"total": 500000, "paid": 0, "unpaid": 500000})

    def test_empty_dashboard_and_query_failure(self):
        response = self.admin.get(reverse("home"))
        self.assertContains(response, "Rp0", count=3)
        self.assertContains(response, "Belum ada project aktif")
        self.assertNotContains(response, "<progress")
        self.assertContains(self.worker.get(reverse("home")), "Rp0", count=3)
        with patch("accounts.views.home_data", side_effect=DatabaseError):
            for browser in (self.admin, self.worker):
                response = browser.get(reverse("home"))
                self.assertContains(response, "Data Beranda belum bisa dimuat", status_code=503)
                self.assertContains(response, "Coba lagi", status_code=503)
                self.assertNotContains(response, "Rp0", status_code=503)

        for browser in (self.admin, self.worker):
            with patch("projects.views.project_rows", side_effect=DatabaseError):
                response = browser.get(reverse("project_list"), {"q": "Profil"})
                self.assertContains(response, 'href="/project/?q=Profil"', status_code=503)
                self.assertNotContains(response, "Rp0", status_code=503)
            with patch("projects.views.render_project_detail", side_effect=DatabaseError):
                self.assertContains(browser.get(reverse("project_detail", args=[1])), "Coba lagi", status_code=503)

