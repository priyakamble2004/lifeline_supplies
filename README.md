# LifeLine Supplies (simple version)
Read HOW_IT_WORKS.md first. It explains the project in plain words.

## Run it
First time only:
    pip install -r requirements.txt
    python manage.py migrate
    python manage.py seed_demo        # optional: sample data
Every time:
    python manage.py runserver
Open http://127.0.0.1:8000

Demo logins (password Demo@12345): demo_manager, demo_centre1, demo_centre2.
To put the sample supplies in your own manager account: python manage.py seed_demo --manager yourname

## Deploy (free): Render + Aiven MySQL
Full steps are in DEPLOY.md. In short: put the project on GitHub, create a free MySQL database on Aiven,
create a free Web Service on Render, build command `pip install -r requirements.txt`, start command `sh start.sh`,
and add the environment variables listed in DEPLOY.md.
