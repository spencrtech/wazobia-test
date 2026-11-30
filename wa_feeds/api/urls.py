from django.urls import path
from . import views

urlpatterns = [
    path("feed/<int:feed_id>/", views.RetrieveUpdateDestroyFeedAPIView.as_view(), name="feeds_update_retrieve_destroy"),
    path("list-feed", views.ListFeedAPIView.as_view(), name="feed_list"),
    path("create-feed", views.CreateFeedAPIView.as_view(), name="feed_create"),
    path(
        "feed-like/<int:feed_like_id>/",
        views.DestroyFeedLikeAPIView.as_view(),
        name="feed_destroy",
    ),
    path("list-feed-likes/", views.ListFeedLikeAPIView.as_view(), name="feed_likes_list"),
    path("create-feed-like/", views.CreateFeedLikeAPIView.as_view(), name="feed_like_create"),
    path(
        "feed-comment/<feed_comment_id>/",
        views.RetrieveUpdateDestroyFeedCommentAPIView.as_view(),
        name="feed_comment_retrieve_update_destroy",
    ),
    path("create-feed-comment/", views.CreateFeedCommentAPIView.as_view(), name="feed_comment_create"),
    path("list-feed-comment/<feed_id>/", views.ListFeedCommentAPIView.as_view(), name="feed_comments_lists"),
    path("newsletter-subscribe/", views.NewsletterSubscribeAPIView.as_view(), name="newsletter_subscribe"),
]
