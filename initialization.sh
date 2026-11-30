#! /bin/sh
(
    (exec ./prepare.sh || exit 1) &&
        (exec ./init_db.sh || exit 1) &&
        (exec ./init_app.sh || exit 1)
)
