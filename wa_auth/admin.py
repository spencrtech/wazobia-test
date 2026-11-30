from django.contrib import admin
from django.utils import timezone

from wa_auth.models import CustomUser, VerificationCode, Certificate, Badge, UserToken


class CustomUserAdmin(admin.ModelAdmin):
    search_fields = ["email", "username", "first_name", "last_name"]
    list_display = [
        *admin.ModelAdmin.list_display,
        "id",
        "first_name",
        "last_name",
        "username",
        "date_of_birth",
    ]


@admin.register(UserToken)
class UserTokenAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "purpose",
        "is_cancelled",
        "is_expired_display",
        "created_at",
        "expires_at",
    )

    list_filter = (
        "purpose",
        "is_cancelled",
        ("expires_at", admin.DateFieldListFilter),
        ("created_at", admin.DateFieldListFilter),
    )

    search_fields = (
        "user__email",
        "user__first_name",
        "user__last_name",
        "token",
    )

    readonly_fields = (
        "created_at",
        "cancelled_at",
        "is_cancelled",
        "token",
    )

    ordering = ("-created_at",)

    # Admin actions available from list page
    actions = ["cancel_tokens", "cleanup_expired"]

    def is_expired_display(self, obj):
        if obj.expires_at is None:
            return False
        return timezone.now() > obj.expires_at

    is_expired_display.boolean = True
    is_expired_display.short_description = "Expired?"

    def cancel_tokens(self, request, queryset):
        count = 0
        for token in queryset:
            if not token.is_cancelled:
                token.cancel()
                count += 1
        self.message_user(request, f"{count} token(s) cancelled successfully.")

    cancel_tokens.short_description = "Cancel selected tokens"

    def cleanup_expired(self, request, queryset):
        # Clean only expired items from the queryset, not the whole table
        expired = queryset.filter(
            expires_at__isnull=False, expires_at__lte=timezone.now()
        )
        count = expired.count()
        expired.delete()
        self.message_user(request, f"Deleted {count} expired token(s).")

    cleanup_expired.short_description = "Delete expired tokens"


admin.site.register(CustomUser, CustomUserAdmin)
admin.site.register(VerificationCode)
admin.site.register(Certificate)
admin.site.register(Badge)
