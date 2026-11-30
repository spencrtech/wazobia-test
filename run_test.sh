#! /bin/sh

black .
flake8 --exclude virenv,venv .
# coverage report
coverage run --source='.' manage.py test
