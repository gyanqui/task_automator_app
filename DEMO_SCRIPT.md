# Demo Video Script (about 4–5 minutes)

The submission form asks for a video that includes **you in a window** (webcam or a small camera box), so record your screen and your face together. Then paste the video link in the README, in the submission form, and in the MS Teams channel.

## Before you record

1. Run `python manage.py seed_tasks` and start the server with `python manage.py runserver`.
2. Open the site at http://127.0.0.1:8000/ and put the terminal window next to the browser so the viewer can see both.
3. Open `tasks/models.py`, `tasks/views.py`, and `tasks/runner.py` in VS Code.

## What to say and show

1. **Intro (20 sec)** – Say your name and that this is Module 3, a Django web app called Task Automator that schedules and runs repetitive tasks.
2. **Dashboard (45 sec)** – Show the list of tasks. Use the search box and the status filter and point out that the URL changes (`?q=` and `?status=`). This is the interactive requirement.
3. **Add a task (60 sec)** – Click *Add task*. Try a bad web address to show the error message. Then create a "Website check" every 1 minute with a real address and save it.
4. **Run now and scheduler (60 sec)** – Press *Run now* and show the message. Then wait for the scheduler to run a task by itself. Show the terminal (an email reminder prints there) and the new row in the run history.
5. **Task Details (30 sec)** – Open a task and show the run history, the success rate, and the filter. Try *Pause* and *Edit* (the form is filled in with the saved values).
6. **Database (30 sec)** – Open `tasks/models.py` and explain the two tables, `Task` and `TaskRun`, and that Django saves to SQLite (`db.sqlite3`). Optionally show `/admin/`.
7. **Code tour (60 sec)** – Show `views.py` (a view reads the database and renders a template), `runner.py` (`run_due_tasks`), and `scheduler.py` (APScheduler checks every 30 seconds). Say that every function has a comment.
8. **Wrap-up (20 sec)** – Say what you learned (how requests become pages, forms, ORM, background jobs) and one thing you would add next.
