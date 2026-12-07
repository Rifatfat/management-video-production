import re
from concurrent.futures import ThreadPoolExecutor
from secrets import token_urlsafe
from threading import Barrier
from unittest.mock import patch
from uuid import uuid4

from asgiref.sync import async_to_sync
from django.conf import settings
from django.contrib.auth.hashers import PBKDF2PasswordHasher
from django.contrib.sessions.models import Session
from django.db import DatabaseError, IntegrityError, connection, connections, transaction
from django.test import Client, TransactionTestCase, override_settings
from django.urls import reverse

from .models import AccountAudit, User


@override_settings(
    SECURE_SSL_REDIRECT=False,
    PASSWORD_HASHERS=["django.contrib.auth.hashers.PBKDF2PasswordHasher"],
)
class AccountAcceptanceTests(TransactionTestCase):
    def setUp(self):
        self.assertEqual(connection.vendor, "postgresql")
        self.assertEqual(connection.pg_version // 10000, 17)
        self.admin_password = token_urlsafe(24)
        self.admin = Client()
        self.other_admin = Client()
        for number, browser in enumerate((self.admin, self.other_admin), start=1):
            user = User(
                email=f"admin{number}@example.test", first_name=f"Admin {number}",
                role=User.Role.ADMIN,
            )
            user.set_password(self.admin_password)
            user.save()
            self.assertEqual(self.login(browser, user.email, self.admin_password).status_code, 302)

        self.create_url = reverse("create_worker")
        self.create_data = {
            "first_name": "Budi Uji", "email": "BUDI@Example.Test", "whatsapp": "081234567890",
            "request_id": str(uuid4()),
        }
        self.email = "budi@example.test"
        self.active_password = token_urlsafe(24)

    def login(self, browser, email, password, **extra):
        return browser.post(reverse("login"), {"username": email, "password": password, **extra})

    def temporary_password(self, response):
        self.assertIn("no-store", response.headers["Cache-Control"])
        match = re.search(rb'id="password-sementara">([\w-]+)</code>', response.content)
        self.assertIsNotNone(match)
        return match.group(1).decode()

    def create_worker(self):
        response = self.admin.post(self.create_url, self.create_data)
        self.assertEqual(response.status_code, 201)
        temporary = self.temporary_password(response)
        worker = User.objects.get(email=self.email)
        self.assertEqual(worker.whatsapp, "+6281234567890")
        self.assertTrue(worker.check_password(temporary))
        self.assertNotEqual(worker.password, temporary)
        return worker, temporary

    def set_password(self, browser, password):
        return browser.post(reverse("change_password"), {
            "new_password1": password, "new_password2": password,
        })

    def change_and_sign_in_twice(self, temporary):
        first, second = Client(), Client()
        self.assertEqual(self.login(first, self.email, temporary).status_code, 302)
        self.assertRedirects(self.set_password(first, self.active_password), reverse("home"))
        self.assertEqual(self.login(second, self.email, self.active_password).status_code, 302)
        keys = [browser.cookies[settings.SESSION_COOKIE_NAME].value for browser in (first, second)]
        self.assertNotEqual(*keys)
        self.assertEqual(Session.objects.filter(session_key__in=keys).count(), 2)
        return first, second

    def operation(self, worker, action):
        return reverse("update_worker", args=[worker.pk, action])

    def assert_secrets_absent(self, worker, *secrets):
        audit = str(list(worker.account_history.values()))
        for secret in secrets:
            self.assertNotIn(secret, audit)
        for url in (reverse("workers"), reverse("worker_profile", args=[worker.pk])):
            for browser in (self.admin, self.other_admin):
                response = browser.get(url)
                for secret in (worker.password, *secrets):
                    self.assertNotContains(response, secret)

    def test_ac01_create_login_with_temporary_password_and_force_change(self):
        self.assertContains(self.admin.get(reverse("home")), "Beranda admin")
        worker, temporary = self.create_worker()
        first, second = Client(), Client()
        for browser in (first, second):
            response = self.login(browser, "BuDi@EXAMPLE.TEST", temporary, next=reverse("workers"))
            self.assertRedirects(response, reverse("workers"), fetch_redirect_response=False)
            for url in (reverse("home"), reverse("workers"), self.create_url):
                self.assertRedirects(browser.get(url), reverse("change_password"))
            self.assertRedirects(
                browser.post(self.create_url, self.create_data), reverse("change_password"),
            )

        self.assertEqual(self.set_password(first, temporary).status_code, 400)
        self.assertRedirects(self.set_password(first, self.active_password), reverse("home"))
        self.assertContains(first.get(reverse("home")), "Beranda pekerja")
        self.assertEqual(first.get(reverse("workers")).status_code, 403)
        self.assertEqual(first.post(self.create_url, self.create_data).status_code, 403)
        self.assertEqual(first.post(self.operation(worker, "reset"), {}).status_code, 403)
        self.assertRedirects(second.get(reverse("home")), "/masuk/?next=/")
        self.assertEqual(self.login(Client(), self.email, temporary).status_code, 200)
        self.assertEqual(self.login(Client(), self.email, self.active_password).status_code, 302)
        worker.refresh_from_db()
        self.assertFalse(worker.must_change_password)
        self.assert_secrets_absent(worker, temporary, self.active_password)
        self.assertCountEqual(
            worker.account_history.values_list("action", flat=True), ["buat", "ganti-password"],
        )

    def test_ac02_reset_and_disable_revoke_existing_sessions(self):
        worker, temporary = self.create_worker()
        old_sessions = self.change_and_sign_in_twice(temporary)
        worker.refresh_from_db()
        reset_url = self.operation(worker, "reset")
        data = {"request_id": str(uuid4()), "version": worker.account_version}
        new_temporary = self.temporary_password(self.other_admin.post(reset_url, data))
        retry = self.other_admin.post(reset_url, data, follow=True)
        self.assertNotContains(retry, new_temporary)
        self.assertContains(retry, "Tindakan sudah diproses")
        for browser in old_sessions:
            self.assertRedirects(browser.get(reverse("home")), "/masuk/?next=/")
        self.assertEqual(self.login(Client(), self.email, self.active_password).status_code, 200)

        new_sessions = self.change_and_sign_in_twice(new_temporary)
        worker.refresh_from_db()
        disable_url = self.operation(worker, "nonaktifkan")
        data = {"request_id": str(uuid4()), "version": worker.account_version}
        profile = reverse("worker_profile", args=[worker.pk])
        self.assertRedirects(self.admin.post(disable_url, data), profile)
        self.assertRedirects(self.admin.post(disable_url, data), profile)
        for browser in new_sessions:
            self.assertRedirects(browser.get(reverse("home")), "/masuk/?next=/")
        self.assertEqual(self.login(Client(), self.email, self.active_password).status_code, 200)
        self.assertEqual(self.login(Client(), self.email, new_temporary).status_code, 200)
        worker.refresh_from_db()
        self.assertFalse(worker.is_active)
        self.assertFalse(worker.has_usable_password())
        self.assert_secrets_absent(worker, temporary, new_temporary, self.active_password)
        self.assertCountEqual(
            worker.account_history.values_list("action", flat=True),
            ["buat", "ganti-password", "reset", "ganti-password", "nonaktifkan"],
        )

    def test_password_hash_upgrade_requires_the_stored_hash_to_match(self):
        worker, temporary = self.create_worker()
        hasher = PBKDF2PasswordHasher()
        current_hash = hasher.encode(temporary, hasher.salt(), iterations=hasher.iterations // 2)
        worker.password = current_hash
        worker.save(update_fields=["password"])

        # An in-memory credential can differ from the persisted credential.
        local_password = token_urlsafe(24)
        worker.password = hasher.encode(local_password, hasher.salt(), iterations=hasher.iterations // 2)
        self.assertFalse(worker.check_password(local_password))
        self.assertFalse(async_to_sync(worker.acheck_password)(local_password))
        worker.refresh_from_db()
        self.assertEqual(worker.password, current_hash)

        self.assertEqual(self.login(Client(), worker.email, temporary).status_code, 302)
        worker.refresh_from_db()
        self.assertNotEqual(worker.password, current_hash)
        self.assertFalse(hasher.must_update(worker.password))
        self.assertTrue(worker.must_change_password)
        self.assertEqual(worker.account_version, 0)

    def test_replay_conflicts_stale_versions_and_database_email_uniqueness(self):
        worker, temporary = self.create_worker()
        retry = self.admin.post(self.create_url, self.create_data, follow=True)
        self.assertNotContains(retry, temporary)
        self.assertEqual(self.admin.post(self.create_url, {
            **self.create_data, "email": "other@example.test",
        }).status_code, 409)
        self.assertContains(self.other_admin.post(self.create_url, {
            **self.create_data, "request_id": str(uuid4()),
        }), "Email ini sudah digunakan", status_code=400)
        with self.assertRaises(IntegrityError), transaction.atomic():
            User.objects.bulk_create([User(email=self.email.upper(), first_name="Duplikat")])
        data = {"version": worker.account_version}
        self.assertEqual(self.admin.post(self.operation(worker, "reset"), {
            **data, "request_id": str(uuid4()),
        }).status_code, 200)
        self.assertEqual(self.other_admin.post(self.operation(worker, "nonaktifkan"), {
            **data, "request_id": str(uuid4()),
        }).status_code, 409)
        worker.refresh_from_db()
        self.assertTrue(worker.is_active)
        self.assertEqual(worker.account_history.count(), 2)

    def test_audit_failure_rolls_back_worker_mutation(self):
        worker, original = self.create_worker()
        with patch("accounts.views.AccountAudit.objects.create", side_effect=DatabaseError):
            with self.assertRaises(DatabaseError):
                self.admin.post(self.operation(worker, "reset"), {
                    "request_id": str(uuid4()), "version": worker.account_version,
                })
        worker.refresh_from_db()
        self.assertEqual(worker.account_version, 0)
        self.assertTrue(worker.check_password(original))
        self.assertEqual(worker.account_history.count(), 1)

    def test_concurrent_resets_with_the_same_version(self):
        worker, _ = self.create_worker()
        ready = Barrier(2)

        def reset(browser):
            try:
                with connection.cursor() as cursor:
                    cursor.execute("SELECT pg_backend_pid()")
                    pid = cursor.fetchone()[0]
                ready.wait(timeout=10)
                response = browser.post(self.operation(worker, "reset"), {
                    "request_id": str(uuid4()), "version": worker.account_version,
                })
                return pid, response.status_code
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as pool:
            first, second = pool.map(reset, (self.admin, self.other_admin))
        self.assertNotEqual(first[0], second[0])
        self.assertCountEqual([first[1], second[1]], [200, 409])
        self.assertEqual(worker.account_history.filter(action="reset").count(), 1)
        worker.refresh_from_db()
        self.assertEqual(worker.account_version, 1)

    def test_csrf_is_required_for_account_changes(self):
        browser = Client(enforce_csrf_checks=True)
        browser.get(reverse("login"))
        token = browser.cookies["csrftoken"].value
        email = "admin1@example.test"
        self.assertEqual(self.login(
            browser, email, self.admin_password, csrfmiddlewaretoken=token,
        ).status_code, 302)
        self.assertEqual(browser.post(self.create_url, self.create_data).status_code, 403)
        self.assertFalse(User.objects.filter(email=self.email).exists())

