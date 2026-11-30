#!/bin/sh
set -eu

# Staging has one web replica. Apply committed migrations before accepting traffic.
python manage.py migrate --noinput
exec gunicorn wa_gateway.wsgi:application --workers 2 --bind 0.0.0.0:7000
