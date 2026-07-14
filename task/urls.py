from django.urls import path
from task.views import ImportJobStatusView, ExportJobStatusView

app_name = "task"

urlpatterns = [
    path("import/<uuid:pk>/", ImportJobStatusView.as_view(), name="import-status"),
    path("export/<uuid:pk>/", ExportJobStatusView.as_view(), name="export-status"),
]
