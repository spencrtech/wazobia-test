from django.contrib import admin
from . import models

# Register your models here


@admin.register(models.Feed)
class FeedAdmin(admin.ModelAdmin):
    search_fields = ["title", "content"]
    list_display = ["title", "author_name", "image", "total_likes", "total_comments"]

    @admin.display(description="Name")
    def author_name(self, obj):
        return f"{obj.author.first_name} {obj.author.last_name}".title()


admin.site.register(models.FeedComment)
admin.site.register(models.FeedLike)
admin.site.register(models.FeedCommentLike)
