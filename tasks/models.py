"""Database models: a Task is a scheduled job, a TaskRun is one time it ran."""
from datetime import datetime, timedelta

from django.db import models
from django.utils import timezone


class Task(models.Model):
    """A job that the scheduler runs automatically on a schedule."""

    # What the task does
    WEBSITE = "website"
    EMAIL = "email"
    NOTE = "note"
    TYPE_CHOICES = [
        (WEBSITE, "Website check"),
        (EMAIL, "Email reminder"),
        (NOTE, "Note / log entry"),
    ]

    # How often the task runs
    INTERVAL = "interval"
    DAILY = "daily"
    ONCE = "once"
    SCHEDULE_CHOICES = [
        (INTERVAL, "Every N minutes"),
        (DAILY, "Daily at a set time"),
        (ONCE, "Once at a set date and time"),
    ]

    name = models.CharField(max_length=100)
    task_type = models.CharField(max_length=20, choices=TYPE_CHOICES, default=WEBSITE)
    target = models.CharField(
        max_length=255,
        blank=True,
        help_text="Website address for a website check, or the email address for a reminder.",
    )
    message = models.TextField(
        blank=True,
        help_text="Text for an email reminder or a note.",
    )
    schedule_type = models.CharField(max_length=20, choices=SCHEDULE_CHOICES, default=INTERVAL)
    interval_minutes = models.PositiveIntegerField(null=True, blank=True)
    run_time = models.TimeField(null=True, blank=True)
    run_at = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    # When the scheduler should run this task next (None means "never again").
    next_run = models.DateTimeField(null=True, blank=True, editable=False)
    created_on = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        """Show the task's name in the admin site and in the shell."""
        return self.name

    def schedule_summary(self):
        """Return a short, human-readable description of the schedule."""
        if self.schedule_type == self.INTERVAL and self.interval_minutes:
            return f"Every {self.interval_minutes} min"
        if self.schedule_type == self.DAILY and self.run_time:
            return f"Daily at {self.run_time.strftime('%H:%M')}"
        if self.schedule_type == self.ONCE and self.run_at:
            return f"Once on {timezone.localtime(self.run_at).strftime('%b %d, %H:%M')}"
        return "Not scheduled"

    def compute_next_run(self, after=None):
        """Work out the next time this task should run, counting from `after` (default: now).

        Returns None when the task will not run again (for example a one-time
        task whose date has already passed).
        """
        now = after or timezone.now()
        if self.schedule_type == self.INTERVAL and self.interval_minutes:
            return now + timedelta(minutes=self.interval_minutes)
        if self.schedule_type == self.DAILY and self.run_time:
            local_now = timezone.localtime(now)
            candidate = timezone.make_aware(datetime.combine(local_now.date(), self.run_time))
            if candidate <= now:
                candidate += timedelta(days=1)
            return candidate
        if self.schedule_type == self.ONCE and self.run_at and self.run_at > now:
            return self.run_at
        return None

    def save(self, *args, **kwargs):
        """Save the task, giving brand-new tasks their first scheduled run time."""
        if self._state.adding and self.next_run is None:
            self.next_run = self.compute_next_run()
        super().save(*args, **kwargs)


class TaskRun(models.Model):
    """One execution of a task, with its result. Deleted together with its task."""

    SUCCESS = "success"
    FAILED = "failed"
    STATUS_CHOICES = [(SUCCESS, "Success"), (FAILED, "Failed")]

    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name="runs")
    started_at = models.DateTimeField(default=timezone.now)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES)
    duration = models.FloatField(default=0, help_text="Seconds the run took.")
    output = models.TextField(blank=True)

    class Meta:
        ordering = ["-started_at"]

    def __str__(self):
        """Show which task ran, when, and how it ended."""
        return f"{self.task.name} at {self.started_at:%Y-%m-%d %H:%M} ({self.status})"
