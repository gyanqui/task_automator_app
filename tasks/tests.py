"""Automated tests. Run them with: python manage.py test"""
from datetime import time, timedelta
from unittest import mock

import requests
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from . import actions
from .models import Task, TaskRun
from .runner import run_due_tasks, run_task


def make_note_task(**overrides):
    """Create and return a simple note task that runs every 5 minutes."""
    data = dict(name="Note", task_type=Task.NOTE, message="hello",
                schedule_type=Task.INTERVAL, interval_minutes=5)
    data.update(overrides)
    return Task.objects.create(**data)


class ScheduleTests(TestCase):
    """Tests for working out when a task runs next."""

    def test_interval_adds_the_minutes(self):
        """An interval task runs N minutes after the starting time."""
        task = Task(name="a", schedule_type=Task.INTERVAL, interval_minutes=10)
        now = timezone.now()
        self.assertEqual(task.compute_next_run(after=now), now + timedelta(minutes=10))

    def test_daily_is_within_the_next_24_hours(self):
        """A daily task's next run is in the future but less than a day (and a bit) away."""
        task = Task(name="a", schedule_type=Task.DAILY, run_time=time(8, 0))
        now = timezone.now()
        next_run = task.compute_next_run(after=now)
        self.assertGreater(next_run, now)
        self.assertLessEqual(next_run, now + timedelta(days=1, minutes=1))

    def test_once_in_the_past_never_runs(self):
        """A one-time task whose date has passed has no next run."""
        task = Task(name="a", schedule_type=Task.ONCE, run_at=timezone.now() - timedelta(hours=1))
        self.assertIsNone(task.compute_next_run())

    def test_new_task_gets_a_next_run(self):
        """Saving a new task schedules its first run automatically."""
        self.assertIsNotNone(make_note_task().next_run)


class ActionTests(TestCase):
    """Tests for the small task actions."""

    @mock.patch("tasks.actions.requests.get")
    def test_website_check_up(self, fake_get):
        """A 200 answer counts as a success."""
        fake_get.return_value.status_code = 200
        fake_get.return_value.elapsed.total_seconds.return_value = 0.12
        ok, message = actions.check_website("https://example.com")
        self.assertTrue(ok)
        self.assertIn("200", message)

    @mock.patch("tasks.actions.requests.get", side_effect=requests.ConnectionError("down"))
    def test_website_check_down(self, fake_get):
        """A network error counts as a failure instead of crashing."""
        ok, message = actions.check_website("https://example.com")
        self.assertFalse(ok)
        self.assertIn("Could not reach", message)

    def test_note_falls_back_to_the_name(self):
        """A note with no message saves the task name."""
        self.assertEqual(actions.build_note("Water plants", "  "), "Water plants")


class RunnerTests(TestCase):
    """Tests for running tasks and saving the results."""

    def test_note_task_saves_a_successful_run(self):
        """Running a note task logs a success with the note text."""
        run = run_task(make_note_task())
        self.assertEqual(run.status, TaskRun.SUCCESS)
        self.assertEqual(run.output, "hello")

    @mock.patch("tasks.actions.requests.get", side_effect=requests.Timeout("slow"))
    def test_failed_website_is_saved_as_failed(self, fake_get):
        """A website that times out is saved as a failed run."""
        task = make_note_task(task_type=Task.WEBSITE, target="https://example.com")
        self.assertEqual(run_task(task).status, TaskRun.FAILED)

    def test_email_task_uses_the_console_backend(self):
        """An email task succeeds and puts one message in Django's test outbox."""
        from django.core import mail

        task = make_note_task(task_type=Task.EMAIL, target="a@example.com")
        self.assertEqual(run_task(task).status, TaskRun.SUCCESS)
        self.assertEqual(len(mail.outbox), 1)

    def test_due_task_runs_once_and_is_rescheduled(self):
        """A due task runs, then its next run moves into the future."""
        task = make_note_task()
        Task.objects.filter(pk=task.pk).update(next_run=timezone.now() - timedelta(minutes=1))
        self.assertEqual(run_due_tasks(), 1)
        task.refresh_from_db()
        self.assertGreater(task.next_run, timezone.now())
        self.assertEqual(task.runs.count(), 1)
        self.assertEqual(run_due_tasks(), 0)

    def test_paused_task_is_skipped(self):
        """A paused task does not run even when it is due."""
        task = make_note_task(is_active=False)
        Task.objects.filter(pk=task.pk).update(next_run=timezone.now() - timedelta(minutes=1))
        self.assertEqual(run_due_tasks(), 0)


class ViewTests(TestCase):
    """Tests for the pages."""

    def form_data(self, **overrides):
        """Return valid form data for a new note task, with optional changes."""
        data = {"name": "New note", "task_type": "note", "target": "", "message": "hi",
                "schedule_type": "interval", "interval_minutes": "5", "run_time": "", "run_at": ""}
        data.update(overrides)
        return data

    def test_dashboard_lists_tasks(self):
        """The dashboard shows a task's name."""
        make_note_task(name="Water plants")
        response = self.client.get(reverse("dashboard"))
        self.assertContains(response, "Water plants")

    def test_dashboard_search_filters_by_name(self):
        """The ?q= search box hides tasks that do not match."""
        make_note_task(name="Water plants")
        make_note_task(name="Backup files")
        response = self.client.get(reverse("dashboard"), {"q": "water"})
        self.assertContains(response, "Water plants")
        self.assertNotContains(response, "Backup files")

    def test_dashboard_status_filter(self):
        """The ?status=paused filter shows only paused tasks."""
        make_note_task(name="Active one")
        make_note_task(name="Paused one", is_active=False)
        response = self.client.get(reverse("dashboard"), {"status": "paused"})
        self.assertContains(response, "Paused one")
        self.assertNotContains(response, "Active one")

    def test_detail_page_shows_run_history(self):
        """The details page lists the task's saved runs."""
        task = make_note_task()
        run_task(task)
        response = self.client.get(reverse("task_detail", args=[task.pk]))
        self.assertContains(response, "100% succeeded")

    def test_create_task(self):
        """Posting a valid form creates a scheduled task."""
        response = self.client.post(reverse("task_create"), self.form_data())
        self.assertEqual(Task.objects.count(), 1)
        self.assertRedirects(response, reverse("task_detail", args=[Task.objects.get().pk]))
        self.assertIsNotNone(Task.objects.get().next_run)

    def test_bad_website_address_is_rejected(self):
        """A website task needs a full http(s) address."""
        data = self.form_data(task_type="website", target="not a url")
        response = self.client.post(reverse("task_create"), data)
        self.assertEqual(Task.objects.count(), 0)
        self.assertContains(response, "Enter a full web address")

    def test_interval_must_be_at_least_one(self):
        """An interval of zero minutes is rejected."""
        response = self.client.post(reverse("task_create"), self.form_data(interval_minutes="0"))
        self.assertEqual(Task.objects.count(), 0)
        self.assertContains(response, "Enter a number of minutes")

    def test_edit_form_is_filled_in(self):
        """The edit page starts with the saved values."""
        task = make_note_task(name="Saved name")
        response = self.client.get(reverse("task_edit", args=[task.pk]))
        self.assertContains(response, "Saved name")

    def test_toggle_pauses_and_resumes(self):
        """The pause button flips is_active, and pressing it again resumes the task."""
        task = make_note_task()
        self.client.post(reverse("task_toggle", args=[task.pk]))
        task.refresh_from_db()
        self.assertFalse(task.is_active)
        self.client.post(reverse("task_toggle", args=[task.pk]))
        task.refresh_from_db()
        self.assertTrue(task.is_active)

    def test_run_now_creates_a_run(self):
        """The Run now button runs the task immediately."""
        task = make_note_task()
        self.client.post(reverse("task_run", args=[task.pk]))
        self.assertEqual(task.runs.count(), 1)

    def test_delete_removes_task_and_runs(self):
        """Deleting a task also deletes its run history."""
        task = make_note_task()
        run_task(task)
        self.client.post(reverse("task_delete", args=[task.pk]))
        self.assertEqual(Task.objects.count(), 0)
        self.assertEqual(TaskRun.objects.count(), 0)
