from functools import wraps
from secrets import token_urlsafe
from uuid import uuid4

from django.contrib import messages
from django.contrib.auth.hashers import check_password
from django.http import HttpResponse
from django.utils import timezone
from django.contrib.auth import update_session_auth_hash
from django.core.exceptions import PermissionDenied
from django.db import DatabaseError, IntegrityError, transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters, sensitive_variables
from django.views.decorators.http import require_http_methods, require_safe

from projects.selectors import home_data, project_rows, running_projects_for, visible_projects

from .backup import BackupError, export_backup
from .forms import AdminPasswordChangeForm, BackupForm, ChangeTemporaryPasswordForm, CreateWorkerForm, UpdateWorkerForm
from .models import AccountAudit, User
from .snapshots import consistent_read

WORKER_ACCOUNTS = User.objects.filter(role=User.Role.WORKER)
STALE = "Data akun sudah berubah. Buka kembali profil pekerja untuk melanjutkan."
REUSED = "Permintaan ini sudah dipakai untuk data atau tindakan lain. Buka ulang formulir."


def business_admin(view):
    @wraps(view)
    def guarded(request, *args, **kwargs):
        if request.user.role != User.Role.ADMIN:
            raise PermissionDenied
        return view(request, *args, **kwargs)
    return guarded


@require_safe
@never_cache
@consistent_read
def home(request):
    try:
        context = home_data(request.user)
    except DatabaseError:
        return render(request, "accounts/home.html", {"load_failed": True}, status=503)
    return render(request, "accounts/home.html", context)


@require_safe
@never_cache
def account(request):
    return render(request, "accounts/account.html")


@require_safe
@never_cache
@business_admin
def workers(request):
    try:
        workers = list(WORKER_ACCOUNTS.order_by("first_name", "email").only(
            "first_name", "email", "is_active", "must_change_password",
        ))
    except DatabaseError:
        return render(request, "accounts/workers.html", {"load_failed": True}, status=503)
    return render(request, "accounts/workers.html", {"workers": workers})


@require_safe
@never_cache
@business_admin
def worker_profile(request, pk):
    try:
        worker = get_object_or_404(WORKER_ACCOUNTS.only(
            "first_name", "email", "whatsapp", "is_active", "must_change_password",
        ), pk=pk)
        projects = project_rows(visible_projects(worker).order_by("-received_on", "-pk"))
        history = list(worker.account_history.select_related("actor").defer("actor__password"))
    except DatabaseError:
        return render(request, "accounts/profile.html", {"load_failed": True}, status=503)
    return render(request, "accounts/profile.html", {"worker": worker, "history": history, "projects": projects})


def existing_action(request, request_id):
    return AccountAudit.objects.filter(actor=request.user, request_id=request_id).first()


def replay_response(request, prior, action, data, target_id=None):
    if (
        prior.action != action
        or prior.request_data != data
        or (target_id is not None and prior.target_id != target_id)
    ):
        return render(request, "accounts/conflict.html", {"error": REUSED}, status=409)
    messages.info(request, "Tindakan sudah diproses. Untuk password sementara baru, lakukan reset dari profil.")
    return redirect("worker_profile", pk=prior.target_id)


@sensitive_variables("temporary_password")
@never_cache
@business_admin
@require_http_methods(["GET", "POST"])
def create_worker(request):
    form = CreateWorkerForm(request.POST if request.method == "POST" else None,
                            initial={"request_id": uuid4()})
    if form.is_valid():
        data = form.cleaned_data.copy()
        request_id = data.pop("request_id")
        action = AccountAudit.Action.CREATE
        prior = existing_action(request, request_id)
        if prior:
            return replay_response(request, prior, action, data)

        temporary_password = token_urlsafe(18)
        try:
            with transaction.atomic():
                worker = User(**data, must_change_password=True)
                worker.set_password(temporary_password)
                worker.save()
                AccountAudit.objects.create(
                    actor=request.user, target=worker, action=action,
                    request_id=request_id, request_data=data,
                )
        except IntegrityError:
            prior = existing_action(request, request_id)
            if prior:
                return replay_response(request, prior, action, data)
            if not User.objects.filter(email__iexact=data["email"]).exists():
                raise
            form.add_error("email", "Email ini sudah digunakan.")
        else:
            return render(request, "accounts/temporary.html", {
                "worker": worker, "temporary_password": temporary_password,
            }, status=201)
    return render(request, "accounts/form.html", {
        "title": "Buat akun pekerja", "submit": "Buat akun", "form": form,
        "back_url": "workers",
    }, status=400 if form.is_bound else 200)


@sensitive_variables("temporary_password")
@never_cache
@business_admin
@require_http_methods(["GET", "POST"])
def update_worker(request, pk, operation):
    if operation not in (AccountAudit.Action.RESET, AccountAudit.Action.DISABLE):
        raise PermissionDenied

    worker = get_object_or_404(WORKER_ACCOUNTS, pk=pk)
    reset = operation == AccountAudit.Action.RESET
    title = "Reset password" if reset else "Nonaktifkan akun"
    description = (
        "Pekerja akan keluar dari sesi lama dan harus masuk dengan password sementara baru."
        if reset else
        "Pekerja akan keluar dari semua sesi dan tidak dapat menerima penugasan baru. Riwayat project dan catatan fee tetap disimpan."
    )
    running_projects = []
    form = UpdateWorkerForm(request.POST if request.method == "POST" else None,
                            initial={"request_id": uuid4(), "version": worker.account_version})

    if request.method == "GET" and not worker.is_active:
        return redirect("worker_profile", pk=pk)
    if form.is_valid():
        request_id = form.cleaned_data["request_id"]
        version = form.cleaned_data["version"]
        data = {"version": version}
        temporary_password = None
        try:
            with transaction.atomic():
                worker = get_object_or_404(WORKER_ACCOUNTS.select_for_update(), pk=pk)
                prior = existing_action(request, request_id)
                if prior:
                    return replay_response(request, prior, operation, data, pk)
                if not worker.is_active or worker.account_version != version:
                    return render(request, "accounts/conflict.html", {
                        "error": STALE, "worker": worker,
                    }, status=409)

                if not reset:
                    running_projects = running_projects_for(worker)
                    if running_projects and not form.cleaned_data["confirm_running"]:
                        form.add_error("confirm_running", "Periksa project berjalan sebelum melanjutkan.")
                        return render(request, "accounts/form.html", {
                            "title": title, "submit": title, "description": description,
                            "form": form, "worker": worker, "danger": True,
                            "running_projects": running_projects,
                        }, status=400)

                if reset:
                    temporary_password = token_urlsafe(18)
                    worker.set_password(temporary_password)
                else:
                    worker.is_active = False
                    worker.set_unusable_password()
                worker.must_change_password = reset
                worker.account_version += 1
                worker.save(update_fields=[
                    "password", "is_active", "must_change_password", "account_version",
                ])
                AccountAudit.objects.create(
                    actor=request.user, target=worker, action=operation,
                    request_id=request_id, request_data=data,
                )
        except IntegrityError:
            prior = existing_action(request, request_id)
            if prior:
                return replay_response(request, prior, operation, data, pk)
            raise

        if reset:
            return render(request, "accounts/temporary.html", {
                "worker": worker, "temporary_password": temporary_password,
            })
        messages.success(request, "Akun pekerja dinonaktifkan.")
        return redirect("worker_profile", pk=pk)

    if not reset:
        running_projects = running_projects_for(worker)
    if not running_projects:
        del form.fields["confirm_running"]
    return render(request, "accounts/form.html", {
        "title": title, "submit": title, "description": description,
        "form": form, "worker": worker, "danger": not reset,
        "running_projects": running_projects,
    }, status=400 if form.is_bound else 200)


@sensitive_post_parameters()
@never_cache
@require_http_methods(["GET", "POST"])
def change_password(request):
    temporary = request.user.must_change_password
    if not temporary and request.user.role != User.Role.ADMIN:
        return redirect("home")
    form_class = ChangeTemporaryPasswordForm if temporary else AdminPasswordChangeForm

    if request.method == "POST":
        with transaction.atomic():
            user = User.objects.select_for_update().get(pk=request.user.pk)
            if not user.is_active or user.password != request.user.password:
                messages.error(request, "Sesi sudah berubah. Silakan masuk kembali.")
                return redirect("login")
            form = form_class(user, request.POST)
            if form.is_valid():
                user = form.save(commit=False)
                user.must_change_password = False
                user.account_version += 1
                user.save(update_fields=["password", "must_change_password", "account_version"])
                AccountAudit.objects.create(
                    actor=user, target=user, action=AccountAudit.Action.CHANGE_PASSWORD,
                )
                transaction.on_commit(lambda: update_session_auth_hash(request, user))
                if not temporary:
                    messages.success(request, "Password berhasil diganti.")
                return redirect("home" if temporary else "account")
    else:
        form = form_class(request.user)
    return render(request, "accounts/change_password.html", {
        "form": form, "temporary": temporary,
    }, status=400 if form.is_bound else 200)



@sensitive_post_parameters()
@never_cache
@require_http_methods(["GET", "POST"])
@business_admin
@sensitive_variables()
def backup(request):
    form = BackupForm(request.POST if request.method == "POST" else None)
    if form.is_valid():
        if not check_password(form.cleaned_data["password"], request.user.password):
            form.add_error("password", "Password akun tidak sesuai.")
        else:
            try:
                payload = export_backup(request.user, form.cleaned_data["secret"])
            except BackupError as exc:
                form.add_error(None, str(exc))
            except DatabaseError:
                form.add_error(None, "Data gagal dibaca. Coba lagi nanti.")
            else:
                response = HttpResponse(payload, content_type="application/octet-stream")
                stamp = timezone.localtime().strftime("%Y%m%d-%H%M%S")
                response["Content-Disposition"] = f'attachment; filename="produksi-{stamp}.mvpbak"'
                return response
    return render(request, "accounts/backup.html", {"form": form})
