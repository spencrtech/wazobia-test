FROM python:3.12-slim

WORKDIR /usr/local/app

RUN apt-get update \
    && apt-get install -y --no-install-recommends libmagic1 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY . ./

# Static collection needs no deployment secrets or database. Coolify may expose
# runtime variables as Docker build arguments, so isolate this build step.
RUN env -i PATH="$PATH" HOME=/root DISABLE_FCM=1 \
    DJANGO_SETTINGS_MODULE=wa_gateway.settings.local \
    python manage.py collectstatic --noinput

RUN useradd --create-home wazobia \
    && chown -R wazobia:wazobia /usr/local/app

USER wazobia
EXPOSE 7000

CMD ["gunicorn", "wa_gateway.wsgi:application", "--workers", "2", "--bind", "0.0.0.0:7000"]
