import hashlib
import json
from uuid import uuid4

from django.contrib import messages
from django.core import signing
from django.core.serializers.json import DjangoJSONEncoder
from django.db import DatabaseError, IntegrityError, transaction
from django.db.models import Count, Q, Sum
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_safe

from accounts.forms import VersionedActionForm
from accounts.models import User
from accounts.views import business_admin
from accounts.snapshots import consistent_read

from .forms import (
    ArchiveForm, AssignForm, CorrectionForm, CreateProjectForm, EditProjectForm,
    PaymentForm, ProjectAdminFilterForm, ProjectFilterForm, RoleForm, StatusForm, WorkerForm,
)
from .models import Activity, Assignment, AssignmentRole, Project, ProjectAudit
from .schedule import activity_snapshot, activity_when, schedule_conflicts
from .selectors import PAYMENT_FILTERS, PROJECT_DETAIL_FIELDS, project_rows, visible_projects

Action = ProjectAudit.Action


class ProjectConflict(Exception):
    pass


@require_safe
@never_cache
def project_list(request, archived=False):
    try:
        return render_project_list(request, archived)
    except DatabaseError:
        return render(request, "projects/list.html", {
            "form": ProjectFilterForm(request.GET or None), "archived": archived, "load_failed": True,
        }, status=503)


def render_project_list(request, archived):
    admin = request.user.role == User.Role.ADMIN
    form_class = ProjectAdminFilterForm if admin else ProjectFilterForm
    form = form_class(request.GET or None)
    projects = visible_projects(request.user).filter(archived_at__isnull=not archived)
    assignment_filters = Q()
    if form.is_valid():
        filters = form.cleaned_data
        if filters["q"]:
            projects = projects.filter(name__icontains=filters["q"])
        if filters["status"]:
            projects = projects.filter(status=filters["status"])
        if filters["month"]:
            projects = projects.filter(
                received_on__year=filters["month"].year, received_on__month=filters["month"].month,
            )
        if admin:
            if filters["worker"]:
                assignment_filters &= Q(assignments__worker=filters["worker"])
            if filters["payment"]:
                assignment_filters &= Q(**{
                    f"assignments__{field}": value
                    for field, value in PAYMENT_FILTERS[filters["payment"]].items()
                })
    elif form.is_bound:
        return render(request, "projects/list.html", {
            "form": form, "archived": archived, "invalid_filter": True,
        }, status=400)
    projects = projects.order_by("-received_on", "-pk")
    filtered_assignments = bool(assignment_filters)
    fee = None
    if admin:
        if filtered_assignments:
            projects = projects.alias(
                matching_assignments=Count("assignments", filter=assignment_filters),
            ).filter(matching_assignments__gt=0)
        # The rows and their fee subtotals must use the same database snapshot.
        projects = projects.annotate(
            total_fee=Sum("assignments__fee", filter=assignment_filters, default=0),
            paid_fee=Sum(
                "assignments__fee", filter=assignment_filters & Q(assignments__paid_on__isnull=False), default=0,
            ),
        )
        totals = projects.aggregate(total=Sum("total_fee"), paid=Sum("paid_fee"))
        total = totals["total"] or 0
        paid = totals["paid"] or 0
        fee = {"total": total, "paid": paid, "unpaid": total - paid}
        from .pagination import paginate
        page, page_query = paginate(request, projects)
        rows = project_rows(page.object_list, "total_fee", "paid_fee")
    else:
        from .pagination import paginate
        page, page_query = paginate(request, projects)
        rows = project_rows(page.object_list)
    return render(request, "projects/list.html", {
        "projects": rows, "form": form, "archived": archived, "fee": fee,
        "filtered_assignments": filtered_assignments,
        "page": page, "page_query": page_query, "project_count": page.paginator.count,
    })


@require_safe
@never_cache
def worker_history(request):
    form = ProjectFilterForm(request.GET or None)
    queryset = Assignment.objects.filter(worker=request.user).select_related("project")
    if form.is_valid():
        filters = form.cleaned_data
        queryset = queryset.filter(project__name__icontains=filters["q"])
        if filters["status"]:
            queryset = queryset.filter(project__status=filters["status"])
        if filters["month"]:
            queryset = queryset.filter(
                project__received_on__year=filters["month"].year,
                project__received_on__month=filters["month"].month,
            )
    elif form.is_bound:
        return render(request, "projects/history.html", {"form": form}, status=400)
    try:
        rows = list(queryset.order_by("-project__received_on", "-project_id"))
    except DatabaseError:
        return render(request, "projects/history.html", {"form": form, "load_failed": True}, status=503)
    return render(request, "projects/history.html", {"form": form, "assignments": rows})


@require_safe
@never_cache
@consistent_read
def project_detail(request, pk):
    try:
        return render_project_detail(request, pk)
    except DatabaseError:
        return render(request, "projects/detail_unavailable.html", status=503)


def project_activities(activities):
    return [{
        "id": activity.pk, "name": activity.name, "location": activity.location,
        "when": activity_when(activity_snapshot(activity)),
    } for activity in activities]


def render_project_detail(request, pk):
    if request.user.role == User.Role.ADMIN:
        project = get_object_or_404(Project, pk=pk)
        team = list(project.assignments.select_related(
            "worker", "payment_recorded_by",
        ).prefetch_related("roles").order_by("pk"))
        return render(request, "projects/admin_detail.html", {
            "project": project, "team": team, "history": project.history.select_related("actor"),
            "activities": project_activities(project.activities.all()),
        })

    own = get_object_or_404(
        Assignment.objects.filter(worker_id=request.user.pk, project_id=pk).values(
            "fee", "paid_on", *[f"project__{field}" for field in PROJECT_DETAIL_FIELDS],
        )
    )
    project = {field: own[f"project__{field}"] for field in PROJECT_DETAIL_FIELDS}
    project["status_label"] = Project.Status(project["status"]).label
    crew = AssignmentRole.objects.filter(
        assignment__project__in=visible_projects(request.user).filter(pk=pk),
    ).order_by("assignment_id", "pk").values_list(
        "assignment_id", "assignment__worker__first_name", "name",
    )
    team = {}
    for assignment_id, name, role in crew:
        team.setdefault(assignment_id, {"name": name, "roles": []})["roles"].append(role)
    activities = Activity.objects.filter(project__in=visible_projects(request.user).filter(pk=pk))
    return render(request, "projects/worker_detail.html", {
        "project": project,
        "team": list(team.values()),
        "own_fee": own["fee"],
        "payment_status": Assignment(fee=own["fee"], paid_on=own["paid_on"]).payment_status,
        "paid_on": own["paid_on"],
        "activities": project_activities(activities),
    })


def request_identity(operation, project_id, assignment_id, data):
    values = {key: value.pk if isinstance(value, User) else value for key, value in data.items()}
    payload = json.dumps([operation, project_id, assignment_id, values], cls=DjangoJSONEncoder, sort_keys=True)
    return hashlib.sha256(payload.encode()).hexdigest()


def project_snapshot(project):
    return {
        field: project.serializable_value(field)
        for field in EditProjectForm.Meta.fields
    }


def assignment_snapshot(assignment):
    return {
        "assignment_id": assignment.pk,
        "worker_id": assignment.worker_id,
        "fee": assignment.fee,
        "roles": list(assignment.roles.values_list("name", flat=True)),
    }


def change_status(project, status):
    previous = project.status
    if previous == Project.Status.DONE and status != Project.Status.RUNNING:
        raise ProjectConflict("Buka kembali project selesai ke status Berjalan.")
    if status == Project.Status.RUNNING:
        lock_project_workers(project)
    project.status = status
    project.has_started = project.has_started or status in (Project.Status.RUNNING, Project.Status.DONE)
    return {"before": previous, "after": status}


def lock_project_workers(project):
    # Serialize with account deactivation so its warning sees newly running work.
    list(User.objects.select_for_update(of=("self",)).filter(
        project_assignments__project=project,
    ).order_by("pk").values_list("pk", flat=True))


def change_archive(project, operation, data):
    if operation == Action.ARCHIVE:
        if project.archived_at:
            raise ProjectConflict("Project sudah diarsipkan.")
        if project.status != Project.Status.DONE and not data["confirm_archive"]:
            raise ProjectConflict("Periksa pekerjaan yang belum selesai sebelum mengarsipkan.")
        project.archived_at = timezone.now()
        return {"before": None, "after": project.archived_at}

    if not project.archived_at:
        raise ProjectConflict("Project sudah aktif.")
    if project.status == Project.Status.RUNNING:
        lock_project_workers(project)
    previous = project.archived_at
    project.archived_at = None
    return {"before": previous, "after": None}


def payment_snapshot(assignment):
    return {
        "assignment_id": assignment.pk,
        "worker_id": assignment.worker_id,
        "worker_name": assignment.worker.first_name,
        "fee": assignment.fee,
        "status": assignment.payment_status,
        "paid_on": assignment.paid_on,
        "method": assignment.payment_method,
        "method_label": assignment.get_payment_method_display(),
        "note": assignment.payment_note,
        "recorded_at": assignment.payment_recorded_at,
        "recorded_by_id": assignment.payment_recorded_by_id,
    }


def change_payment(assignment, actor, operation, data):
    before = payment_snapshot(assignment)
    if operation == Action.PAY:
        if assignment.fee == 0 or assignment.paid_on:
            raise ProjectConflict("Pencatatan bayar tersedia untuk fee positif yang belum dibayar.")
        for field, value in data.items():
            setattr(assignment, field, value)
        assignment.payment_recorded_at = timezone.now()
        assignment.payment_recorded_by = actor
    else:
        if data["keep_paid"] and (not assignment.paid_on or not data["fee"]):
            raise ProjectConflict("Status sudah dibayar hanya bisa dipertahankan untuk fee positif yang sudah dibayar.")
        assignment.fee = data["fee"]
        if not data["keep_paid"]:
            assignment.paid_on = None
            assignment.payment_method = ""
            assignment.payment_note = ""
            assignment.payment_recorded_at = None
            assignment.payment_recorded_by = None

    after = payment_snapshot(assignment)
    if before == after:
        raise ProjectConflict("Fee dan status pembayaran masih sama.")
    assignment.save(update_fields=[
        "fee", "paid_on", "payment_method", "payment_note", "payment_recorded_at", "payment_recorded_by",
    ])
    changes = {"before": before, "after": after}
    if operation == Action.CORRECT:
        changes["reason"] = data["reason"]
    return changes


def available_worker(project, worker_id):
    worker = User.objects.select_for_update().filter(
        pk=worker_id, is_active=True, role=User.Role.WORKER,
    ).first()
    if worker is None:
        raise ProjectConflict("Akun pekerja sudah nonaktif atau tidak tersedia.")
    if project.assignments.filter(worker=worker).exists():
        raise ProjectConflict("Pekerja ini sudah ditugaskan ke project.")
    return worker


def change_assignment(project, assignment, operation, data):
    if operation == Action.ASSIGN:
        if project.status == Project.Status.DONE:
            raise ProjectConflict("Buka kembali project sebelum menambah pekerja.")
        worker = available_worker(project, data["worker"].pk)
        assignment = project.assignments.create(worker=worker, fee=data["fee"])
        AssignmentRole.objects.create(assignment=assignment, name=data["role"])
        return {"after": assignment_snapshot(assignment)}

    if operation == Action.ROLE:
        if assignment.roles.filter(name__iexact=data["role"]).exists():
            raise ProjectConflict("Peran ini sudah ada pada penugasan.")
        AssignmentRole.objects.create(assignment=assignment, name=data["role"])
        return {"assignment_id": assignment.pk, "role_added": data["role"]}

    if not project.can_correct_worker:
        raise ProjectConflict("Penugasan lama hanya dapat dikoreksi sebelum project pernah berjalan.")
    if assignment.paid_on:
        raise ProjectConflict("Selesaikan koreksi pembayaran sebelum mengubah penugasan ini.")

    before = assignment_snapshot(assignment)
    if operation == Action.REASSIGN:
        assignment.worker = available_worker(project, data["worker"].pk)
        assignment.save(update_fields=["worker"])
        return {"before": before, "after": assignment_snapshot(assignment)}

    assignment.delete()
    return {"before": before}


FORMS = {
    Action.CREATE: CreateProjectForm,
    Action.EDIT: EditProjectForm,
    Action.STATUS: StatusForm,
    Action.ASSIGN: AssignForm,
    Action.ROLE: RoleForm,
    Action.REASSIGN: WorkerForm,
    Action.REMOVE: VersionedActionForm,
    Action.PAY: PaymentForm,
    Action.CORRECT: CorrectionForm,
    Action.ARCHIVE: ArchiveForm,
    Action.RESTORE: VersionedActionForm,
}
PAYMENT_ACTIONS = {Action.PAY, Action.CORRECT}
ARCHIVE_ACTIONS = {Action.ARCHIVE, Action.RESTORE}
SCHEDULE_ACTIONS = {Action.SCHEDULE, Action.RESCHEDULE}
ASSIGNMENT_ACTIONS = {Action.ROLE, Action.REASSIGN, Action.REMOVE, *PAYMENT_ACTIONS}


def save_change(actor, operation, pk, assignment_id, data, *, activity_id=None, review_token=""):
    request_id = data.pop("request_id")
    digest = request_identity(operation, pk, activity_id if activity_id is not None else assignment_id, data)
    scheduling = operation in SCHEDULE_ACTIONS

    def replay():
        entry = ProjectAudit.objects.filter(actor=actor, request_id=request_id).first()
        if entry and entry.request_digest != digest:
            raise ProjectConflict("Permintaan ini sudah dipakai. Buka ulang formulir.")
        return entry

    try:
        with transaction.atomic():
            project = None if pk is None else get_object_or_404(Project.objects.select_for_update(), pk=pk)
            prior = replay()
            if prior:
                return prior.activity_id if scheduling else prior.project_id

            activity = None
            if project is None:
                project = Project.objects.create(**data)
                changes = {"after": project_snapshot(project)}
            else:
                if project.version != data.pop("version"):
                    raise ProjectConflict("Data sudah diubah admin lain. Muat ulang detail sebelum menyimpan.")
                if project.archived_at and operation not in PAYMENT_ACTIONS | ARCHIVE_ACTIONS:
                    raise ProjectConflict("Pulihkan project sebelum mengubah data atau tim.")
                if operation == Action.EDIT:
                    before = project_snapshot(project)
                    for field, value in data.items():
                        setattr(project, field, value)
                    changes = {"before": before, "after": project_snapshot(project)}
                elif operation == Action.STATUS:
                    changes = change_status(project, data["status"])
                elif operation in ARCHIVE_ACTIONS:
                    changes = change_archive(project, operation, data)
                elif scheduling:
                    lock_project_workers(project)
                    activity = (
                        Activity(project=project) if operation == Action.SCHEDULE else
                        get_object_or_404(project.activities.select_for_update(), pk=activity_id)
                    )
                    before = activity_snapshot(activity) if activity.pk else None
                    for field, value in data.items():
                        setattr(activity, field, value)
                    conflicts = schedule_conflicts(activity)
                    if conflicts:
                        expected = {
                            "data": activity_snapshot(activity),
                            "conflicts": [
                                activity_snapshot(item["event"]) | {"id": item["event"].pk}
                                for item in conflicts
                            ],
                        }
                        try:
                            reviewed = signing.loads(review_token, salt="schedule-review", max_age=3600)
                        except signing.BadSignature:
                            reviewed = None
                        if reviewed != expected:
                            raise ProjectConflict(
                                "Ada bentrok jadwal yang perlu diperiksa. Buka ulang formulir dan tinjau jadwal."
                            )
                    activity.save()
                    changes = {"before": before, "after": activity_snapshot(activity)}
                else:
                    assignment = None
                    if operation in ASSIGNMENT_ACTIONS:
                        assignment = get_object_or_404(project.assignments.select_for_update(), pk=assignment_id)
                    if operation in PAYMENT_ACTIONS:
                        changes = change_payment(assignment, actor, operation, data)
                    else:
                        changes = change_assignment(project, assignment, operation, data)
                project.version += 1
                project.save()

            ProjectAudit.objects.create(
                actor=actor, project=project, activity=activity, action=operation, request_id=request_id,
                request_digest=digest,
                changes=json.loads(json.dumps(changes, cls=DjangoJSONEncoder)),
            )
            return activity.pk if scheduling else project.pk
    except IntegrityError:
        prior = replay()
        if prior:
            return prior.activity_id if scheduling else prior.project_id
        raise


@never_cache
@business_admin
@require_http_methods(["GET", "POST"])
def project_action(request, operation, pk=None, assignment_id=None):
    if operation not in FORMS or (pk is None) != (operation == Action.CREATE):
        raise Http404
    if (assignment_id is not None) != (operation in ASSIGNMENT_ACTIONS):
        raise Http404
    project = get_object_or_404(Project, pk=pk) if pk is not None else None
    assignment = None
    kwargs = {}
    initial = {"request_id": uuid4()}
    if project:
        initial.update(version=project.version, status=project.status)
    if operation in (Action.EDIT, Action.CREATE):
        # ModelForm validation mutates its instance; keep the display object intact.
        kwargs["instance"] = Project() if project is None else Project.objects.get(pk=pk)
    if operation in (Action.STATUS, Action.ASSIGN, Action.REASSIGN):
        kwargs["project"] = project
    if operation == Action.CORRECT:
        kwargs["was_paid"] = False
        if request.method == "GET":
            assignment = get_object_or_404(
                project.assignments.select_related("worker"), pk=assignment_id,
            )
            kwargs["was_paid"] = assignment.paid_on is not None
            initial["fee"] = assignment.fee

    form = FORMS[operation](
        request.POST if request.method == "POST" else None, initial=initial, **kwargs,
    )
    if operation == Action.ARCHIVE and project.status == Project.Status.DONE:
        form.fields["confirm_archive"].widget = form.fields["confirm_archive"].hidden_widget()
    back = reverse("project_detail", args=[pk]) if pk is not None else reverse("project_list")
    if form.is_valid():
        try:
            result = save_change(request.user, operation, pk, assignment_id, form.cleaned_data.copy())
        except ProjectConflict as error:
            return render(request, "projects/conflict.html", {"error": str(error), "back": back}, status=409)
        messages.success(request, "Perubahan project tersimpan.")
        return redirect("project_detail", pk=result)

    if assignment_id is not None and assignment is None:
        assignment = get_object_or_404(project.assignments.select_related("worker"), pk=assignment_id)
    return render(request, "projects/form.html", {
        "project": project, "assignment": assignment, "form": form, "back": back,
        "title": Action(operation).label, "removing": operation == Action.REMOVE,
        "role_action": operation == Action.ROLE,
        "payment_action": operation in PAYMENT_ACTIONS,
        "archiving": operation == Action.ARCHIVE,
        "restoring": operation == Action.RESTORE,
    }, status=400 if form.is_bound else 200)

