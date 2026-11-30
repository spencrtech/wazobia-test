#! /bin/sh

(exec gunicorn wa_gateway.wsgi:application -w 2 -b 0.0.0.0:7000)
