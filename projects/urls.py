from django.urls import path

from .calendar_views import activity_form

from .models import ProjectAudit
from .views import project_action, project_detail, project_list, worker_history

urlpatterns = [
    path("", project_list, name="project_list"),
    path("arsip/", project_list, {"archived": True}, name="project_archive"),
    path("riwayat/", worker_history, name="worker_history"),
    path("buat/", project_action, {"operation": ProjectAudit.Action.CREATE}, name="project_create"),
    path("<int:pk>/", project_detail, name="project_detail"),
    path("<int:pk>/kegiatan/buat/", activity_form, name="activity_create"),
    path("<int:pk>/kegiatan/<int:activity_id>/ubah/", activity_form, name="activity_edit"),
    path("<int:pk>/tim/<int:assignment_id>/<str:operation>/", project_action, name="assignment_action"),
    path("<int:pk>/<str:operation>/", project_action, name="project_action"),
]

