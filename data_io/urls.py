from django.urls import path
from data_io.views import (
    ExcelImportUserView,
    ExcelExportUserView,
    ExcelImportTemplateUserView,
)

app_name = "data_io"

urlpatterns = [
    path("users/import/", ExcelImportUserView.as_view(), name="users-import"),
    path("users/import/template/", ExcelImportTemplateUserView.as_view(), name="users-import-template"),
    path("users/export/", ExcelExportUserView.as_view(), name="users-export"),
]

