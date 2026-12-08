"""Register the models in Django's built-in admin site (/admin/)."""
from django.contrib import admin

from .models import Task, TaskRun


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    """How tasks are listed in the admin site."""

    list_display = ("name", "task_type", "schedule_type", "is_active", "next_run")
    list_filter = ("task_type", "is_active")
    search_fields = ("name",)


@admin.register(TaskRun)
class TaskRunAdmin(admin.ModelAdmin):
    """How task runs are listed in the admin site."""

    list_display = ("task", "started_at", "status", "duration")
    list_filter = ("status",)
