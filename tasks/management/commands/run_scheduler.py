"""Backup scheduler: a loop you run in a second terminal instead of the built-in scheduler."""
import time

from django.conf import settings
from django.core.management.base import BaseCommand

from tasks.runner import run_due_tasks


class Command(BaseCommand):
    """python manage.py run_scheduler  (use --once to check a single time and stop)."""

    help = "Run due tasks every few seconds. Use this if the built-in scheduler gives you trouble."

    def add_arguments(self, parser):
        """Add the optional --once flag."""
        parser.add_argument("--once", action="store_true", help="Check for due tasks one time and exit.")

    def handle(self, *args, **options):
        """Check for due tasks, then repeat until Ctrl+C (or stop after one check with --once)."""
        if options["once"]:
            self.stdout.write(f"Ran {run_due_tasks()} task(s).")
            return
        self.stdout.write("Scheduler loop started. Press Ctrl+C to stop.")
        try:
            while True:
                ran = run_due_tasks()
                if ran:
                    self.stdout.write(f"Ran {ran} task(s).")
                time.sleep(settings.SCHEDULER_TICK_SECONDS)
        except KeyboardInterrupt:
            self.stdout.write("Scheduler stopped.")
