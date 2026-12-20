from urllib.parse import urlsplit

from django import forms
from django.utils import timezone

from accounts.forms import ActionForm, VersionedActionForm
from accounts.models import User

from .models import Activity, Assignment, Project
from .schedule import ACTIVITY_FIELDS


class ActivityForm(VersionedActionForm):
    name = forms.CharField(label="Nama kegiatan", max_length=160)
    starts_on = forms.DateField(
        label="Tanggal mulai", widget=forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
    )
    ends_on = forms.DateField(
        label="Tanggal akhir (opsional)", required=False,
        widget=forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
    )
    starts_at = forms.TimeField(
        label="Jam mulai (opsional)", required=False,
        widget=forms.TimeInput(format="%H:%M", attrs={"type": "time"}),
        help_text="Kosongkan kedua jam untuk kegiatan sepanjang hari.",
    )
    ends_at = forms.TimeField(
        label="Jam akhir (opsional)", required=False,
        widget=forms.TimeInput(format="%H:%M", attrs={"type": "time"}),
    )
    zone = forms.ChoiceField(
        label="Zona waktu", choices=[(zone, f"{zone.label} · {zone.value}") for zone in Activity.Zone],
    )
    location = forms.CharField(label="Lokasi", required=False, max_length=200)
    notes = forms.CharField(
        label="Keterangan", required=False, max_length=2000, widget=forms.Textarea(attrs={"rows": 3}),
    )

    def clean(self):
        data = super().clean()
        start = data.get("starts_on")
        end = data.get("ends_on") or start
        begin = data.get("starts_at")
        finish = data.get("ends_at")
        if start is None or end is None:
            return data
        if not 2 <= start.year <= 9998 or not 2 <= end.year <= 9998:
            raise forms.ValidationError("Gunakan tahun antara 0002 dan 9998.")
        if end < start:
            self.add_error("ends_on", "Tanggal akhir tidak boleh sebelum tanggal mulai.")
        if begin is None and finish is not None:
            self.add_error("starts_at", "Isi jam mulai jika jam akhir diisi.")
        if begin is not None and end > start and finish is None:
            self.add_error("ends_at", "Isi jam akhir untuk kegiatan berjam lintas tanggal.")
        if begin is not None and finish is not None and end == start and finish < begin:
            self.add_error("ends_at", "Jam akhir tidak boleh sebelum jam mulai.")
        data["ends_on"] = end
        return data

    def activity_data(self):
        return {field: self.cleaned_data[field] for field in ACTIVITY_FIELDS}


class ProjectFields(forms.ModelForm):
    class Meta:
        model = Project
        fields = [
            "name", "client", "brief", "received_on", "starts_on", "deadline",
            "drive_url", "calendar_color", "internal_notes",
        ]
        widgets = {
            field: forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"})
            for field in ("received_on", "starts_on", "deadline")
        } | {
            "brief": forms.Textarea(attrs={"rows": 4}),
            "internal_notes": forms.Textarea(attrs={"rows": 3}),
        }

    def clean_drive_url(self):
        url = self.cleaned_data["drive_url"]
        if url:
            parts = urlsplit(url)
            if parts.scheme != "https" or parts.netloc.lower() != "drive.google.com":
                raise forms.ValidationError("Gunakan tautan HTTPS dari drive.google.com.")
        return url

    def clean(self):
        data = super().clean()
        for field in ("received_on", "starts_on", "deadline"):
            if data.get(field) and not 2 <= data[field].year <= 9998:
                self.add_error(field, "Gunakan tahun antara 0002 dan 9998.")
        if data.get("starts_on") and data.get("deadline") and data["starts_on"] > data["deadline"]:
            self.add_error("deadline", "Deadline tidak boleh sebelum tanggal mulai.")
        return data


class CreateProjectForm(ProjectFields, ActionForm):
    pass


class EditProjectForm(ProjectFields, VersionedActionForm):
    pass


class StatusForm(VersionedActionForm):
    status = forms.ChoiceField(label="Status project", choices=Project.Status.choices)

    def __init__(self, *args, project, **kwargs):
        super().__init__(*args, **kwargs)
        if not self.is_bound:
            choices = list(Project.Status.choices)
            if project.status == Project.Status.DONE:
                choices = [(Project.Status.RUNNING, Project.Status.RUNNING.label)]
            self.fields["status"].choices = choices


class WorkerForm(VersionedActionForm):
    worker = forms.ModelChoiceField(
        label="Pekerja", queryset=User.objects.filter(role=User.Role.WORKER).order_by("first_name", "email"),
        error_messages={"invalid_choice": "Pilih akun pekerja yang tersedia."},
    )

    def __init__(self, *args, project, **kwargs):
        super().__init__(*args, **kwargs)
        if not self.is_bound:
            self.fields["worker"].queryset = self.fields["worker"].queryset.filter(
                is_active=True,
            ).exclude(pk__in=project.assignments.values("worker_id"))
        self.fields["worker"].label_from_instance = lambda user: f"{user.first_name} ({user.email})"


class RoleForm(VersionedActionForm):
    role = forms.CharField(label="Peran", max_length=80)


class AssignForm(WorkerForm, RoleForm):
    fee = forms.IntegerField(
        label="Fee satu penugasan (rupiah)", min_value=0, max_value=2**63 - 1,
        help_text="Isi 0 untuk penugasan tanpa bayaran.",
    )


class ProjectFilterForm(forms.Form):
    q = forms.CharField(label="Cari nama project", max_length=160, required=False)
    status = forms.ChoiceField(
        label="Status", choices=[("", "Semua status"), *Project.Status.choices], required=False,
    )
    month = forms.DateField(
        label="Periode masuk", input_formats=["%Y-%m"], required=False,
        widget=forms.DateInput(format="%Y-%m", attrs={"type": "month"}),
    )


class PaymentForm(VersionedActionForm):
    paid_on = forms.DateField(
        label="Tanggal bayar", input_formats=["%Y-%m-%d"],
        widget=forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
    )
    payment_method = forms.ChoiceField(
        label="Metode pembayaran", choices=[("", "Pilih metode"), *Assignment.Method.choices],
    )
    payment_note = forms.CharField(label="Keterangan (opsional)", max_length=500, required=False)

    def clean_paid_on(self):
        paid_on = self.cleaned_data["paid_on"]
        if paid_on > timezone.localdate(timezone=timezone.get_default_timezone()):
            raise forms.ValidationError("Tanggal bayar tidak boleh setelah hari ini (WIB).", code="future_date")
        return paid_on


class CorrectionForm(VersionedActionForm):
    fee = forms.IntegerField(label="Fee yang benar (rupiah)", min_value=0, max_value=2**63 - 1)
    keep_paid = forms.TypedChoiceField(
        label="Status setelah koreksi",
        choices=[("", "Pilih status"), ("yes", "Tetap sudah dibayar"), ("no", "Hapus status bayar aktif")],
        coerce=lambda value: value == "yes",
        help_text="Untuk fee Rp0, pilih hapus status bayar aktif. Riwayat pembayaran tetap tersimpan.",
    )
    reason = forms.CharField(label="Alasan koreksi", max_length=500, widget=forms.Textarea(attrs={"rows": 3}))

    def __init__(self, *args, was_paid, **kwargs):
        super().__init__(*args, **kwargs)
        if not was_paid and not self.is_bound:
            self.fields["keep_paid"].widget = forms.HiddenInput()
            self.initial["keep_paid"] = "no"


class ArchiveForm(VersionedActionForm):
    confirm_archive = forms.BooleanField(
        label="Saya sudah memeriksa pekerjaan yang belum selesai.", required=False,
    )


class ProjectAdminFilterForm(ProjectFilterForm):
    worker = forms.ModelChoiceField(
        label="Pekerja", empty_label="Semua pekerja", required=False,
        queryset=User.objects.filter(role=User.Role.WORKER).order_by("first_name", "email"),
    )
    payment = forms.ChoiceField(label="Pembayaran", required=False, choices=[
        ("", "Semua status bayar"), ("paid", "Sudah dibayar"), ("unpaid", "Belum dibayar"),
        ("free", "Tanpa bayaran"),
    ])
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["worker"].label_from_instance = lambda user: f"{user.first_name} ({user.email})"


class ReportFilterForm(ProjectAdminFilterForm):
    archive = forms.ChoiceField(label="Arsip", required=False, choices=[
        ("", "Aktif dan arsip"), ("active", "Project aktif"), ("archived", "Project arsip"),
    ])

