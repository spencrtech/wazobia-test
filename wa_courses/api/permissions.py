from django.http import HttpRequest
from rest_framework import permissions
from rest_framework.exceptions import PermissionDenied


class DenyAllPermission(permissions.BasePermission):
    def has_request_permission(self, view):
        return False

    def has_object_permission(self, request: HttpRequest, view, obj):
        return False


class RetrieveUpdateCourseProgressPermission(permissions.BasePermission):
    def has_object_permission(self, request: HttpRequest, view, obj):
        return request.user == obj.student


class IsAdminOrSuperUser(permissions.BasePermission):
    def has_permission(self, request: HttpRequest, view):
        return request.user.is_admin or request.user.is_superuser


class IsAdminOrSuperUserOrReadOnly(IsAdminOrSuperUser):
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True
        return super().has_permission(request, view)


class StudentPermissionOnly(permissions.BasePermission):
    def has_permission(self, request: HttpRequest, view):
        return request.user.is_student


class StudenObjectPermission(permissions.BasePermission):
    """
    Specifies that it's only the student that made or own the object
    can make changes to the object
    """

    def has_object_permission(self, request: HttpRequest, view, obj):
        return bool(request.user == obj.student)


class UserObjectPermission(permissions.BasePermission):
    """
    Specifies that it's only the user that made or own the object
    can make changes to the object
    """

    def has_object_permission(self, request: HttpRequest, view, obj):
        return bool(request.user == obj.user)


class FeatureLockedPermission(permissions.BasePermission):
    def has_permission(self, request: HttpRequest, view):
        if request.headers.get("locked_permission", "") == "DEEP_LEVEL":
            return True
        raise PermissionDenied("This feature is currently locked, contact the company for more info")


class AdminViewsetPermission(permissions.BasePermission):
    def has_permission(self, request: HttpRequest, view):
        if request.method not in permissions.SAFE_METHODS:
            if request.user.is_anonymous:
                return False
            return request.user.is_admin or request.user.is_superuser or request.user.is_staff
        return True


class RestrictViewObjectDeletionPermission(permissions.BasePermission):
    def has_object_permission(self, request, view, obj):
        if request.method == "DELETE":
            return False
        return True


class RestrictCourseObjectDeletionPermission(permissions.BasePermission):
    """Delete's courses that has no registrations"""

    def has_object_permission(self, request, view, obj):
        if request.method == "DELETE" and obj.student_registrations.exists():
            raise PermissionDenied("You can't delete a course that has registrations")
        return True
