"""The small pieces of work a task can do. These do not need Django, so they are easy to test."""
import requests

# Never wait longer than this for a website to answer.
REQUEST_TIMEOUT_SECONDS = 10


def check_website(url, timeout=REQUEST_TIMEOUT_SECONDS):
    """Request a web page and return (ok, message) describing the answer.

    A status code below 400 counts as "up". Network errors count as "down"
    instead of crashing the scheduler.
    """
    try:
        response = requests.get(url, timeout=timeout, headers={"User-Agent": "TaskAutomator/1.0"})
    except requests.RequestException as exc:
        return False, f"Could not reach {url}: {exc.__class__.__name__}"
    seconds = response.elapsed.total_seconds()
    ok = response.status_code < 400
    return ok, f"{url} answered {response.status_code} in {seconds:.2f}s"


def build_email(name, message):
    """Return the (subject, body) for an email reminder task."""
    subject = f"Reminder: {name}"
    body = message.strip() or f"This is your scheduled reminder for '{name}'."
    return subject, body


def build_note(name, message):
    """Return the text saved by a note task (the message, or the task name if empty)."""
    return message.strip() or name
