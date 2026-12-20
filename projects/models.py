from django.conf import settings
from django.db import models
from django.db.models.functions import Lower
from django.utils import timezone


class Project(models.Model):
    class Status(models.TextChoices):
        NOT_STARTED = "belum-mulai", "Belum mulai"
        RUNNING = "berjalan", "Berjalan"
        PAUSED = "ditunda", "Ditunda"
        DONE = "selesai", "Selesai"

    class Color(models.TextChoices):
        BLUE = "biru", "Biru"
        GREEN = "hijau", "Hijau"
        AMBER = "amber", "Amber"
        PURPLE = "ungu", "Ungu"

    name = models.CharField("Nama project", max_length=160)
    client = models.CharField("Klien", max_length=160, blank=True)
    brief = models.TextField("Brief", max_length=10000, blank=True)
    received_on = models.DateField("Tanggal masuk", default=timezone.localdate, db_index=True)
    starts_on = models.DateField("Tanggal mulai", null=True, blank=True)
    deadline = models.DateField("Deadline", null=True, blank=True)
    drive_url = models.URLField("Tautan folder Google Drive", max_length=1000, blank=True)
    calendar_color = models.CharField(
        "Warna kalender", max_length=5, choices=Color, default=Color.BLUE,
    )
    internal_notes = models.TextField("Catatan internal", max_length=10000, blank=True)
    status = models.CharField("Status project", max_length=11, choices=Status, default=Status.NOT_STARTED)
    has_started = models.BooleanField(default=False)
    archived_at = models.DateTimeField(null=True, blank=True)
    version = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(calendar_color__in=["biru", "hijau", "amber", "ungu"]),
                name="project_color_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(status__in=["belum-mulai", "berjalan", "ditunda", "selesai"]),
                name="project_status_valid",
            ),
            models.CheckConstraint(
                condition=~models.Q(status__in=["berjalan", "selesai"]) | models.Q(has_started=True),
                name="project_started_for_running_or_done",
            ),
            models.CheckConstraint(
                condition=models.Q(starts_on=None) | models.Q(deadline=None)
                | models.Q(deadline__gte=models.F("starts_on")),
                name="project_deadline_on_or_after_start",
            ),
        ]

    @property
    def can_correct_worker(self):
        return self.status == self.Status.NOT_STARTED and not self.has_started


class Assignment(models.Model):
    class Method(models.TextChoices):
        TRANSFER = "transfer", "Transfer bank"
        CASH = "tunai", "Tunai"
        OTHER = "lainnya", "Lainnya"

    project = models.ForeignKey(Project, on_delete=models.PROTECT, related_name="assignments")
    worker = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="project_assignments",
    )
    fee = models.PositiveBigIntegerField("Fee (rupiah)")
    paid_on = models.DateField("Tanggal bayar", null=True, blank=True)
    payment_method = models.CharField("Metode pembayaran", max_length=8, choices=Method, blank=True)
    payment_note = models.CharField("Keterangan pembayaran", max_length=500, blank=True)
    payment_recorded_at = models.DateTimeField(null=True, blank=True)
    payment_recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="+",
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["project", "worker"], name="project_worker_unique"),
            models.CheckConstraint(
                condition=models.Q(paid_on=None) | models.Q(fee__gt=0),
                name="assignment_only_positive_fee_payable",
            ),
            models.CheckConstraint(
                condition=models.Q(paid_on__isnull=False) | models.Q(
                    payment_method="", payment_note="", payment_recorded_at=None,
                    payment_recorded_by=None,
                ),
                name="unpaid_assignment_without_payment_metadata",
            ),
        ]

    @property
    def payment_status(self):
        if self.fee == 0:
            return "Tanpa bayaran"
        return "Sudah dibayar" if self.paid_on else "Belum dibayar"


class AssignmentRole(models.Model):
    assignment = models.ForeignKey(Assignment, on_delete=models.CASCADE, related_name="roles")
    name = models.CharField("Peran", max_length=80)

    class Meta:
        ordering = ["pk"]
        constraints = [
            models.UniqueConstraint(
                "assignment", Lower("name"), name="assignment_role_unique_ci",
            ),
        ]


class Activity(models.Model):
    class Zone(models.TextChoices):
        WIB = "Asia/Jakarta", "WIB"
        WITA = "Asia/Makassar", "WITA"
        WIT = "Asia/Jayapura", "WIT"

    project = models.ForeignKey(Project, on_delete=models.PROTECT, related_name="activities")
    name = models.CharField("Nama kegiatan", max_length=160)
    starts_on = models.DateField("Tanggal mulai", db_index=True)
    ends_on = models.DateField("Tanggal akhir", db_index=True)
    starts_at = models.TimeField("Jam mulai", blank=True, null=True)
    ends_at = models.TimeField("Jam akhir", blank=True, null=True)
    zone = models.CharField("Zona waktu", max_length=13, choices=Zone, default=Zone.WIB)
    location = models.CharField("Lokasi", max_length=200, blank=True)
    notes = models.TextField("Keterangan", max_length=2000, blank=True)

    class Meta:
        ordering = ["starts_on", models.F("starts_at").asc(nulls_first=True), "pk"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(ends_on__gte=models.F("starts_on")),
                name="activity_date_range_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(starts_at=None, ends_at=None)
                | models.Q(starts_at__isnull=False, ends_at__isnull=False, ends_on__gt=models.F("starts_on"))
                | (models.Q(starts_at__isnull=False, ends_on=models.F("starts_on"))
                   & (models.Q(ends_at=None) | models.Q(ends_at__gte=models.F("starts_at")))),
                name="activity_time_range_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(zone__in=["Asia/Jakarta", "Asia/Makassar", "Asia/Jayapura"]),
                name="activity_zone_valid",
            ),
        ]


class ProjectAudit(models.Model):
    class Action(models.TextChoices):
        CREATE = "buat", "Membuat project"
        EDIT = "ubah", "Mengubah data project"
        STATUS = "status", "Mengubah status project"
        ASSIGN = "tambah-pekerja", "Menambah pekerja"
        ROLE = "tambah-peran", "Menambah peran"
        REASSIGN = "koreksi-pekerja", "Mengoreksi pekerja"
        REMOVE = "hapus-pekerja", "Menghapus penugasan"
        PAY = "catat-bayar", "Mencatat pembayaran"
        CORRECT = "koreksi-fee", "Mengoreksi fee atau pembayaran"
        ARCHIVE = "arsipkan", "Mengarsipkan project"
        RESTORE = "pulihkan", "Memulihkan project"
        SCHEDULE = "tambah-kegiatan", "Menjadwalkan kegiatan"
        RESCHEDULE = "ubah-kegiatan", "Mengubah jadwal kegiatan"

    project = models.ForeignKey(Project, on_delete=models.PROTECT, related_name="history")
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    action = models.CharField(max_length=16, choices=Action)
    created_at = models.DateTimeField(auto_now_add=True)
    request_id = models.UUIDField()
    request_digest = models.CharField(max_length=64)
    changes = models.JSONField(default=dict)
    activity = models.ForeignKey(
        Activity, on_delete=models.PROTECT, null=True, blank=True, related_name="history",
    )

    class Meta:
        ordering = ["-created_at", "-pk"]
        constraints = [
            models.UniqueConstraint(fields=["actor", "request_id"], name="project_audit_unique_request"),
        ]

