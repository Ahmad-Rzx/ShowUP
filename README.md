# ShowUp

ShowUp is a small event platform built around commitment-based RSVPs. People can
discover events, reserve a spot, confirm their attendance, check in on the day,
and leave a review afterwards. Hosts get a dashboard with attendee lists, check-in
codes, and reliability labels for the people who signed up.

This is a semester project for Web Technologies, reimplemented in Django. The
original version was built with plain HTML, CSS, JavaScript, PHP, and MySQL.

## Features

- Account signup, login, logout, and a profile page
- Browse upcoming events with search, category, and mode filters
- Physical and online events, with online links shown only to the host and confirmed attendees
- Event creation, editing, and cancellation for hosts
- Capacity-aware RSVPs with an automatic waitlist
- FIFO waitlist promotion when a spot opens
- A confirmation step before the event starts
- Check-in with a six-character code during the event window
- One rating and review per attendee after check-in
- Reliability labels calculated from confirmed and attended events
- My Events page with upcoming and past RSVPs
- Host dashboard with events, attendee lists, and check-in codes

## Tech stack

| Layer | Technology |
|---|---|
| Backend | Django 5.2 |
| Database | SQLite (Django ORM) |
| Frontend | Django templates, HTML, CSS, vanilla JavaScript |
| Server | Django development server |

No separate database server or build step is required.

## Requirements

- Python 3.10 or newer
- `pip`
- `venv`

## Quick start

From the project root:

```bash
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

Then open:

```text
http://127.0.0.1:8000
```

`python manage.py seed_demo` loads the demo host and the sample events. It is
safe to re-run; it skips events that already exist.

Demo login:

```text
Email:    demo.host@showup.test
Password: ShowUpDemo2026
```

The demo password and the online meeting URLs are for local development only.

## Demo walkthrough

1. Start the server with `python manage.py runserver`.
2. Sign in as `demo.host@showup.test` with password `ShowUpDemo2026`.
3. Open the Host dashboard and show the hosted sample events.
4. Create a test event that starts about 15 minutes from now.
5. Sign in as a second account in a private window and RSVP.
6. Confirm the RSVP, then check in while the event is in progress.
7. Submit a review and show the updated reliability label.

The seeded sample events are scheduled a few days ahead, so they are best for
browsing. Use a newly created event for the check-in and review flow.

## Project structure

```text
config/
  settings.py              project settings
  urls.py                  top-level URL table

accounts/
  models.py                custom User model (email login)
  forms.py                 SignupForm
  views.py                 signup, login, logout
  urls.py                  /signup/, /login/, /logout/
  templates/accounts/      login and signup pages

events/
  models.py                Category, Event, Registration, EventReview
  forms.py                 EventForm
  services.py              reliability stats and waitlist promotion
  views.py                 home, browse, event CRUD, RSVP, check-in, review
  urls.py                  app URLs
  admin.py                 admin registrations
  migrations/              schema and category seed data
  management/commands/     seed_demo command
  templates/events/        event pages

templates/
  base.html                shared layout for signed-in pages
  base_auth.html           shared layout for login and signup
  partials/                reusable template pieces

static/
  css/style.css            shared styles
  css/signup.css           auth page styles
  js/                      login, signup, event form, confirm helpers

manage.py
requirements.txt
```

## Event rules

Events are either `physical` or `online`. Physical events store a venue, address,
and city. Online events store a meeting link that is shown only to the host and
to attendees who have confirmed.

A registration moves through these states:

- `registered`: the user has an active spot
- `waitlisted`: the event was full when the user tried to RSVP
- `cancelled`: the user cancelled or the host cancelled the event

Capacity counts only `registered` rows. When a registered attendee cancels, the
oldest waitlisted attendee is promoted automatically. Waitlist order is first in,
first out.

Check-in opens 30 minutes before the start time and closes when the event ends.
An attendee must have confirmed before checking in.

Reviews accept one rating from 1 to 5 per user and event, and only after that
user has checked in. Reliability is calculated as `attended / confirmed`. Users
with fewer than three confirmed events are shown as `New`. After that, the label
is Highly reliable (90 percent or more), Reliable (70 percent or more), Sometimes
reliable (40 percent or more), or Unreliable.

## Security notes

- Django's ORM is used for all database access.
- Every POST form includes `{% csrf_token %}`, and Django verifies it.
- Pages that require login use `LoginRequiredMixin` or `@login_required`.
- Event editing and cancellation verify host ownership.
- Django templates escape user and database content by default.
- Login errors stay generic and never reveal whether the email or password was wrong.
- Passwords are hashed by Django. Never create users with a plain-text password.
- `db.sqlite3` and the virtual environment are gitignored.

## Common commands

| Task | Command |
|---|---|
| Start the site | `python manage.py runserver` |
| Apply migrations | `python manage.py migrate` |
| Create migrations | `python manage.py makemigrations` |
| Load demo data | `python manage.py seed_demo` |
| Open a Django shell | `python manage.py shell` |
| Create an admin user | `python manage.py createsuperuser` |

## Credits

ShowUp was built by Ahmad and Sultan for a Web Technologies semester project.