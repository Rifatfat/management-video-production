import re
from datetime import date, datetime, timedelta
from urllib.parse import quote
from zoneinfo import ZoneInfo

from django.db.models import Prefetch, Q
from django.urls import reverse
from django.utils.formats import date_format
from django.utils import timezone

from .models import Activity, Assignment, Project

ACTIVITY_FIELDS = ("name", "starts_on", "ends_on", "starts_at", "ends_at", "zone", "location", "notes")
SCHEDULE_PROJECT_FIELDS = ("id", "name", "status", "deadline", "calendar_color")


def crew_names(projects):
    grouped = {}
    for project_id, name in Assignment.objects.filter(
        project_id__in=projects,
    ).order_by("worker__first_name", "worker_id").values_list("project_id", "worker__first_name"):
        grouped.setdefault(project_id, []).append(name)
    return grouped


def activity_when(snapshot):
    start, end = [date.fromisoformat(snapshot[field]) for field in ("starts_on", "ends_on")]
    first = date_format(start, "j M Y")
    last = date_format(end, "j M Y")
    zone = Activity.Zone(snapshot["zone"]).label
    if not snapshot["starts_at"]:
        dates = first if start == end else f"{first} – {last}"
        return f"{dates} · Sepanjang hari · {zone}"
    start_time = snapshot["starts_at"][:5].replace(":", ".")
    end_time = (snapshot["ends_at"] or "")[:5].replace(":", ".")
    if start != end:
        return f"{first}, {start_time} – {last}, {end_time} {zone}"
    hours = f"{start_time}–{end_time}" if end_time else start_time
    return f"{first}, {hours} {zone}"


def activity_snapshot(activity):
    snapshot = {key: getattr(activity, key) for key in ACTIVITY_FIELDS}
    for field in ("starts_on", "ends_on", "starts_at", "ends_at"):
        value = snapshot[field]
        snapshot[field] = value.isoformat() if value is not None else None
    return snapshot


def schedule_entries(projects, first, last, *, upcoming=False):
    last_search = last + timedelta(days=1) if upcoming else last
    first_search = first - timedelta(days=1) if upcoming else first
    stored = list(Activity.objects.filter(
        project__in=projects, starts_on__lte=last_search, ends_on__gte=first_search,
    ).select_related("project").only(
        "project_id", *ACTIVITY_FIELDS, *[f"project__{field}" for field in SCHEDULE_PROJECT_FIELDS],
    ))
    if upcoming:
        def operational_dates(event):
            if event.starts_at is None:
                return event.starts_on, event.ends_on
            local = timezone.get_default_timezone()
            start, end = time_interval(event)
            return start.astimezone(local).date(), end.astimezone(local).date()

        dated_events = [(event, *operational_dates(event)) for event in stored]
    else:
        dated_events = [(event, event.starts_on, event.ends_on) for event in stored]
    deadlines = list(projects.filter(deadline__range=(first, last)).only(*SCHEDULE_PROJECT_FIELDS))
    names = crew_names({event.project_id for event in stored} | {project.pk for project in deadlines})
    entries = [{
        "title": event.name, "date": max(start, first), "end": min(end, last),
        "project": event.project, "event": event, "when": activity_when(activity_snapshot(event)),
        "location": event.location, "crew": names.get(event.project_id, []),
        "url": reverse("activity_detail", args=[event.pk]),
    } for event, start, end in dated_events if start <= last and end >= first]
    entries += [{
        "title": project.name, "date": project.deadline, "end": project.deadline,
        "project": project, "deadline": True, "crew": names.get(project.pk, []),
        "url": reverse("project_detail", args=[project.pk]),
        "when": f"{date_format(project.deadline, 'j M Y')} · WIB",
    } for project in deadlines]
    return sorted(entries, key=lambda row: (
        row["date"], bool(row.get("deadline")),
        time_interval(row["event"])[0].astimezone(timezone.get_default_timezone()).isoformat()
        if row.get("event") and row["event"].starts_at else "",
        row["title"].casefold(),
    ))


def time_interval(event):
    zone = ZoneInfo(event.zone)
    return (
        datetime.combine(event.starts_on, event.starts_at, zone),
        datetime.combine(event.ends_on, event.ends_at or event.starts_at, zone),
    )


def overlaps(candidate, other):
    if candidate.starts_at is None or other.starts_at is None:
        return candidate.starts_on <= other.ends_on and other.starts_on <= candidate.ends_on

    start, end = time_interval(candidate)
    other_start, other_end = time_interval(other)
    if start == end:
        return other_start <= start < other_end or start == other_start == other_end
    if other_start == other_end:
        return start <= other_start < end
    return start < other_end and other_start < end


def schedule_conflicts(candidate):
    # Neighboring local dates can overlap across WIB/WITA/WIT.
    projects = Project.objects.filter(
        assignments__worker_id__in=candidate.project.assignments.values("worker_id"),
        archived_at__isnull=True,
    )
    workers = Assignment.objects.filter(
        worker_id__in=candidate.project.assignments.values("worker_id"),
    ).select_related("worker")
    earliest = date.fromordinal(max(date.min.toordinal(), candidate.starts_on.toordinal() - 1))
    latest = date.fromordinal(min(date.max.toordinal(), candidate.ends_on.toordinal() + 1))
    events = Activity.objects.filter(
        project__in=projects, starts_on__lte=latest, ends_on__gte=earliest,
    ).exclude(pk=candidate.pk).select_related("project").prefetch_related(
        Prefetch("project__assignments", queryset=workers, to_attr="common_workers"),
    )
    return [{
        "event": event,
        "crew": [member.worker.first_name for member in event.project.common_workers],
        "timed": candidate.starts_at is not None and event.starts_at is not None,
    } for event in events if overlaps(candidate, event)]


def whatsapp_preview(request, activity, assignment, previous=None):
    current = activity_snapshot(activity)
    project_url = request.build_absolute_uri(reverse("project_detail", args=[activity.project_id]))
    message = [
        f"Halo {assignment.worker.first_name},",
        f"Project {activity.project.name}",
    ]
    if previous:
        message.extend([
            f"Jadwal lama: {previous['name']} · {activity_when(previous)}",
            f"Jadwal baru: {current['name']} · {activity_when(current)}",
        ])
        if previous["location"]:
            message.append(f"Lokasi lama: {previous['location']}")
    else:
        message.append(f"{current['name']} · {activity_when(current)}")
    if current["location"]:
        message.append(f"Lokasi: {current['location']}")
    message.append(f"Lihat jadwal terbaru di aplikasi: {project_url}")
    text = "\n".join(message)
    number = assignment.worker.whatsapp
    url = f"https://wa.me/{number[1:]}/?text={quote(text, safe='')}" if re.fullmatch(r"\+[1-9][0-9]{7,14}", number) else ""
    return {"message": text, "url": url, "number": number}

