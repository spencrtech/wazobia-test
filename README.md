# Wazobia Academy — Backend API

This is the backend that powers the Wazobia Academy LMS: authentication, courses,
payments, feeds, notifications and the admin dashboard. It's a Django + Django REST
Framework project.

![Docker build](https://github.com/WazobiAcademy/wa_gateway/actions/workflows/docker-builder.yml/badge.svg)
![Main branch tests](https://github.com/WazobiAcademy/wa_gateway/actions/workflows/django.yml/badge.svg?branch=main)

## Before you start

A couple of things the app needs no matter how you run it:

### 1. Environment variables

We ship a `.env.example` with every variable the project reads. Copy it and fill in
the blanks:

```bash
cp .env.example .env
```

At minimum you'll want a real `SECRET_KEY`, your database URL (`DATABASE_DEFAULT_URLS`),
email/SMTP settings, your media storage keys (S3 or any S3-compatible provider) and your
Paystack secret. Under **production settings** (`wa_gateway.settings.production`),
`SECRET_KEY`, `PAYSTACK_SECRET_KEY` and `ALLOWED_HOSTS` are required — the app fails fast
with a clear error if any is missing, rather than booting in a broken state. If you leave
`DATABASE_DEFAULT_URLS` unset the app falls back to a local SQLite database, which is
handy for quick local runs.

Host and origin allow-lists (`ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`,
`CORS_ALLOWED_ORIGINS`, `CORS_ALLOWED_ORIGIN_REGEXES`) are read from the environment as
comma-separated values — set them to your own domains.

### 2. Firebase credentials

Push notifications use Firebase Cloud Messaging, and the service account file is **not**
in this repo — you need to bring your own. Grab the service account JSON from your
Firebase project (Project settings → Service accounts → Generate new private key), drop
it in the project root as `firebase-credentials.json`, and you're set:

```
wa_gateway/
├── firebase-credentials.json   ← you add this
├── manage.py
└── ...
```

Prefer a different name or location? Point `FIREBASE_CREDENTIALS_FILE` in your `.env` at
it. The app will refuse to start until the file is there — unless you set `DISABLE_FCM=1`
to run without push notifications (handy for local and CI runs). The file is git-ignored,
so you won't accidentally commit it.

### 3. Media storage (and optional CloudFront)

Uploaded media (course recordings, images, materials) is stored on S3 by default. Any
S3-compatible provider also works — Cloudflare R2, Backblaze B2, DigitalOcean Spaces,
MinIO — by pointing `AWS_S3_ENDPOINT_URL` at the provider's endpoint; no code change
needed.

CloudFront signed URLs are **optional** and AWS-specific. They're enabled only when
`AWS_CLOUDFRONT_KEY_ID` is set, which then also requires a private key file (default
`private_key.pem` at the project root, or override the path with
`AWS_CLOUDFRONT_PRIVATE_KEY_PATH`). Leave `AWS_CLOUDFRONT_KEY_ID` unset and the app runs
without any key file.

## Running locally

```bash
# 1. Create and activate a virtual environment
python -m venv venv
source venv/bin/activate        # on Windows: venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Apply migrations
python manage.py migrate

# 4. Start the server
python manage.py runserver
```

The API is then available at http://127.0.0.1:8000/.

## Running with Docker

The image excludes `.env` and credential files. Supply environment variables at
runtime and mount Firebase or CloudFront credentials as read-only files if enabled.
The database URL must point to a database reachable from the container.

```bash
# Build the image
docker build -t wazobiaacademy/academy .

# Apply committed migrations once, then start the API
docker run --rm --env-file .env wazobiaacademy/academy python manage.py migrate --noinput
docker run --env-file .env -p 8000:7000 wazobiaacademy/academy
```

The API is then available at http://127.0.0.1:8000/. The image does not run
`makemigrations` or connect to a database while building.

> If Firebase is enabled, add
> `-v "$PWD/firebase-credentials.json:/usr/local/app/firebase-credentials.json:ro"`
> to each `docker run` command. For a staging environment without push notifications,
> set `DISABLE_FCM=1` instead.

For the isolated Spencer Labs staging stack, see [STAGING.md](STAGING.md).

## Running the tests

The test suite expects these login variables to be set (they're already in
`.env.example`):

- `LOGIN_EMAIL`
- `LOGIN_PASSWORD`
- `LOGIN_USERNAME`
- `LOGIN_SUPER_EMAIL`
- `LOGIN_SUPER_NAME`

Then run:

```bash
python manage.py test
# or, with coverage:
coverage run --source='.' manage.py test
coverage report
```

## Contributing

- Format your code with `black .` before committing.
- Lint with `flake8` and fix anything it flags.
- If you add a dependency, remember to update the lock file: `pip freeze > requirements.txt`.

### Contributors

<table>
    <tr>
        <td align="center">
            <div>
                <img src="https://avatars.githubusercontent.com/u/80291797?v=4" width="100px;"/>
                <br /><sub><b>Patrick Ikhidero — Senior Software Engineer</b></sub>
            </div>
        </td>
    </tr>
</table>

## 🚀 Deployments

To deploy changes to production, follow the steps below:

### 1. Tag the Commit

Create a Git tag on the commit you want to deploy using the semantic versioning format:

* Format: `v<MAJOR>.<MINOR>.<PATCH>` (e.g., `v1.1.20`)
* The tag **must**:

  * Begin with the lowercase letter `v`
  * Be followed by three numbers separated by dots

```bash
git tag v1.1.20
```

### 2. Push the Tag

Pushing the tag will trigger the deployment workflow:

```bash
git push origin v1.1.20
```

---

## 📌 Versioning Rules

Follow [Semantic Versioning](https://semver.org/) principles:

* `MAJOR` – Breaking changes or incompatible API updates
* `MINOR` – New features that are backward-compatible
* `PATCH` – Bug fixes or small improvements

Examples:

* `v2.0.0` → Major release with breaking changes
* `v1.2.0` → New features added
* `v1.2.3` → Bug fixes and patches

---

## 📝 Updating the Changelog

Before tagging, update the `CHANGELOG.md` with a summary of what has changed in this version. Follow this structure:

```md
## [v1.1.20] - 2025-05-07
### Added
- Feature A
- Feature B

### Fixed
- Bug in module X
```

---

## 🔁 Rollback Instructions

If a deployment fails or causes issues, you can rollback by re-tagging a previous stable version:

```bash
git checkout v1.1.19
git tag v1.1.21  # or an appropriate patch version
git push origin v1.1.21
```

> ⚠️ Avoid reusing old tag names. Always create a new version tag for rollbacks.
