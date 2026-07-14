from django.contrib import admin
from task.models import ImportJob, ExportJob

# Register your models here.
admin.site.register(ImportJob)
admin.site.register(ExportJob)