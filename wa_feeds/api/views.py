from rest_framework import generics as rest_generics, filters as rest_filters, permissions as rest_permissions, status
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from wa_courses.api.pagination import HandleDefaultPagination, StandardResultsSetPagination
from . import serializers
from .. import models


class CreateFeedAPIView(rest_generics.CreateAPIView):
    serializer_class = serializers.FeedSerializer
    queryset = models.Feed.objects.all()


class ListFeedAPIView(HandleDefaultPagination, rest_generics.ListAPIView):
    serializer_class = serializers.FeedSerializer
    queryset = models.Feed.objects.all()
    filter_backends = [DjangoFilterBackend, rest_filters.SearchFilter]
    search_fields = ["title", "content"]
    pagination_class = StandardResultsSetPagination


class RetrieveUpdateDestroyFeedAPIView(rest_generics.RetrieveUpdateDestroyAPIView):
    serializer_class = serializers.FeedSerializer
    queryset = models.Feed.objects.all()
    lookup_url_kwarg = "feed_id"


class CreateFeedCommentAPIView(rest_generics.CreateAPIView):
    serializer_class = serializers.FeedCommentSerializer
    queryset = models.FeedComment.objects.all()


class ListFeedCommentAPIView(rest_generics.ListAPIView):
    serializer_class = serializers.FeedCommentSerializer
    queryset = models.FeedComment.objects.all()


class RetrieveUpdateDestroyFeedCommentAPIView(rest_generics.RetrieveUpdateDestroyAPIView):
    serializer_class = serializers.FeedCommentSerializer
    queryset = models.FeedComment.objects.all()
    lookup_url_kwarg = "feed_comment_id"


class CreateFeedLikeAPIView(rest_generics.CreateAPIView):
    serializer_class = serializers.FeedLikeSerializer
    queryset = models.FeedLike.objects.all()


class ListFeedLikeAPIView(rest_generics.ListAPIView):
    serializer_class = serializers.FeedLikeSerializer
    queryset = models.FeedLike.objects.all()


class DestroyFeedLikeAPIView(rest_generics.DestroyAPIView):
    serializer_class = serializers.FeedLikeSerializer
    queryset = models.FeedLike.objects.all()
    lookup_url_kwarg = "feed_like_id"


class NewsletterSubscribeAPIView(rest_generics.CreateAPIView):
    """Subscribe an email to the newsletter. Idempotent on a duplicate email."""

    serializer_class = serializers.NewsletterSubscriptionSerializer
    queryset = models.NewsletterSubscription.objects.all()
    permission_classes = (rest_permissions.AllowAny,)

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"]
        obj, created = models.NewsletterSubscription.objects.get_or_create(email=email)
        data = self.get_serializer(obj).data
        if created:
            return Response(
                {"message": "Subscribed", "data": data}, status=status.HTTP_201_CREATED
            )
        return Response(
            {"message": "You are already subscribed", "data": data}, status=status.HTTP_200_OK
        )
