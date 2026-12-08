"""Runs tasks, saves each result as a TaskRun, and finds tasks that are due."""
import time

from django.conf import settings
from django.core.mail import send_mail
from django.utils import timezone

from . import actions
from .models import Task, TaskRun


def run_task(task):
    """Run one task right now and save the result as a TaskRun.

    Any error is caught and saved as a failed run, so one bad task can never
    crash the scheduler.
    """
    started = timezone.now()
    timer = time.monotonic()
    try:
        if task.task_type == Task.WEBSITE:
            ok, output = actions.check_website(task.target)
        elif task.task_type == Task.EMAIL:
            subject, body = actions.build_email(task.name, task.message)
            send_mail(subject, body, settings.DEFAULT_FROM_EMAIL, [task.target])
            ok, output = True, f"Reminder email for {task.target} sent (see the terminal)."
        elif task.task_type == Task.NOTE:
            ok, output = True, actions.build_note(task.name, task.message)
        else:
            ok, output = False, f"Unknown task type: {task.task_type}"
    except Exception as exc:  # any failure becomes a "failed" run
        ok, output = False, f"Error: {exc}"
    return TaskRun.objects.create(
        task=task,
        started_at=started,
        status=TaskRun.SUCCESS if ok else TaskRun.FAILED,
        duration=round(time.monotonic() - timer, 2),
        output=output[:2000],
    )


def run_due_tasks(now=None):
    """Run every active task whose next_run time has arrived. Return how many ran.

    Each task is "claimed" first by moving its next_run forward with one
    database update. If two processes ever look at the same task at once,
    only one of them wins the claim, so a task never runs twice.
    """
    now = now or timezone.now()
    due = Task.objects.filter(is_active=True, next_run__isnull=False, next_run__lte=now)
    ran = 0
    for task in due:
        new_next_run = task.compute_next_run(after=now)
        claimed = Task.objects.filter(pk=task.pk, next_run=task.next_run).update(next_run=new_next_run)
        if claimed:
            task.next_run = new_next_run
            run_task(task)
            ran += 1
    return ran
