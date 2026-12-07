from datetime import timedelta
from decimal import Decimal

from django.db.models import Count, Exists, OuterRef, Q, Sum
from django.utils import timezone

from accounts.models import User

from .models import Assignment, Project
from .schedule import schedule_entries

PROJECT_SUMMARY_FIELDS = ("id", "name", "client", "status", "received_on", "deadline", "archived_at")
PROJECT_DETAIL_FIELDS = (*PROJECT_SUMMARY_FIELDS, "brief", "starts_on", "drive_url")
PAYMENT_FILTERS = {
    "paid": {"paid_on__isnull": False},
    "unpaid": {"paid_on__isnull": True, "fee__gt": 0},
    "free": {"fee": 0},
}


def project_rows(queryset, *extra_fields):
    rows = list(queryset.values(*PROJECT_SUMMARY_FIELDS, *extra_fields))
    for row in rows:
        row["status_label"] = Project.Status(row["status"]).label
    return rows


def visible_projects(user):
    if user.role == User.Role.ADMIN:
        return Project.objects.all()
    return Project.objects.filter(Exists(Assignment.objects.filter(
        project_id=OuterRef("pk"), worker_id=user.pk,
    )))


def active_projects(user):
    return visible_projects(user).filter(archived_at__isnull=True)


def fee_totals(assignments):
    return assignments.aggregate(
        total=Sum("fee", default=0),
        paid=Sum("fee", filter=Q(paid_on__isnull=False), default=0),
        unpaid=Sum("fee", filter=Q(paid_on__isnull=True, fee__gt=0), default=0),
    )


def home_data(user):
    projects = active_projects(user)
    active = projects.exclude(status=Project.Status.DONE)
    today = timezone.localdate()
    entries = schedule_entries(active, today, today + timedelta(days=13), upcoming=True)
    upcoming = entries[:3]
    deadlines = [item for item in entries if item.get("deadline")][:3]
    overdue = project_rows(active.filter(deadline__lt=today).order_by("deadline", "pk")[:5])
    schedule = {"upcoming": upcoming, "overdue": overdue}
    rows = project_rows(active.order_by("deadline", "-received_on", "-pk")[:5])
    if user.role != User.Role.ADMIN:
        assignments = Assignment.objects.filter(worker_id=user.pk)
        own_assignments = assignments.filter(
            project_id__in=[row["id"] for row in rows],
        ).only("project_id", "fee", "paid_on")
        own_by_project = {assignment.project_id: assignment for assignment in own_assignments}
        for row in rows:
            row["own_assignment"] = own_by_project.get(row["id"])
        return {
            "active_projects": rows, "fee": fee_totals(assignments),
            "activities": [item for item in entries if not item.get("deadline")][:2],
            "deadlines": deadlines, **schedule,
        }

    if deadlines and deadlines[0] not in upcoming:
        upcoming[-1] = deadlines[0]
    counts = projects.aggregate(
        total=Count("pk"),
        **{name: Count("pk", filter=Q(status=status)) for name, status in (
            ("not_started", Project.Status.NOT_STARTED), ("running", Project.Status.RUNNING),
            ("paused", Project.Status.PAUSED), ("done", Project.Status.DONE),
        )},
        overdue=Count("pk", filter=Q(deadline__lt=today) & ~Q(status=Project.Status.DONE)),
    )
    fee = fee_totals(Assignment.objects.all())
    paid_percent = round(100 * Decimal(fee["paid"]) / fee["total"], 1) if fee["total"] else None
    outstanding = list(Assignment.objects.filter(paid_on__isnull=True, fee__gt=0).order_by(
        "project__deadline", "project_id", "pk",
    ).values("id", "project_id", "project__name", "project__archived_at", "worker__first_name", "fee")[:3])
    workload = list(Assignment.objects.filter(project__in=active).values(
        "worker_id", "worker__first_name",
    ).annotate(project_count=Count("project_id")).order_by("worker__first_name", "worker_id"))
    return {
        "active_projects": rows, "project_counts": counts, "fee": fee,
        "paid_percent": paid_percent, "outstanding": outstanding, "workload": workload, **schedule,
    }


def running_projects_for(worker):
    return list(Project.objects.filter(
        assignments__worker=worker, status=Project.Status.RUNNING, archived_at__isnull=True,
    ).order_by("name", "pk").values("id", "name"))

