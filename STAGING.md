# Spencer Labs staging environment

This environment is for test accounts and Paystack test transactions. Do not copy
production student data or production credentials into it.

## Source and Coolify resource

1. Deploy the clean `main` snapshot in `spencrtech/wazobia-test`, connected to the
   `spencer-lab-github` GitHub App. The vendor `WEPMAX` remote remains separate;
   its older commits were not copied because GitHub detected secrets in them.
2. In Coolify, select project **wazobia**, environment **development**, destination
   **Spencer Labs**, and create a **Git-based Docker Compose** application from that
   repository. Select `/compose.staging.yml` as its Compose file.
3. Configure an HTTPS public domain for the `web` service on internal port `7000`
   and disable search indexing for that domain.
   Do not publish PostgreSQL or Redis ports. Coolify generates the stack's Django
   secret, PostgreSQL password, and web domain from `SERVICE_*` variables.

## Required configuration

- Set `PAYSTACK_SECRET_KEY` to a **test** secret in Coolify. The staging settings
  reject live Paystack secret keys. An invalid `sk_test_` placeholder can boot
  the API for infrastructure checks, but payment checkout and reconciliation
  cannot be tested until a real test secret replaces it. Keep this secret out
  of build-time variables.
- Set `CORS_ALLOWED_ORIGINS` to the exact staging frontend origin if a browser
  frontend will call the API. Set `CSRF_TRUSTED_ORIGINS` to the applicable HTTPS
  origin for admin or session-based requests.
- Set `AWS_STORAGE_BUCKET_NAME` and access credentials or an S3-compatible
  endpoint before testing uploads. Keep media test-only; the image does not
  contain AWS credentials. Without this configuration, upload flows are not ready.
- Set SMTP values before testing password-reset emails. Firebase push
  notifications are disabled in this stack (`DISABLE_FCM=1`).

All sensitive values belong in Coolify's runtime environment settings, never in
Git or the Docker build context. Do not make secret values available as build
arguments. The stack contains a private PostgreSQL container with a persistent
volume, a Redis container, one web process, one Celery worker, and one Celery
beat process. The single web process applies committed migrations before serving
requests; do not scale this staging Compose file's web service above one replica.

## Verification

1. Confirm all five services start and `https://<staging-domain>/health/` returns
   `{"status":"ok"}`.
2. Check the migration and worker logs. Confirm the payment verification schedule
   is registered once.
3. Test sign-in, one-time password reset, course purchase with Paystack test
   keys, webhook handling, scheduled payment reconciliation, enrollment, email,
   and media uploads with test accounts.
4. Enable PostgreSQL backups and test a restore before relying on this environment.

## Test administrator

In Coolify, open this application's **Terminal** and select the `web` container.
Run `python manage.py create_staging_admin --email <your-test-email>`. The command
prompts twice for the password without echoing it, creates both Django and app
admin permissions, and refuses to run outside `STAGING=1`. It will not change an
existing account. Do not put a password in the command line or Coolify variables.

This staging stack does not deploy the frontend. Production needs its own
infrastructure, release process, and security review.
