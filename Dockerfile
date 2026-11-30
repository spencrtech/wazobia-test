FROM python:3.12-slim

WORKDIR /usr/local/app

RUN apt-get update \
    && apt-get install -y --no-install-recommends libmagic1 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY . ./

# Static collection does not need live credentials, Firebase, or a database.
RUN DISABLE_FCM=1 python manage.py collectstatic --noinput \
    && useradd --create-home wazobia \
    && chown -R wazobia:wazobia /usr/local/app

USER wazobia
EXPOSE 7000

CMD ["gunicorn", "wa_gateway.wsgi:application", "--workers", "2", "--bind", "0.0.0.0:7000"]
