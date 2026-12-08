"""App configuration. It also starts the scheduler when the test server starts."""
import os
import sys

from django.apps import AppConfig


class TasksConfig(AppConfig):
    """Settings for the tasks app."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "tasks"

    def ready(self):
        """Start the scheduler, but only inside the real `runserver` process.

        runserver with auto-reload starts two processes. The one that serves
        pages has RUN_MAIN="true", so we start the scheduler only there (or
        when --noreload is used). Commands like migrate or test never start it.
        Set DISABLE_SCHEDULER=1 to turn it off completely.
        """
        if "runserver" not in sys.argv or os.environ.get("DISABLE_SCHEDULER") == "1":
            return
        if "--noreload" not in sys.argv and os.environ.get("RUN_MAIN") != "true":
            return
        from . import scheduler

        scheduler.start()
