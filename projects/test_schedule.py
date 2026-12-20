from datetime import date, timedelta
from secrets import token_urlsafe
from urllib.parse import parse_qs, urlsplit
from unittest.mock import patch
from uuid import uuid4

from django.db import DatabaseError, IntegrityError, connection, transaction
from django.test import Client, TransactionTestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from accounts.models import User

from .models import Activity, Assignment, AssignmentRole, Project


@override_settings(SECURE_SSL_REDIRECT=False)
class CalendarAcceptanceTests(TransactionTestCase):
    def setUp(self):
        self.assertEqual(connection.vendor, "postgresql")
        self.assertEqual(connection.pg_version // 10000, 17)
        self.admin, _ = self.session("admin", User.Role.ADMIN)
        self.worker, self.budi = self.session("budi", whatsapp="+6281234567890")
        self.citra = User.objects.create(email="citra@example.test", first_name="Citra")
        self.alpha = Project.objects.create(
            name="Project Alfa & Kru", calendar_color="biru", deadline=date(2027, 3, 27),
        )
        self.beta = Project.objects.create(name="Project Beta", calendar_color="ungu")
        self.alpha_budi = self.assign(self.alpha, self.budi, 1500000)
        self.alpha_citra = self.assign(self.alpha, self.citra, 598765)
        self.calendar = reverse("production_calendar")

    def session(self, name, role=User.Role.WORKER, whatsapp=""):
        user = User(email=f"{name}@example.test", first_name=name.title(), role=role, whatsapp=whatsapp)
        password = token_urlsafe(24)
        user.set_password(password)
        user.save()
        browser = Client()
        self.assertEqual(browser.post(reverse("login"), {
            "username": user.email, "password": password,
        }).status_code, 302)
        return browser, user

    def assign(self, project, worker, fee=0):
        assignment = Assignment.objects.create(project=project, worker=worker, fee=fee)
        AssignmentRole.objects.create(assignment=assignment, name="Kru")
        return assignment

    def data(self, project, **overrides):
        project.refresh_from_db()
        return {
            "request_id": str(uuid4()), "version": project.version, "name": "Shooting",
            "starts_on": "2027-03-25", "ends_on": "", "starts_at": "", "ends_at": "",
            "zone": "Asia/Jakarta", "location": "", "notes": "",
            **overrides,
        }

    def schedule(self, project, **overrides):
        url = reverse("activity_create", args=[project.pk])
        data = self.data(project, **overrides)
        review = self.admin.post(url, {**data, "step": "review"})
        self.assertContains(review, "Tinjau jadwal")
        response = self.admin.post(url, {**data, "step": "save", "review_token": review.context["review_token"]})
        event = Activity.objects.latest("pk")
        self.assertRedirects(response, reverse("activity_detail", args=[event.pk]))
        return event

    def change_status(self, project, status):
        project.refresh_from_db()
        url = reverse("project_action", args=[project.pk, "status"])
        response = self.admin.post(url, {
            "status": status, "version": project.version, "request_id": str(uuid4()),
        })
        self.assertEqual(response.status_code, 302)

    def test_ac17_nonconsecutive_days_color_deadline_and_detail(self):
        first = self.schedule(self.alpha, name="Shooting Alfa")
        second = self.schedule(self.alpha, name="Editing Alfa", starts_on="2027-03-27")
        third = self.schedule(self.beta, name="Shooting Beta", starts_on="2027-03-27")
        response = self.admin.get(self.calendar, {"month": "2027-03", "mode": "bulan"})
        self.assertContains(response, "data-date=")
        self.assertContains(response, "deadline-marker")
        days = dict(response.context["days"])
        self.assertEqual([row["event"].pk for row in days[date(2027, 3, 25)]], [first.pk])
        self.assertEqual(len(days[date(2027, 3, 26)]), 0)
        self.assertCountEqual([row["event"].pk for row in days[date(2027, 3, 27)] if "event" in row],
                              [second.pk, third.pk])
        self.assertEqual([row["project"].calendar_color for row in days[date(2027, 3, 25)]], ["biru"])
        self.assertEqual({row["project"].calendar_color for row in days[date(2027, 3, 27)]}, {"biru", "ungu"})
        for event in (first, second, third):
            self.assertContains(self.admin.get(reverse("activity_detail", args=[event.pk])), event.name)

        selection = {"month": "2027-03", "mode": "bulan", "hari": "2027-03-27"}
        for client, titles in (
            (self.admin, {"Editing Alfa", "Shooting Beta", self.alpha.name}),
            (self.worker, {"Editing Alfa", self.alpha.name}),
        ):
            response = client.get(self.calendar, selection)
            self.assertEqual(response.context["selected"], date(2027, 3, 27))
            self.assertEqual({row["title"] for row in response.context["selected_agenda"]}, titles)
        self.assertEqual(self.worker.get(self.calendar, {**selection, "hari": "2027-04-01"}).status_code, 400)

    def test_ac18_added_worker_access_and_no_private_fields(self):
        other, dina = self.session("dina")
        event = self.schedule(self.alpha, location="Studio uji", notes="Bawa lampu")
        other_event = self.schedule(self.beta, name="Kegiatan privat")
        url = reverse("activity_detail", args=[event.pk])
        self.assertEqual(other.get(url).status_code, 404)
        assign = reverse("project_action", args=[self.alpha.pk, "tambah-pekerja"])
        self.alpha.refresh_from_db()
        self.assertEqual(self.admin.post(assign, {
            "version": self.alpha.version, "request_id": str(uuid4()), "worker": dina.pk,
            "fee": 12, "role": "Asisten",
        }).status_code, 302)
        response = other.get(url)
        for expected in ("Studio uji", "Bawa lampu", "Dina", "Budi", "Citra"):
            self.assertContains(response, expected)
        for excluded in ("598765", "598.765", self.budi.whatsapp, "Siapkan WhatsApp", "Ubah jadwal"):
            self.assertNotContains(response, excluded)
        self.assertEqual(other.get(reverse("activity_detail", args=[other_event.pk])).status_code, 404)
        self.assertEqual(other.get(reverse("activity_edit", args=[self.alpha.pk, event.pk])).status_code, 403)
        agenda = other.get(self.calendar, {"month": "2027-03", "mode": "agenda"})
        self.assertContains(agenda, "Kru Budi, Citra, Dina")
        self.assertNotContains(agenda, "Kegiatan privat")

    def test_ac19_range_validation_and_explicit_zone(self):
        endpoint = reverse("activity_create", args=[self.alpha.pk])
        for invalid in (
            {"name": ""}, {"starts_on": ""}, {"ends_on": "2027-03-24"},
            {"ends_at": "10:00"}, {"starts_at": "11:00", "ends_at": "10:00"},
            {"starts_at": "22:00", "ends_on": "2027-03-26"},
            {"zone": "Invalid"},
        ):
            data = self.data(self.alpha, **invalid)
            self.assertEqual(self.admin.post(endpoint, {**data, "step": "save"}).status_code, 400)
        self.assertFalse(Activity.objects.exists())
        event = self.schedule(self.alpha, ends_on="2027-03-28", zone="Asia/Jayapura")
        detail = self.worker.get(reverse("activity_detail", args=[event.pk]))
        for label in ("25 Mar 2027", "28 Mar 2027", "Sepanjang hari", "WIT", "Asia/Jayapura"):
            self.assertContains(detail, label)
        self.assertNotContains(detail, "Lokasi")
        days = dict(self.worker.get(self.calendar, {"month": "2027-03"}).context["days"])
        for day in (25, 26, 27, 28):
            self.assertTrue(any(row.get("event") == event for row in days[date(2027, 3, day)]))
        with self.assertRaises(IntegrityError), transaction.atomic():
            Activity.objects.create(project=self.alpha, name="Buruk", starts_on=date(2027, 3, 25),
                                    ends_on=date(2027, 3, 24))

    def test_ac09_ac14_ac20_conflict_pause_and_fee_preservation(self):
        self.assign(self.beta, self.budi)
        self.schedule(self.beta, name="Shooting Beta", starts_at="08:00", ends_at="10:00")
        self.alpha_citra.fee = 500000
        self.alpha_citra.save(update_fields=["fee"])
        self.alpha_budi.paid_on = date(2025, 3, 20)
        self.alpha_budi.save(update_fields=["paid_on"])
        AssignmentRole.objects.create(assignment=self.alpha_budi, name="Editor")
        endpoint = reverse("activity_create", args=[self.alpha.pk])
        data = self.data(self.alpha, starts_at="10:30", ends_at="11:30", zone="Asia/Jayapura")
        review = self.admin.post(endpoint, {**data, "step": "review"})
        self.assertContains(review, "Bentrok jam")
        self.assertContains(review, "10.30–11.30 WIT")
        self.assertContains(review, "Shooting Beta")
        self.assertEqual(self.admin.post(endpoint, {**data, "step": "save", "review_token": review.context["review_token"]}).status_code, 302)
        untimed = self.data(self.alpha, name="Tanpa jam")
        review = self.admin.post(endpoint, {**untimed, "step": "review"})
        self.assertContains(review, "Ada kegiatan lain pada tanggal yang sama")
        self.assertNotContains(review, "Bentrok jam")
        self.assertContains(self.admin.post(endpoint, {**untimed, "step": "edit"}), 'value="Tanpa jam"')
        self.assertEqual(self.admin.post(endpoint, {**untimed, "step": "save", "review_token": review.context["review_token"]}).status_code, 302)
        before = list(self.alpha.activities.values())
        self.change_status(self.alpha, "selesai")
        self.change_status(self.alpha, "berjalan")
        self.change_status(self.alpha, "ditunda")
        self.assertEqual(list(self.alpha.activities.values()), before)
        self.alpha_budi.refresh_from_db()
        self.assertEqual(self.alpha_budi.paid_on, date(2025, 3, 20))
        agenda = self.worker.get(self.calendar, {"month": "2027-03", "mode": "agenda"})
        self.assertContains(agenda, "Ditunda")
        self.assertContains(agenda, "Deadline")
        self.assertEqual(self.admin.get(reverse("home")).context["fee"],
                         {"total": 2000000, "paid": 1500000, "unpaid": 500000})
        report = self.admin.get(reverse("report"), {"q": "Project Alfa"})
        self.assertEqual(report.context["project_count"], 1)
        self.assertEqual(report.context["fee"], {"total": 2000000, "paid": 1500000, "unpaid": 500000})

    def test_ac21_whatsapp_uses_last_saved_schedule_and_correct_number(self):
        event = self.schedule(self.alpha, starts_at="09:00", ends_at="11:00", location="Lama")
        edit = reverse("activity_edit", args=[self.alpha.pk, event.pk])
        data = self.data(self.alpha, starts_on="2027-03-27", starts_at="10:00", ends_at="12:00",
                         zone="Asia/Jayapura", location="Papua")
        review = self.admin.post(edit, {**data, "step": "review"})
        self.assertEqual(self.admin.post(edit, {**data, "step": "save", "review_token": review.context["review_token"]}).status_code, 302)
        whatsapp = reverse("activity_whatsapp", args=[event.pk, self.alpha_budi.pk])
        response = self.admin.get(whatsapp)
        self.assertContains(response, "tekan Kirim di WhatsApp")
        link = urlsplit(response.context["url"])
        self.assertEqual(link.netloc, "wa.me")
        self.assertEqual(link.path, "/6281234567890/")
        self.assertIn("%26", link.query)
        message = parse_qs(link.query)["text"][0]
        for label in ("Jadwal lama", "25 Mar 2027", "WIB", "Jadwal baru", "27 Mar 2027",
                      "10.00–12.00 WIT", "Papua", self.alpha.name, f"/project/{self.alpha.pk}/"):
            self.assertIn(label, message)
        for secret in ("598765", "598.765", "Citra"):
            self.assertNotIn(secret, message)
        self.assertNotContains(response, "Sudah terkirim")
        self.assertEqual(self.worker.get(whatsapp).status_code, 403)
        missing = reverse("activity_whatsapp", args=[event.pk, self.alpha_citra.pk])
        self.assertContains(self.admin.get(missing), "Nomor WhatsApp pekerja belum diisi")
        User.objects.filter(pk=self.citra.pk).update(whatsapp="invalid")
        self.assertContains(self.admin.get(missing), "Format nomor WhatsApp pekerja tidak valid")
        wrong_project = self.assign(self.beta, self.budi)
        self.assertEqual(self.admin.get(reverse("activity_whatsapp", args=[event.pk, wrong_project.pk])).status_code, 404)
        self.assertEqual(event.history.count(), 2)

    def test_reminders_retry_stale_and_database_errors(self):
        today = timezone.localdate()
        Project.objects.update(deadline=None)
        self.assertContains(self.admin.get(self.calendar), "Belum ada kegiatan")
        self.alpha.deadline = today + timedelta(days=2)
        self.alpha.save(update_fields=["deadline"])
        self.beta.deadline = today - timedelta(days=1)
        self.beta.save(update_fields=["deadline"])
        url = reverse("activity_create", args=[self.alpha.pk])
        data = self.data(self.alpha, name="Persiapan", starts_on=(today + timedelta(days=1)).isoformat())
        other, _ = self.session("adminlain", User.Role.ADMIN)
        first = self.admin.post(url, {**data, "step": "save"})
        self.assertEqual(first.status_code, 302)
        self.assertEqual(self.admin.post(url, {**data, "step": "save"}).url, first.url)
        self.assertEqual(other.post(url, {**data, "request_id": str(uuid4()), "step": "save"}).status_code, 409)
        for browser in (self.admin, other, self.worker):
            self.assertContains(browser.get(reverse("home")), "Persiapan")
        self.assertContains(other.get(reverse("home")), "Project Beta")
        self.assertNotContains(self.worker.get(reverse("home")), "Project Beta")
        self.alpha.refresh_from_db()
        pay = reverse("assignment_action", args=[self.alpha.pk, self.alpha_budi.pk, "catat-bayar"])
        self.assertEqual(self.admin.post(pay, {
            "request_id": str(uuid4()), "version": self.alpha.version,
            "paid_on": today.isoformat(), "payment_method": "transfer",
        }).status_code, 302)
        self.assertEqual(other.get(reverse("home")).context["fee"]["paid"], 1500000)
        self.assertContains(self.worker.get(reverse("home")), "Sudah dibayar")
        self.assertNotContains(self.worker.get(reverse("home")), "598.765")
        with patch("projects.calendar_views.schedule_entries", side_effect=DatabaseError):
            self.assertContains(self.admin.get(self.calendar), "Data Kalender belum bisa dimuat", status_code=503)
        with patch("projects.selectors.schedule_entries", side_effect=DatabaseError):
            self.assertContains(self.admin.get(reverse("home")), "Data Beranda belum bisa dimuat", status_code=503)

    def test_operational_day_uses_wib_for_timed_events(self):
        self.schedule(self.alpha, name="Papua dini hari", starts_at="00:10", ends_at="01:00", zone="Asia/Jayapura")
        with patch("projects.selectors.timezone.localdate", return_value=date(2027, 3, 24)):
            upcoming = self.worker.get(reverse("home")).context["upcoming"]
        self.assertEqual(upcoming[0]["title"], "Papua dini hari")
        self.assertEqual(upcoming[0]["date"], date(2027, 3, 24))

