import random
import factory
from django.contrib.auth import get_user_model
from wa_feeds.models import Feed, FeedLike, FeedComment
from gen_faker import SuperUserFactory as UserFactory

User = get_user_model()

img_str = ["lizard-8796682_qnxxon", "trees-9120346_wjkfqu", "autumn-7554430_h2ndoy", "leaves-6729056_lasl25"]


class FeedFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Feed

    title = factory.Faker("sentence", nb_words=6)
    content = factory.Faker("paragraph", nb_sentences=30)
    image = factory.LazyAttribute(lambda _: f"modules_content/{random.choice(img_str)}.jpg")
    author = factory.SubFactory(UserFactory)  # Assuming User is used as author


class FeedLikeFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = FeedLike

    feed = factory.SubFactory(FeedFactory)
    liked_by = factory.SubFactory(UserFactory)


class FeedCommentFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = FeedComment

    feed = factory.SubFactory(FeedFactory)
    commented_by = factory.SubFactory(UserFactory)
    comment = factory.Faker("paragraph", nb_sentences=2)
    is_comment_reply = False
    comment_replied_to = None
