import logging

from django.conf import settings

from django.db import DatabaseError, connection, transaction
from django.db.models import Exists, OuterRef, Prefetch
from django.http import HttpResponse
from django.shortcuts import render
from django.template.loader import render_to_string
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe

from accounts.views import business_admin

from .forms import ReportFilterForm
from .models import Assignment, Project
from .selectors import PAYMENT_FILTERS

logger = logging.getLogger(__name__)


def report_data(filters):
    projects = Project.objects.filter(name__icontains=filters["q"])
    if filters["status"]:
        projects = projects.filter(status=filters["status"])
    if filters["month"]:
        projects = projects.filter(
            received_on__year=filters["month"].year, received_on__month=filters["month"].month,
        )
    if filters["archive"]:
        projects = projects.filter(archived_at__isnull=filters["archive"] == "active")

    assignments = Assignment.objects.select_related("worker").prefetch_related("roles").order_by("pk")
    if filters["worker"]:
        assignments = assignments.filter(worker=filters["worker"])
    if filters["payment"]:
        assignments = assignments.filter(**PAYMENT_FILTERS[filters["payment"]])
    if filters["worker"] or filters["payment"]:
        projects = projects.filter(Exists(assignments.filter(project_id=OuterRef("pk"))))

    projects = list(projects.order_by("-received_on", "-pk").prefetch_related(
        Prefetch("assignments", queryset=assignments, to_attr="report_assignments"),
    ))
    rows = []
    total = paid = 0
    for project in projects:
        members = project.report_assignments
        if not members and (filters["worker"] or filters["payment"]):
            continue
        if not members:
            rows.append((project, None))
        for assignment in members:
            rows.append((project, assignment))
            total += assignment.fee
            if assignment.paid_on:
                paid += assignment.fee

    return {
        "rows": rows,
        "project_count": len({project.pk for project, _ in rows}),
        "fee": {"total": total, "paid": paid, "unpaid": total - paid},
    }


def pdf_bytes(context):
    if settings.ON_VERCEL:
        from .portable_pdf import render_pdf
        return render_pdf(context)

    from weasyprint import HTML

    def deny_external(_url, **_kwargs):
        raise ValueError("Aset eksternal tidak digunakan pada rekap.")

    return HTML(
        string=render_to_string("projects/report_pdf.html", context),
        url_fetcher=deny_external,
    ).write_pdf()


@require_safe
@never_cache
@business_admin
def report(request, pdf=None):
    form = ReportFilterForm(request.GET)
    context = {"form": form, "query": request.GET.urlencode()}
    try:
        # Keep worker selection, projects, assignments and roles on one PostgreSQL snapshot.
        with transaction.atomic():
            with connection.cursor() as cursor:
                cursor.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
            if not form.is_valid():
                return render(request, "projects/report.html", context, status=400)
            filters = form.cleaned_data
            context.update(report_data(filters), filters=filters, generated_at=timezone.localtime())
        context["scope"] = {
            "archive": dict(form.fields["archive"].choices)[filters["archive"]],
            "payment": dict(form.fields["payment"].choices)[filters["payment"]],
            "status": Project.Status(filters["status"]).label if filters["status"] else "Semua status project",
        }
    except DatabaseError:
        return render(request, "projects/report.html", {
            "error": "Data rekap belum bisa dimuat. Coba lagi.",
        }, status=503)

    if pdf:
        try:
            content = pdf_bytes(context)
        except (ImportError, OSError):
            logger.exception("Pustaka PDF gagal dimuat.")
            return render(request, "projects/report.html", {
                **context, "error": "PDF belum bisa dibuat. Coba lagi atau hubungi pengelola aplikasi.",
            }, status=503)
        response = HttpResponse(content, content_type="application/pdf")
        response["Content-Disposition"] = f'{pdf}; filename="rekap-project.pdf"'
        return response

    from .pagination import paginate
    context["page"], context["page_query"] = paginate(request, context["rows"])
    context["rows"] = context["page"].object_list
    return render(request, "projects/report.html", context)

