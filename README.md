# Overview

**Task Automator** is a small web app I built with Python and the Django framework. It lets me schedule tasks and have them run on their own. I create a task, choose what it does, and choose how often it runs (for example every 10 minutes, once a day, or one time on a date I pick). A scheduler running inside the app (APScheduler) runs the task at the right time and saves the result so I can see what happened.

To keep it simple and safe, the app only offers three kinds of tasks:

* **Website check** – requests a web address and records the status code and how long it took.
* **Email reminder** – sends a reminder email (in development it is printed in the terminal instead of really being sent).
* **Note / log entry** – saves a note to the run history.

I wrote this software to learn how a web framework works: how a request is routed to a Python function, how the function reads a database, and how the result is put into an HTML template. I also wanted to learn how to run work in the background of a web app.

[Software Demo Video](PASTE-YOUR-VIDEO-LINK-HERE)

# Web Pages

All pages are built by Django views (`tasks/views.py`) from data in the database, and they share one `base.html` template.

* **Dashboard (`/`)** – Lists every task with its type, schedule, status (Active, Paused, Success, Failed), latest result, and next run time. The list changes based on the search box (`?q=`) and the status filter (`?status=`) in the URL. Each row has **Run now**, **Pause/Resume**, and **Edit** buttons.
* **Task Details (`/tasks/<id>/`)** – Shows one task's settings and its run history from the `TaskRun` table, with the number of runs, the success rate (calculated from the runs), and a filter for successful or failed runs. From here I can run, pause, edit, or delete the task.
* **Add / Edit Task (`/tasks/new/` and `/tasks/<id>/edit/`)** – A form to create a task or change one. When editing, the form is filled in with the task's saved values. It checks the input (for example a real web address, a valid email, and at least 1 minute) and shows error messages. The fields shown change with the chosen task type and schedule.

# How to Run It

You need **Python 3.10 or newer** and **pip**. No database setup is needed because Django uses a SQLite file.

1. Get the code and open a terminal in the project folder (the one with `manage.py`).
2. Create and activate a virtual environment:
   * Windows (PowerShell): `python -m venv venv` then `venv\Scripts\Activate.ps1`
   * Mac / Linux: `python3 -m venv venv` then `source venv/bin/activate`
3. Install the packages: `pip install -r requirements.txt`
4. Create the database tables:
   * `python manage.py makemigrations tasks`
   * `python manage.py migrate`
5. (Optional) Add three sample tasks: `python manage.py seed_tasks`
6. Start the test server: `python manage.py runserver`
7. Open <http://127.0.0.1:8000/> in a web browser.

The scheduler starts together with the server and checks for due tasks every 30 seconds, so leave the server running to see tasks run. Press **Run now** to run a task immediately. Email reminders appear in the terminal window where the server is running.

Other useful commands:

* `python manage.py test` – runs the automated tests.
* `python manage.py createsuperuser` – creates a login for the admin site at <http://127.0.0.1:8000/admin/>.
* `python manage.py run_scheduler` – a backup scheduler you can run in a second terminal. If you use it, turn the built-in one off before starting the server so two schedulers do not run: in Windows PowerShell type `$env:DISABLE_SCHEDULER=1` and then `python manage.py runserver`; on Mac/Linux type `DISABLE_SCHEDULER=1 python manage.py runserver`.

Daily tasks use the time zone in `config/settings.py` (`TIME_ZONE`, set to `America/Lima`). Change it if you are somewhere else.

# Development Environment

* Python 3 and the **Django** web framework (Django's test server, ORM, templates, forms, and admin site)
* **APScheduler** to run the background scheduler
* **requests** library for the website check
* **SQLite** database (a single file, `db.sqlite3`, created by Django)
* HTML templates and one CSS file (no JavaScript framework; a few lines of plain JavaScript show or hide form fields)
* Visual Studio Code, Git, and GitHub

# Useful Websites

* [Django documentation and tutorial](https://docs.djangoproject.com/en/5.1/intro/tutorial01/)
* [Django forms documentation](https://docs.djangoproject.com/en/5.1/topics/forms/)
* [APScheduler documentation](https://apscheduler.readthedocs.io/en/3.x/)
* [Wikipedia – Django (web framework)](https://en.wikipedia.org/wiki/Django_(web_framework))
* [Wikipedia – Dynamic web page](https://en.wikipedia.org/wiki/Dynamic_web_page)

# Future Work

* Add user accounts so each person only sees their own tasks.
* Add more task types, such as fetching data from an API or backing up a folder.
* Show email reminders as real emails by using an SMTP server.
* Add a chart of how many runs succeeded or failed over time.
* Move the scheduler to a separate background worker for a real server.
