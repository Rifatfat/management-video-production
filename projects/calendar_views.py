from calendar import Calendar, monthrange
from collections import defaultdict
from datetime import date, timedelta
from uuid import uuid4

from django import forms
from django.core import signing
from django.db import DatabaseError
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_safe

from accounts.models import User
from accounts.views import business_admin
from accounts.snapshots import consistent_read

from .forms import ActivityForm
from .models import Activity, Project, ProjectAudit
from .schedule import (
    ACTIVITY_FIELDS, activity_snapshot, activity_when, schedule_conflicts, schedule_entries, whatsapp_preview,
)
from .selectors import active_projects, visible_projects
from .views import ProjectConflict, save_change

Action = ProjectAudit.Action


@require_safe
@never_cache
def production_calendar(request):
    today = timezone.localdate()
    month_arg = request.GET.get("month")
    mode = request.GET.get("mode", "")
    try:
        first = date.fromisoformat(f"{month_arg}-01") if month_arg else today.replace(day=1)
        if not 2 <= first.year <= 9998 or mode not in {"", "agenda", "bulan"}:
            raise ValueError
        day_arg = request.GET.get("hari")
        selected = date.fromisoformat(day_arg) if day_arg else today
        if selected.replace(day=1) != first:
            if day_arg:
                raise ValueError
            selected = first
    except ValueError:
        return render(request, "projects/calendar.html", {"invalid": True}, status=400)

    weeks = Calendar().monthdatescalendar(first.year, first.month)
    last = first.replace(day=monthrange(first.year, first.month)[1])
    previous_date = first - timedelta(days=1)
    next_date = last + timedelta(days=1)
    previous = previous_date.isoformat()[:7] if previous_date.year >= 2 else ""
    following = next_date.isoformat()[:7] if next_date.year <= 9998 else ""
    context = {
        "first": first, "month": first.isoformat()[:7], "previous": previous,
        "following": following, "today": today, "mode": mode,
    }
    try:
        entries = schedule_entries(active_projects(request.user), weeks[0][0], weeks[-1][-1])
    except DatabaseError:
        return render(request, "projects/calendar.html", {**context, "load_failed": True}, status=503)

    entries_by_day = defaultdict(list)
    agenda = []
    for entry in entries:
        if entry["date"] <= last and entry["end"] >= first:
            agenda.append({**entry, "date": max(entry["date"], first)})
        day = entry["date"]
        while day <= entry["end"]:
            entries_by_day[day].append(entry)
            day += timedelta(days=1)
    days = [(day, entries_by_day[day]) for week in weeks for day in week]
    return render(request, "projects/calendar.html", {
        **context, "days": days, "agenda": agenda, "selected": selected,
        "agenda_render_cache": {},
        "selected_agenda": [{**entry, "date": selected} for entry in entries_by_day[selected]],
    })


class ChooseProjectForm(forms.Form):
    project = forms.ModelChoiceField(label="Project", queryset=Project.objects.none())

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["project"].queryset = active_projects(user).order_by("name", "pk").only("name")
        self.fields["project"].label_from_instance = lambda project: f"{project.name} (#{project.pk})"


@require_safe
@never_cache
@business_admin
def choose_activity_project(request):
    form = ChooseProjectForm(request.GET or None, user=request.user)
    if form.is_valid():
        return redirect("activity_create", pk=form.cleaned_data["project"].pk)
    return render(request, "projects/choose_activity_project.html", {"form": form})


@never_cache
@business_admin
@require_http_methods(["GET", "POST"])
def activity_form(request, pk, activity_id=None):
    project = get_object_or_404(Project, pk=pk)
    existing = get_object_or_404(project.activities, pk=activity_id) if activity_id is not None else None
    operation = Action.SCHEDULE if existing is None else Action.RESCHEDULE
    back = reverse("activity_detail", args=[activity_id]) if existing else reverse("project_detail", args=[pk])
    initial = {"request_id": uuid4(), "version": project.version}
    if existing:
        initial.update({field: getattr(existing, field) for field in ACTIVITY_FIELDS})
    else:
        initial.update(starts_on=timezone.localdate(), zone=Activity.Zone.WIB)
    form = ActivityForm(request.POST if request.method == "POST" else None, initial=initial)
    context = {"form": form, "project": project, "title": operation.label, "back": back}
    if request.method == "GET" and project.archived_at:
        return render(request, "projects/conflict.html", {
            "error": "Pulihkan project sebelum mengubah jadwal.", "back": back,
        }, status=409)

    if form.is_valid():
        step = request.POST.get("step")
        if step == "edit":
            return render(request, "projects/activity_form.html", context)
        if step == "review":
            if project.version != form.cleaned_data["version"] or project.archived_at:
                return render(request, "projects/conflict.html", {
                    "error": "Data project sudah berubah. Muat ulang detail.", "back": back,
                }, status=409)
            candidate = Activity(pk=activity_id, project=project, **form.activity_data())
            for field in form.fields.values():
                field.widget = forms.HiddenInput()
            conflicts = schedule_conflicts(candidate)
            token = signing.dumps({
                "data": activity_snapshot(candidate),
                "conflicts": [activity_snapshot(item["event"]) | {"id": item["event"].pk} for item in conflicts],
            }, salt="schedule-review")
            return render(request, "projects/activity_review.html", {
                **context, "candidate": candidate, "when": activity_when(activity_snapshot(candidate)),
                "previous": activity_when(activity_snapshot(existing)) if existing else "",
                "conflicts": conflicts, "review_token": token,
            })
        if step == "save":
            data = {"request_id": form.cleaned_data["request_id"], "version": form.cleaned_data["version"],
                    **form.activity_data()}
            try:
                result = save_change(
                    request.user, operation, pk, None, data, activity_id=activity_id,
                    review_token=request.POST.get("review_token", ""),
                )
            except ProjectConflict as error:
                return render(request, "projects/conflict.html", {
                    "error": str(error), "back": back,
                }, status=409)
            return redirect("activity_detail", activity_id=result)
        form.add_error(None, "Tinjau jadwal sebelum menyimpan.")
    return render(request, "projects/activity_form.html", context, status=400 if form.is_bound else 200)


def visible_activity(user, activity_id):
    return get_object_or_404(Activity.objects.filter(
        project__in=visible_projects(user),
    ).select_related("project").only(
        "project_id", "name", "starts_on", "ends_on", "starts_at", "ends_at", "zone", "location", "notes",
        "project__name", "project__status", "project__archived_at",
    ), pk=activity_id)


@require_safe
@never_cache
def activity_detail(request, activity_id):
    activity = visible_activity(request.user, activity_id)
    fields = ("worker__first_name",)
    if request.user.role == User.Role.ADMIN:
        fields += ("id", "worker__is_active")
    team = activity.project.assignments.order_by("worker__first_name", "pk").values(*fields)
    return render(request, "projects/activity_detail.html", {
        "activity": activity, "when": activity_when(activity_snapshot(activity)),
        "team": team,
    })


@require_safe
@never_cache
@business_admin
@consistent_read
def activity_whatsapp(request, activity_id, assignment_id):
    activity = visible_activity(request.user, activity_id)
    member = get_object_or_404(activity.project.assignments.select_related(
        "worker",
    ).only("worker_id", "worker__first_name", "worker__whatsapp", "worker__is_active"),
        pk=assignment_id, worker__is_active=True,
    )
    latest = activity.history.filter(action=Action.RESCHEDULE).first()
    previous = latest.changes["before"] if latest else None
    return render(request, "projects/whatsapp.html", {
        "activity": activity, "worker": member.worker.first_name,
        **whatsapp_preview(request, activity, member, previous),
    })

