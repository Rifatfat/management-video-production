"""PDF staging tanpa dependensi sistem Pango."""
from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape

import reportlab
from django.contrib.humanize.templatetags.humanize import intcomma
from django.template.defaultfilters import date
from django.template.loader import render_to_string
from django.utils.timezone import localtime
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import LongTable, Paragraph, SimpleDocTemplate, Spacer

fonts = Path(reportlab.__file__).parent / "fonts"
pdfmetrics.registerFont(TTFont("Vera", str(fonts / "Vera.ttf")))
pdfmetrics.registerFont(TTFont("VeraBold", str(fonts / "VeraBd.ttf")))


def render_pdf(context):
    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=landscape(A4), title="Rekap Project",
                            leftMargin=36, rightMargin=36, topMargin=32, bottomMargin=40)
    regular = ParagraphStyle("body", fontName="Vera", fontSize=9, leading=13, textColor="#172319")
    header = ParagraphStyle("header", parent=regular, fontName="VeraBold", textColor="#ffffff")
    title = ParagraphStyle("title", parent=regular, fontName="VeraBold", fontSize=21, leading=28)
    fee = context["fee"]
    label = "Project yang melibatkan pekerja terpilih" if context["filters"]["worker"] else "Project dalam cakupan"
    totals = (f"{label} {context['project_count']}  ·  Total fee Rp{intcomma(fee['total'])}  ·  "
              f"Sudah dibayar Rp{intcomma(fee['paid'])}  ·  Belum dibayar Rp{intcomma(fee['unpaid'])}")
    story = [
        Paragraph("Rekap Project", title),
        Paragraph("Dicetak " + date(localtime(context["generated_at"]), "j F Y, H.i") + " WIB", regular),
        Paragraph(render_to_string("projects/report_scope.html", context), regular),
        Spacer(1, 10), Paragraph(totals, regular), Spacer(1, 10),
    ]
    columns = ["Project dan klien", "Tanggal masuk", "Status project", "Pekerja dan peran", "Fee", "Pembayaran"]
    rows = [[Paragraph(name, header) for name in columns]]
    for project, job in context["rows"]:
        cells = [project.name + "\n" + (project.client or "Klien belum diisi"),
                 date(project.received_on, "j M Y"),
                 project.get_status_display() + ("\nArsip" if project.archived_at else "")]
        if job:
            worker = job.worker.first_name + ("" if job.worker.is_active else " · Akun nonaktif")
            roles = ", ".join(role.name for role in job.roles.all())
            payment = job.payment_status + ("\n" + date(job.paid_on, "j M Y") if job.paid_on else "")
            cells.extend([worker + "\n" + roles, "Rp" + intcomma(job.fee), payment])
        else:
            cells.extend(["Belum ditugaskan", "", ""])
        rows.append([Paragraph(escape(cell).replace("\n", "<br/>"), regular) for cell in cells])
    if len(rows) == 1:
        story.append(Paragraph("Belum ada data dalam cakupan ini.", regular))
    else:
        story.append(LongTable(rows, colWidths=["21%", "13%", "12%", "22%", "16%", "16%"],
                               repeatRows=1, splitInRow=1, style=[
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#213e30")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#eef4e6")]),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ]))

    def footer(canvas, document):
        canvas.setFont("Vera", 9)
        canvas.drawRightString(document.pagesize[0] - 42, 20, f"Halaman {document.page}")

    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return buf.getvalue()
