import sentry_sdk
import os
from sentry_sdk.integrations.django import DjangoIntegration
from .base import *


DEBUG = False
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True

# Fail fast if critical configuration is missing, rather than booting in a broken
# or insecure state. ALLOWED_HOSTS, CSRF_TRUSTED_ORIGINS, CORS_ALLOWED_ORIGINS and
# CORS_ALLOWED_ORIGIN_REGEXES are all read from the environment in base.py — set
# them (comma-separated) to your own API/portal domains.
_REQUIRED_ENV = ("SECRET_KEY", "PAYSTACK_SECRET_KEY", "ALLOWED_HOSTS")
_missing = [name for name in _REQUIRED_ENV if not os.environ.get(name)]
if _missing:
    raise RuntimeError(
        "Missing required production environment variable(s): " + ", ".join(_missing)
    )
if os.environ.get("STAGING") == "1" and not PAYSTACK_SECRET_KEY.startswith("sk_test_"):
    raise RuntimeError("Staging requires a Paystack test secret key")

sentry_sdk.init(
    dsn=os.environ.get("SENTRY_SDK_CONN", ""),
    integrations=[DjangoIntegration()],
    auto_session_tracking=False,
    traces_sample_rate=0.01,
)
