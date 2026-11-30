from django.utils import timezone

from django.contrib.auth.models import AnonymousUser


class AuthenticatedUserMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):

        user_before = request.user  # noqa

        response = self.get_response(request)
        user_after = request.user

        if request.method != "DELETE":
            if user_after.is_authenticated and not isinstance(user_after, AnonymousUser):
                user_after.last_seen = timezone.now()
                user_after.save()

        return response
