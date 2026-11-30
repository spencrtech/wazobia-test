from django.db import models
from django.contrib.auth import get_user_model
from .generics import GenericModel

# Create your models here.


class Feed(GenericModel):
    title = models.CharField(max_length=255)
    content = models.TextField()
    image = models.ImageField(upload_to="feeds_images/", null=True)
    author = models.ForeignKey(get_user_model(), on_delete=models.CASCADE, related_name="created_feeds")

    class Meta(GenericModel.Meta):
        abstract = False

    def __str__(self):
        return f"{self.title[:50]}..." if len(self.title) > 50 else self.title

    @property
    def total_likes(self):
        return self.likes.count()

    @property
    def total_comments(self):
        return self.comments.count()


class FeedLike(GenericModel):
    feed = models.ForeignKey(Feed, on_delete=models.CASCADE, related_name="likes")
    liked_by = models.ForeignKey(get_user_model(), on_delete=models.CASCADE, related_name="liked_feeds")

    class Meta(GenericModel.Meta):
        abstract = False
        constraints = [models.UniqueConstraint(name="unique_feed_like", fields=["feed", "liked_by"])]


class FeedComment(GenericModel):
    feed = models.ForeignKey(Feed, on_delete=models.CASCADE, related_name="comments")
    commented_by = models.ForeignKey(get_user_model(), on_delete=models.CASCADE, related_name="feeds_commented_on")
    comment = models.TextField()
    is_comment_reply = models.BooleanField(default=False)
    comment_replied_to = models.ForeignKey("self", on_delete=models.CASCADE, related_name="replies", null=True)

    class Meta(GenericModel.Meta):
        abstract = False

    @property
    def total_replies(self):
        return self.replies.count()

    @property
    def total_likes(self):
        return self.likes.count()

    def clean(self):
        if self.comment_replied_to == self:
            raise ValueError("A comment cannot reply to itself.")
        if self.is_comment_reply and self.comment_replied_to.is_comment_reply:
            raise ValueError("A reply representation can't reply to another reply.")
        return super().clean()


class FeedCommentLike(GenericModel):
    feed_comment = models.ForeignKey(FeedComment, on_delete=models.CASCADE, related_name="likes")
    liked_by = models.ForeignKey(get_user_model(), on_delete=models.CASCADE, related_name="liked_feeds_comments")

    class Meta(GenericModel.Meta):
        abstract = False
        constraints = [models.UniqueConstraint(name="unique_feed_comment_like", fields=["feed_comment", "liked_by"])]


class NewsletterSubscription(GenericModel):
    """Email addresses subscribed to the newsletter."""

    email = models.EmailField(unique=True)

    class Meta(GenericModel.Meta):
        abstract = False

    def __str__(self):
        return self.email
