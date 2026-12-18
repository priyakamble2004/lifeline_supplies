# LifeLine Supplies (simple version)

A Django website for flood relief: a warehouse manager keeps the stock list, and relief camps or individual families request supplies and track them until they are delivered.
Read HOW_IT_WORKS.md first. It explains the project in plain words.

Live site: https://lifelinesupplies.pythonanywhere.com

## Roles
- **Warehouse Manager**: adds stock, approves or rejects requests, marks them dispatched and delivered.
- **Relief Camp**: sees the supplies, requests what it needs, tracks each request.
- **Individual or family**: does the same as a camp.

## Run it on your own computer
You need Python 3.10 or newer. In a terminal, inside the folder that contains `manage.py`:

First time only:

    pip install -r requirements.txt
    python manage.py migrate
    python manage.py seed_demo        # optional: sample data

Every time:

    python manage.py runserver

Open http://127.0.0.1:8000

Demo logins (password Demo@12345): demo_manager, demo_centre1, demo_centre2, demo_person1.
To put the sample supplies in your own manager account: `python manage.py seed_demo --manager yourname`

## Environment variables
Running on your own computer needs none: it uses SQLite and debug mode by default.
For a live site, `.env.example` lists every variable name with sample values (SECRET_KEY, DEBUG, CSRF_ORIGINS, and optional MySQL ones).
Set them in your host's settings (on PythonAnywhere, in the WSGI file as shown in DEPLOY.md), then press Reload. Never commit real secrets.
To make a SECRET_KEY: `python -c "import secrets; print(secrets.token_urlsafe(50))"`

## Run the tests

    python manage.py test

## Deploy (free): PythonAnywhere
Full steps are in DEPLOY.md. In short: put the project on PythonAnywhere (upload the zip or `git clone`), create a virtualenv and
`pip install -r requirements.txt`, run `python manage.py migrate` and `python manage.py collectstatic --noinput`, create a
Manual configuration web app (Python 3.12), add the `/static/` mapping, paste the WSGI settings from DEPLOY.md, and press Reload.
The database is the SQLite file `db.sqlite3` on the server. It is not stored in GitHub (see .gitignore).

## Optional: other hosts
`start.sh`, `gunicorn` and the MySQL settings in `config/settings.py` (used when `MYSQL_NAME` is set) are for hosts such as Render.
They are not used on PythonAnywhere and can be ignored.
