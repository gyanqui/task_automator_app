"""URL routes for the tasks app. Each route points to a view in views.py."""
from django.urls import path

from . import views

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("tasks/new/", views.task_form, name="task_create"),
    path("tasks/<int:pk>/", views.task_detail, name="task_detail"),
    path("tasks/<int:pk>/edit/", views.task_form, name="task_edit"),
    path("tasks/<int:pk>/toggle/", views.task_toggle, name="task_toggle"),
    path("tasks/<int:pk>/run/", views.task_run, name="task_run"),
    path("tasks/<int:pk>/delete/", views.task_delete, name="task_delete"),
]
