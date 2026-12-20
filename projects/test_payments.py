from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime
from io import BytesIO
from secrets import token_urlsafe
from threading import Barrier
from unittest.mock import patch
from uuid import uuid4

from django.db import DatabaseError, connection, connections
from django.test import Client, TransactionTestCase, override_settings
from django.urls import reverse
from pypdf import PdfReader

from accounts.models import User

from .models import Assignment, AssignmentRole, Project, ProjectAudit


@override_settings(SECURE_SSL_REDIRECT=False)
class PaymentAcceptanceTests(TransactionTestCase):
    def setUp(self):
        self.assertEqual(connection.vendor, "postgresql")
        self.assertEqual(connection.pg_version // 10000, 17)
        self.admin, self.actor = self.session("Admin", User.Role.ADMIN)
        self.worker, self.budi = self.session("Budi")
        self.citra = User.objects.create(email="citra@example.test", first_name="Citra")
        self.project = Project.objects.create(
            name="Profil Usaha", client="Klien Uji", received_on=date(2025, 11, 4),
        )
        self.budi_assignment = self.add(self.project, self.budi, 1500000, "Editor", "Videografer")
        self.citra_assignment = self.add(self.project, self.citra, 500000, "Talent")
        self.detail = reverse("project_detail", args=[self.project.pk])

    def session(self, name, role=User.Role.WORKER):
        user = User(email=f"{name.lower()}@example.test", first_name=name, role=role)
        password = token_urlsafe(24)
        user.set_password(password)
        user.save()
        browser = Client()
        self.assertEqual(browser.post(reverse("login"), {
            "username": user.email, "password": password,
        }).status_code, 302)
        return browser, user

    def add(self, project, worker, fee, *roles):
        assignment = Assignment.objects.create(project=project, worker=worker, fee=fee)
        AssignmentRole.objects.bulk_create([
            AssignmentRole(assignment=assignment, name=role) for role in roles
        ])
        return assignment

    def action(self, operation, assignment=None):
        if assignment is None:
            return reverse("project_action", args=[self.project.pk, operation])
        return reverse("assignment_action", args=[self.project.pk, assignment.pk, operation])

    def mutate(self, operation, assignment=None, **data):
        self.project.refresh_from_db()
        return self.admin.post(self.action(operation, assignment), {
            "request_id": str(uuid4()), "version": self.project.version, **data,
        })

    def pay(self, assignment, **overrides):
        return self.mutate("catat-bayar", assignment, **{
            "paid_on": "2025-12-05", "payment_method": "transfer", "payment_note": "Catatan privat",
            **overrides,
        })

    def test_ac11_ac12_ac14_payment_and_summary(self):
        self.assertContains(self.worker.get(self.detail), "Belum dibayar")
        self.assertEqual(self.pay(self.budi_assignment, paid_on="").status_code, 400)
        self.assertEqual(self.pay(self.budi_assignment, payment_method="").status_code, 400)
        self.assertRedirects(self.mutate("status", status="berjalan"), self.detail)
        self.assertRedirects(self.pay(self.budi_assignment), self.detail)
        self.budi_assignment.refresh_from_db()
        self.assertEqual(self.budi_assignment.paid_on, date(2025, 12, 5))
        self.assertEqual(self.budi_assignment.payment_method, "transfer")
        self.assertEqual(self.budi_assignment.payment_recorded_by, self.actor)
        self.assertIsNotNone(self.budi_assignment.payment_recorded_at)
        self.assertContains(self.admin.get(self.detail), "Transfer bank")
        response = self.worker.get(self.detail)
        for label in ("Sudah dibayar", "5 Des 2025", "Rp1.500.000"):
            self.assertContains(response, label)
        for secret in ("Rp500.000", "Transfer bank", "Catatan privat"):
            self.assertNotContains(response, secret)
        self.assertEqual(self.worker.post(
            self.action("catat-bayar", self.citra_assignment), {},
        ).status_code, 403)
        self.assertEqual(self.admin.get(reverse("home")).context["fee"], {
            "total": 2000000, "paid": 1500000, "unpaid": 500000,
        })

        unpaid_before = self.admin.get(reverse("home")).context["fee"]["unpaid"]
        dina = User.objects.create(email="dina@example.test", first_name="Dina")
        free = self.add(self.project, dina, 0, "Asisten")
        self.assertEqual(self.pay(free).status_code, 409)
        self.assertEqual(self.admin.get(reverse("home")).context["fee"]["unpaid"], unpaid_before)
        self.assertContains(self.admin.get(self.detail), "Tanpa bayaran")
        self.assertEqual(self.mutate(
            "koreksi-fee", free, fee=-1, keep_paid="no", reason="Koreksi",
        ).status_code, 400)

    def test_payment_date_cannot_be_later_than_the_current_wib_date(self):
        with patch("django.utils.timezone.now", return_value=datetime(2026, 11, 29, 18, tzinfo=UTC)):
            response = self.pay(self.budi_assignment, paid_on="2026-12-01")
            self.assertContains(response, "Tanggal bayar tidak boleh setelah hari ini (WIB).", status_code=400)
            self.budi_assignment.refresh_from_db()
            self.assertIsNone(self.budi_assignment.paid_on)
            self.project.refresh_from_db()
            self.assertEqual(self.project.version, 0)
            self.assertFalse(self.project.history.filter(action=ProjectAudit.Action.PAY).exists())

            self.assertRedirects(self.pay(self.budi_assignment, paid_on="2026-11-30"), self.detail)
            self.budi_assignment.refresh_from_db()
            self.assertEqual(self.budi_assignment.paid_on, date(2026, 11, 30))

    def test_ac13_correction_preserves_history_and_requires_explicit_status(self):
        self.assertRedirects(self.pay(self.budi_assignment), self.detail)
        assignment = self.budi_assignment
        self.assertEqual(self.mutate("koreksi-fee", assignment, fee=1600000, keep_paid="yes").status_code, 400)
        self.assertEqual(self.mutate(
            "koreksi-fee", assignment, fee=1600000, reason="Nominal salah",
        ).status_code, 400)
        self.assertRedirects(self.mutate(
            "koreksi-fee", assignment, fee=1600000, keep_paid="yes", reason="Nominal salah",
        ), self.detail)
        assignment.refresh_from_db()
        self.assertEqual(assignment.fee, 1600000)
        self.assertEqual(assignment.paid_on, date(2025, 12, 5))
        self.assertEqual(assignment.payment_recorded_by, self.actor)
        self.assertEqual(self.mutate(
            "koreksi-fee", assignment, fee=0, keep_paid="yes", reason="Pekerjaan tanpa fee",
        ).status_code, 409)
        self.assertRedirects(self.mutate(
            "koreksi-fee", assignment, fee=1600000, keep_paid="no", reason="Status tercatat keliru",
        ), self.detail)
        assignment.refresh_from_db()
        self.assertIsNone(assignment.paid_on)
        self.assertEqual(assignment.payment_method, "")
        self.assertRedirects(self.pay(assignment), self.detail)
        self.assertRedirects(self.mutate(
            "koreksi-fee", assignment, fee=0, keep_paid="no", reason="Pekerjaan tanpa fee",
        ), self.detail)
        assignment.refresh_from_db()
        self.assertEqual(assignment.payment_status, "Tanpa bayaran")
        correction = self.project.history.filter(action="koreksi-fee").first()
        self.assertEqual(correction.changes["before"]["fee"], 1600000)
        self.assertEqual(correction.changes["before"]["paid_on"], "2025-12-05")
        self.assertEqual(correction.changes["after"]["fee"], 0)
        self.assertEqual(correction.changes["reason"], "Pekerjaan tanpa fee")
        self.assertEqual(correction.actor, self.actor)
        self.assertEqual(self.project.history.filter(action="catat-bayar").count(), 2)
        self.assertContains(self.admin.get(self.detail), "Pekerjaan tanpa fee")

    def test_ac15_ac16_concurrent_payment_and_retry(self):
        other, _ = self.session("Admin2", User.Role.ADMIN)
        ready = Barrier(2)
        url = self.action("catat-bayar", self.budi_assignment)

        def pay(browser):
            data = {
                "request_id": str(uuid4()), "version": self.project.version,
                "paid_on": "2025-12-05", "payment_method": "transfer",
            }
            try:
                with connection.cursor() as cursor:
                    cursor.execute("SELECT pg_backend_pid()")
                    pid = cursor.fetchone()[0]
                ready.wait(timeout=10)
                response = browser.post(url, data)
                return pid, browser, data, response
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as pool:
            first, second = pool.map(pay, [self.admin, other])
        self.assertNotEqual(first[0], second[0])
        self.assertCountEqual([first[3].status_code, second[3].status_code], [302, 409])
        for _, browser, data, response in (first, second):
            if response.status_code == 302:
                self.assertRedirects(browser.post(url, data), self.detail)
                self.assertEqual(browser.post(url, {**data, "payment_method": "tunai"}).status_code, 409)
            else:
                self.assertContains(response, "Muat ulang detail", status_code=409)
        self.assertEqual(self.project.history.filter(action="catat-bayar").count(), 1)
        self.budi_assignment.refresh_from_db()
        self.assertEqual(self.budi_assignment.paid_on, date(2025, 12, 5))

    def test_payment_rolls_back_if_audit_fails(self):
        with patch.object(ProjectAudit.objects, "create", side_effect=DatabaseError):
            with self.assertRaises(DatabaseError):
                self.pay(self.budi_assignment)
        self.budi_assignment.refresh_from_db()
        self.project.refresh_from_db()
        self.assertIsNone(self.budi_assignment.paid_on)
        self.assertEqual(self.project.version, 0)
        self.assertFalse(self.project.history.exists())

    def test_ac06_ac22_ac23_real_archive_restore_and_unpaid_access(self):
        self.assertRedirects(self.mutate("status", status="berjalan"), self.detail)
        self.assertRedirects(self.mutate("status", status="belum-mulai"), self.detail)
        self.assertContains(self.admin.get(self.action("arsipkan")), "Pekerjaan berstatus belum mulai")
        self.assertEqual(self.mutate("arsipkan").status_code, 409)
        self.assertRedirects(self.mutate("arsipkan", confirm_archive="on"), self.detail)
        self.assertNotContains(self.admin.get(reverse("project_list")), self.project.name)
        self.assertNotContains(self.worker.get(reverse("project_list")), self.project.name)
        self.assertContains(self.admin.get(reverse("project_archive")), self.project.name)
        self.assertContains(self.worker.get(reverse("worker_history"), {"month": "2025-11"}), self.project.name)
        self.assertContains(self.worker.get(self.detail), "Arsip")
        debt = self.admin.get(reverse("report"), {"payment": "unpaid"})
        self.assertContains(debt, self.detail)
        self.assertEqual(debt.context["fee"]["unpaid"], 2000000)
        self.assertEqual(self.admin.get(reverse("home")).context["fee"]["unpaid"], 2000000)
        self.assertRedirects(self.pay(self.budi_assignment), self.detail)
        self.assertRedirects(self.mutate("pulihkan"), self.detail)
        self.project.refresh_from_db()
        self.budi_assignment.refresh_from_db()
        self.assertEqual(self.project.status, Project.Status.NOT_STARTED)
        self.assertTrue(self.project.has_started)
        self.assertIsNone(self.project.archived_at)
        self.assertEqual(self.budi_assignment.paid_on, date(2025, 12, 5))
        self.assertEqual(self.mutate("hapus-pekerja", self.budi_assignment).status_code, 409)
        self.assertContains(self.admin.get(reverse("project_list")), self.project.name)

    def read_during_archive_and_payment(self, route):
        reader, _ = self.session("Admin2", User.Role.ADMIN)
        changed = False

        def archive_and_pay():
            try:
                self.assertEqual(self.mutate("arsipkan", confirm_archive="on").status_code, 302)
                self.assertEqual(self.pay(self.budi_assignment).status_code, 302)
            finally:
                connections.close_all()

        def after_project_query(execute, sql, params, many, context):
            nonlocal changed
            result = execute(sql, params, many, context)
            if not changed and 'FROM "projects_project"' in sql:
                changed = True
                with ThreadPoolExecutor(max_workers=1) as pool:
                    pool.submit(archive_and_pay).result(timeout=10)
            return result

        filters = {"archive": "active", "worker": self.budi.pk}
        with connection.execute_wrapper(after_project_query):
            response = reader.get(reverse(route), filters)
        self.assertTrue(changed)
        self.assertEqual(response.status_code, 200)
        refreshed = reader.get(reverse("report"), filters)
        self.assertEqual(refreshed.context["rows"], [])
        archived = reader.get(reverse("report"), {**filters, "archive": "archived"})
        self.assertEqual(archived.context["fee"], {"total": 1500000, "paid": 1500000, "unpaid": 0})
        return response

    def test_report_snapshot_during_archive_and_payment(self):
        response = self.read_during_archive_and_payment("report")
        self.assertEqual(response.context["fee"], {"total": 1500000, "paid": 0, "unpaid": 1500000})
        self.assertContains(response, self.project.name)
        self.assertContains(response, "Belum dibayar")

    def test_pdf_snapshot_during_archive_and_payment(self):
        response = self.read_during_archive_and_payment("report_pdf")
        pdf = PdfReader(BytesIO(response.content))
        text = " ".join(pdf.pages[0].extract_text().split())
        for value in ("Project aktif", self.project.name, "Sudah dibayar Rp0",
                      "Belum dibayar Rp1.500.000", "Videografer"):
            self.assertIn(value, text)
        self.assertNotIn("5 Des 2025", text)

    def test_ac03_ac24_ac25_ac26_filtered_pdf_and_inactive_worker(self):
        self.assertRedirects(self.pay(self.budi_assignment), self.detail)
        self.assertRedirects(self.mutate("arsipkan", confirm_archive="on"), self.detail)
        other = Project.objects.create(name="Project Desember", received_on=date(2025, 12, 1))
        self.add(other, self.budi, 860000, "Editor")
        disabled = reverse("update_worker", args=[self.budi.pk, "nonaktifkan"])
        self.assertEqual(self.admin.post(disabled, {
            "request_id": str(uuid4()), "version": self.budi.account_version,
        }).status_code, 302)

        screen_url = reverse("report")
        pdf_url = reverse("report_pdf")
        self.assertEqual(self.worker.get(pdf_url).status_code, 302)
        active_worker, _ = self.session("Pekerja", User.Role.WORKER)
        self.assertEqual(active_worker.get(screen_url).status_code, 403)
        self.assertEqual(active_worker.get(pdf_url).status_code, 403)
        self.assertEqual(active_worker.get(reverse("report_preview")).status_code, 403)
        november = self.admin.get(screen_url, {"month": "2025-11"})
        self.assertEqual(november.context["project_count"], 1)
        self.assertEqual(november.context["fee"], {"total": 2000000, "paid": 1500000, "unpaid": 500000})

        filters = {"month": "2025-11", "worker": self.budi.pk, "archive": "archived"}
        html = self.admin.get(screen_url, filters)
        self.assertEqual(html.context["project_count"], 1)
        self.assertEqual(html.context["fee"], {"total": 1500000, "paid": 1500000, "unpaid": 0})
        self.assertContains(html, "Project yang melibatkan pekerja terpilih")
        self.assertContains(html, "Akun nonaktif")
        response = self.admin.get(pdf_url, filters)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["Content-Type"], "application/pdf")
        self.assertIn("no-store", response.headers["Cache-Control"])
        self.assertIn("attachment", response.headers["Content-Disposition"])
        preview = self.admin.get(reverse("report_preview"), filters)
        self.assertEqual(preview.status_code, 200)
        self.assertIn("inline", preview.headers["Content-Disposition"])
        pdf = PdfReader(BytesIO(response.content))
        self.assertEqual(len(pdf.pages), 1)
        pdf_text = " ".join(pdf.pages[0].extract_text().split())
        for value in ("November 2025", "Dicetak", "WIB", "Profil Usaha", "Klien Uji", "5 Des 2025",
                      "Sudah dibayar", "Rp1.500.000", "Rp0", "Videografer", "Akun nonaktif"):
            self.assertIn(value, pdf_text)
        for excluded in ("Rp500.000", "Rp860.000", "Citra", "Project Desember", "Catatan privat"):
            self.assertNotIn(excluded, pdf_text)
        self.assertEqual(self.admin.get(pdf_url, {"month": "salah"}).status_code, 400)

