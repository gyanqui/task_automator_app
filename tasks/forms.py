"""The Add/Edit Task form, including all the input checks."""
from django import forms
from django.core.exceptions import ValidationError
from django.core.validators import URLValidator, validate_email
from django.utils import timezone

from .models import Task

# Formats the browser's date/time pickers send.
DATETIME_FORMATS = ["%Y-%m-%dT%H:%M", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M"]
TIME_FORMATS = ["%H:%M", "%H:%M:%S"]


class TaskForm(forms.ModelForm):
    """Create or edit a Task. Only the fields that match the chosen schedule are kept."""

    class Meta:
        model = Task
        fields = [
            "name",
            "task_type",
            "target",
            "message",
            "schedule_type",
            "interval_minutes",
            "run_time",
            "run_at",
        ]
        labels = {
            "name": "Task name",
            "task_type": "What should it do?",
            "target": "Website address or email",
            "message": "Message",
            "schedule_type": "How often?",
            "interval_minutes": "Run every (minutes)",
            "run_time": "Run every day at",
            "run_at": "Run once on",
        }
        widgets = {
            "message": forms.Textarea(attrs={"rows": 3}),
            "interval_minutes": forms.NumberInput(attrs={"min": 1}),
            "run_time": forms.TimeInput(attrs={"type": "time"}, format="%H:%M"),
            "run_at": forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"),
        }

    def __init__(self, *args, **kwargs):
        """Allow the date and time formats that browsers send."""
        super().__init__(*args, **kwargs)
        self.fields["run_at"].input_formats = DATETIME_FORMATS
        self.fields["run_time"].input_formats = TIME_FORMATS

    def clean(self):
        """Check the fields that depend on the task type and on the schedule."""
        cleaned = super().clean()
        task_type = cleaned.get("task_type")
        target = (cleaned.get("target") or "").strip()
        schedule = cleaned.get("schedule_type")

        # What the task does
        if task_type == Task.WEBSITE:
            if not target:
                self.add_error("target", "Enter the website address to check.")
            else:
                try:
                    URLValidator(schemes=["http", "https"])(target)
                except ValidationError:
                    self.add_error("target", "Enter a full web address such as https://example.com")
        elif task_type == Task.EMAIL:
            if not target:
                self.add_error("target", "Enter the email address to send the reminder to.")
            else:
                try:
                    validate_email(target)
                except ValidationError:
                    self.add_error("target", "Enter a valid email address.")
        else:
            target = ""
        cleaned["target"] = target

        # How often it runs. Fields that do not apply are cleared.
        if schedule == Task.INTERVAL:
            minutes = cleaned.get("interval_minutes")
            if not minutes or minutes < 1:
                self.add_error("interval_minutes", "Enter a number of minutes (1 or more).")
            cleaned["run_time"] = None
            cleaned["run_at"] = None
        elif schedule == Task.DAILY:
            if not cleaned.get("run_time"):
                self.add_error("run_time", "Choose the time of day.")
            cleaned["interval_minutes"] = None
            cleaned["run_at"] = None
        elif schedule == Task.ONCE:
            run_at = cleaned.get("run_at")
            if not run_at:
                self.add_error("run_at", "Choose the date and time.")
            elif self.instance.pk is None and run_at <= timezone.now():
                self.add_error("run_at", "Choose a time in the future.")
            cleaned["interval_minutes"] = None
            cleaned["run_time"] = None
        return cleaned
