#!/bin/sh
# Runs every time the app starts on the host.
python manage.py collectstatic --noinput
python manage.py migrate --noinput
if [ "$SEED_DEMO" = "1" ]; then python manage.py seed_demo; fi   # adds sample data once
exec gunicorn config.wsgi --bind 0.0.0.0:${PORT:-10000}
