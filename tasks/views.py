"""The pages of the site. Each view reads the database and fills in an HTML template."""
from django.contrib import messages
from django.db.models import OuterRef, Subquery
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .forms import TaskForm
from .models import Task, TaskRun
from .runner import run_task

# Choices for the status filter on the dashboard: (value in the URL, label)
STATUS_CHOICES = [
    ("all", "All tasks"),
    ("active", "Active"),
    ("paused", "Paused"),
    ("success", "Last run succeeded"),
    ("failed", "Last run failed"),
]


def _tasks_with_latest_run():
    """Return all tasks, each one with the status, time, and output of its latest run."""
    latest = TaskRun.objects.filter(task=OuterRef("pk")).order_by("-started_at")
    return Task.objects.annotate(
        last_status=Subquery(latest.values("status")[:1]),
        last_run_at=Subquery(latest.values("started_at")[:1]),
        last_output=Subquery(latest.values("output")[:1]),
    )


def _redirect_back(request):
    """Send the user back to the page they came from, or to the dashboard."""
    target = request.POST.get("next", "")
    if target and url_has_allowed_host_and_scheme(target, allowed_hosts={request.get_host()}):
        return redirect(target)
    return redirect("dashboard")


def dashboard(request):
    """Page 1: list every task, filtered by the search box and status choice in the URL."""
    query = request.GET.get("q", "").strip()
    status = request.GET.get("status", "all")

    everything = _tasks_with_latest_run()
    tasks = everything
    if query:
        tasks = tasks.filter(name__icontains=query)
    if status == "active":
        tasks = tasks.filter(is_active=True)
    elif status == "paused":
        tasks = tasks.filter(is_active=False)
    elif status in (TaskRun.SUCCESS, TaskRun.FAILED):
        tasks = tasks.filter(last_status=status)

    context = {
        "tasks": tasks,
        "q": query,
        "status": status,
        "status_choices": STATUS_CHOICES,
        "total_count": everything.count(),
        "active_count": everything.filter(is_active=True).count(),
        "failed_count": everything.filter(last_status=TaskRun.FAILED).count(),
    }
    return render(request, "tasks/dashboard.html", context)


def task_detail(request, pk):
    """Page 2: one task's settings and its run history, with a status filter."""
    task = get_object_or_404(Task, pk=pk)
    status = request.GET.get("status", "all")

    runs = task.runs.all()
    if status in (TaskRun.SUCCESS, TaskRun.FAILED):
        runs = runs.filter(status=status)

    total_runs = task.runs.count()
    successful_runs = task.runs.filter(status=TaskRun.SUCCESS).count()
    context = {
        "task": task,
        "runs": runs[:100],
        "status": status,
        "total_runs": total_runs,
        "successful_runs": successful_runs,
        "success_rate": round(100 * successful_runs / total_runs) if total_runs else None,
    }
    return render(request, "tasks/task_detail.html", context)


def task_form(request, pk=None):
    """Page 3: the Add Task form, or the Edit Task form filled in with a saved task."""
    task = get_object_or_404(Task, pk=pk) if pk else None
    if request.method == "POST":
        form = TaskForm(request.POST, instance=task)
        if form.is_valid():
            saved = form.save(commit=False)
            saved.next_run = saved.compute_next_run()
            saved.save()
            messages.success(request, f'Task "{saved.name}" saved.')
            return redirect("task_detail", pk=saved.pk)
    else:
        form = TaskForm(instance=task)
    return render(request, "tasks/task_form.html", {"form": form, "task": task})


@require_POST
def task_toggle(request, pk):
    """Pause an active task or resume a paused one."""
    task = get_object_or_404(Task, pk=pk)
    task.is_active = not task.is_active
    if task.is_active:
        task.next_run = task.compute_next_run()
    task.save()
    messages.success(request, f'Task "{task.name}" is now {"active" if task.is_active else "paused"}.')
    return _redirect_back(request)


@require_POST
def task_run(request, pk):
    """Run a task immediately ("Run now") and show the result."""
    task = get_object_or_404(Task, pk=pk)
    run = run_task(task)
    if run.status == TaskRun.SUCCESS:
        messages.success(request, f'"{task.name}" ran: {run.output}')
    else:
        messages.error(request, f'"{task.name}" failed: {run.output}')
    return _redirect_back(request)


def task_delete(request, pk):
    """Ask for confirmation (GET), then delete the task and its run history (POST)."""
    task = get_object_or_404(Task, pk=pk)
    if request.method == "POST":
        name = task.name
        task.delete()
        messages.success(request, f'Task "{name}" was deleted.')
        return redirect("dashboard")
    return render(request, "tasks/task_confirm_delete.html", {"task": task})
