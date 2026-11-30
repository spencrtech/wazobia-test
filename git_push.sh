#! /bin/sh

echo $CMD

./run_test.sh
pip freeze > requirements.txt
git add -A
git commit -m "$1"
git push --set-upstream Wazobia "$2"