#! /bin/sh

(python manage.py migrate || exit 1)
    # Fixture data was removed from the repo. Restore a loaddata step here if
    # database seeding is needed, e.g.:
    # (python manage.py loaddata prod_user.json || exit 1)
