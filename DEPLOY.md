# Deploying LifeLine Supplies on PythonAnywhere (free)

You need a free account at pythonanywhere.com. Your site will be at `https://YOURNAME.pythonanywhere.com` (this project uses `lifelinesupplies`).
The database is SQLite (the `db.sqlite3` file). It is kept between restarts on PythonAnywhere, so no separate database service is needed.

## Step 1. Put the project on PythonAnywhere
Either upload the project zip (Files tab, Upload a file, then in a Bash console `unzip yourfile.zip -d lifeline_supplies`), or clone it from GitHub in a Bash console:

    git clone https://github.com/YOUR-NAME/lifeline_supplies.git lifeline_supplies

The folder with `manage.py` should end up at `/home/YOURNAME/lifeline_supplies`.

## Step 2. Create the virtualenv and install packages
In a Bash console:

    mkvirtualenv venv --python=python3.12
    cd ~/lifeline_supplies
    pip install -r requirements.txt

Later, to use it again: `workon venv`.

## Step 3. Set up the database and static files

    cd ~/lifeline_supplies
    python manage.py migrate
    python manage.py collectstatic --noinput

## Step 4. Create the web app
1. Open the Web tab, then Add a new web app, choose Manual configuration and Python 3.12.
2. Source code and Working directory: `/home/YOURNAME/lifeline_supplies`
3. Virtualenv: `/home/YOURNAME/.virtualenvs/venv`
4. Static files: add URL `/static/` pointing to `/home/YOURNAME/lifeline_supplies/staticfiles`
5. Click the WSGI configuration file link, delete everything in it, and paste:

```python
import os, sys
path = "/home/YOURNAME/lifeline_supplies"
if path not in sys.path:
    sys.path.insert(0, path)
os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings"
os.environ["SECRET_KEY"] = "put-a-long-random-text-here-50-plus-characters"
os.environ["DEBUG"] = "0"
os.environ["CSRF_ORIGINS"] = "https://YOURNAME.pythonanywhere.com"
from django.core.wsgi import get_wsgi_application
application = get_wsgi_application()
```

6. Replace YOURNAME everywhere, and use your own long random SECRET_KEY (never put it in GitHub).
7. Click the green Reload button on the Web tab. Open your site.

## Step 5. First use
Open `/register/` and create your accounts: a Warehouse Manager first, then a relief camp or an individual/family.
The warehouse manager taps a picture on the Stock page to add a supply.
Optional sample data: `python manage.py seed_demo` (logins demo_manager, demo_centre1, demo_centre2, demo_person1, password Demo@12345).

## Updating the site later
Change the files (upload the changed files in the Files tab, or `git pull` if you use GitHub). Then in a Bash console:

    workon venv
    cd ~/lifeline_supplies
    python manage.py migrate
    python manage.py collectstatic --noinput

Click Reload on the Web tab, then press Ctrl+F5 in the browser.

Your PC, GitHub and the website are three separate copies: a change on your PC does not appear online until you upload it or run `git pull` on the server.
Do not upload your local `db.sqlite3` over the live one, or you will replace the real data. It is listed in `.gitignore`, so GitHub never has it.

## Things to know
- A free PythonAnywhere site needs to be renewed: log in and press the "Run until 1 month from today" button on the Web tab about once a month, or the site is switched off.
- Free accounts can only reach a few websites from code. This project does not need any.
- If you add a model field, run `python manage.py makemigrations` on your PC, commit and upload the new migration file, then run `migrate` on the server.
- Supplies are shared: every camp sees all supplies. A manager only sees the requests for the supplies they own.

## If something goes wrong
Always read the last lines of the Error log (Web tab). It nearly always names the problem.
- "no such column ...": the database is missing a migration. Run `python manage.py migrate` (and `makemigrations` on your PC first if it says there are changes not yet in a migration).
- Page has no colours or pictures: run `collectstatic`, check the Static files entry on the Web tab, then Reload.
- "No module named django": you are not in the virtualenv. Run `workon venv`.
- Login or a form shows a CSRF 403 error: open the site with https://, check `CSRF_ORIGINS` in the WSGI file, and open the page again in a fresh tab.
- The change is not visible: click Reload, then hard refresh (Ctrl+F5) or try an Incognito window.
