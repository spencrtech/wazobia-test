#! /bin/sh
find . -type f -name "*.py" -not -path "./virenv/*" -exec cat {} + | wc -l