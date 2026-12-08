"""Adds a few sample tasks so the dashboard has something to show."""
from datetime import time

from django.core.management.base import BaseCommand

from tasks.models import Task


class Command(BaseCommand):
    """python manage.py seed_tasks"""

    help = "Create three sample tasks (safe to run more than once)."

    def handle(self, *args, **options):
        """Create the sample tasks unless they already exist."""
        samples = [
            dict(name="Check example.com", task_type=Task.WEBSITE, target="https://example.com",
                 schedule_type=Task.INTERVAL, interval_minutes=2),
            dict(name="Morning reminder", task_type=Task.EMAIL, target="me@example.com",
                 message="Time to plan the day!", schedule_type=Task.DAILY, run_time=time(8, 0)),
            dict(name="Stretch break", task_type=Task.NOTE, message="Stand up and stretch.",
                 schedule_type=Task.INTERVAL, interval_minutes=1),
        ]
        created = 0
        for data in samples:
            _, was_created = Task.objects.get_or_create(name=data["name"], defaults=data)
            created += was_created
        self.stdout.write(self.style.SUCCESS(f"Added {created} sample task(s)."))
