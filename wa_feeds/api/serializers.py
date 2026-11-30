from django.contrib.auth import get_user_model
from rest_framework import serializers
from .. import models as feeds_models


class AuthorSerializer(serializers.ModelSerializer):
    class Meta:
        model = get_user_model()
        fields = ["id", "last_name", "first_name", "profile_photo", "last_seen", "last_login"]


class FeedLikeSerializer(serializers.ModelSerializer):
    class Meta:
        fields = "__all__"
        model = feeds_models.FeedLike

    def validate(self, attrs):
        feed = attrs.get("feed")
        liked_by = attrs.get("liked_by")
        if feed and liked_by:
            model_instances = self.Meta.model.objects.filter(feed=feed, liked_by=liked_by)
            if model_instances.exists():
                raise serializers.ValidationError("You can't like a feed more than once, unlike it instead")
        return attrs


class SubFeedLikeSerializer(serializers.ModelSerializer):
    liked_by = AuthorSerializer(read_only=True)

    class Meta:
        fields = "__all__"
        model = feeds_models.FeedLike


class FeedCommentSerializer(serializers.ModelSerializer):
    total_likes = serializers.IntegerField(read_only=True)
    total_replies = serializers.IntegerField(read_only=True)

    class Meta:
        fields = ["total_likes", "total_replies", "created_at", "updated_at", "commented_by", "comment", "feed", "id"]
        model = feeds_models.FeedComment

    def validate(self, attrs):
        feed_comment = attrs.get("feed_comment")
        liked_by = attrs.get("liked_by")
        if feed_comment and liked_by:
            model_instances = self.Meta.model.objects.filter(feed_comment=feed_comment, liked_by=liked_by)
            if model_instances.exists():
                raise serializers.ValidationError("You can't like a feed comment more than once, unlike it instead")
        return attrs


class SubFeedCommentSerializer(serializers.ModelSerializer):
    total_likes = serializers.IntegerField(read_only=True)
    total_replies = serializers.IntegerField(read_only=True)
    commented_by = AuthorSerializer()

    class Meta:
        fields = ["total_likes", "total_replies", "created_at", "updated_at", "commented_by", "comment", "feed", "id"]
        model = feeds_models.FeedComment


class FeedSerializer(serializers.ModelSerializer):
    total_likes = serializers.IntegerField(read_only=True)
    total_comments = serializers.IntegerField(read_only=True)
    comments = SubFeedCommentSerializer(read_only=True, many=True)
    likes = SubFeedLikeSerializer(many=True, read_only=True)

    class Meta:
        fields = "__all__"
        model = feeds_models.Feed


class NewsletterSubscriptionSerializer(serializers.ModelSerializer):
    # No UniqueValidator: duplicate subscriptions are handled idempotently in
    # the view (get_or_create) rather than raising a validation error.
    email = serializers.EmailField(validators=[])

    class Meta:
        model = feeds_models.NewsletterSubscription
        fields = ["id", "email", "created_at"]
        read_only_fields = ["id", "created_at"]
