from django.contrib.auth.decorators import login_not_required
from django.contrib.auth.views import LoginView, LogoutView
from django.urls import include, path
from django.views.generic import TemplateView

from accounts import views
from accounts.forms import EmailLoginForm
from projects import calendar_views
from projects.reports import report

urlpatterns = [
    path("robots.txt", login_not_required(TemplateView.as_view(
        template_name="robots.txt", content_type="text/plain",
    ))),
    path("sitemap.xml", login_not_required(TemplateView.as_view(
        template_name="sitemap.xml", content_type="application/xml",
    ))),
    path("", views.home, name="home"),
    path("project/", include("projects.urls")),
    path("kalender/", calendar_views.production_calendar, name="production_calendar"),
    path("kalender/jadwalkan/", calendar_views.choose_activity_project, name="choose_activity_project"),
    path("kalender/kegiatan/<int:activity_id>/", calendar_views.activity_detail, name="activity_detail"),
    path("kalender/kegiatan/<int:activity_id>/whatsapp/<int:assignment_id>/",
         calendar_views.activity_whatsapp, name="activity_whatsapp"),
    path("rekap/", report, name="report"),
    path("rekap/pdf/", report, {"pdf": "attachment"}, name="report_pdf"),
    path("rekap/pratinjau/", report, {"pdf": "inline"}, name="report_preview"),
    path("masuk/", LoginView.as_view(
        template_name="accounts/login.html",
        authentication_form=EmailLoginForm,
        redirect_authenticated_user=True,
    ), name="login"),
    path("keluar/", LogoutView.as_view(), name="logout"),
    path("ganti-password/", views.change_password, name="change_password"),
    path("akun/", views.account, name="account"),
    path("akun/backup/", views.backup, name="backup"),
    path("pekerja/", views.workers, name="workers"),
    path("pekerja/buat/", views.create_worker, name="create_worker"),
    path("pekerja/<int:pk>/", views.worker_profile, name="worker_profile"),
    path("pekerja/<int:pk>/<str:operation>/", views.update_worker, name="update_worker"),
]

