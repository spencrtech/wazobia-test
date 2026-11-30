from rest_framework.permissions import BasePermission  # noqa
from wa_courses.api.permissions import IsAdminOrSuperUser, IsAdminOrSuperUserOrReadOnly  # noqa

MODIFY_METHODS = ["PATCH", "PUT"]


class IsUserPermission(BasePermission):
    def has_object_permission(self, request, view, obj):
        if request.method in MODIFY_METHODS:
            return request.user.pk == obj.pk
        return True
