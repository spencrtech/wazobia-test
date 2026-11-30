import random
from django.core.management.base import BaseCommand
from wa_feeds.factories import FeedFactory, FeedLikeFactory, FeedCommentFactory
from django.contrib.auth import get_user_model
from gen_faker import SuperUserFactory as UserFactory

User = get_user_model()


class Command(BaseCommand):
    help = "Generate sample Feed data"

    def add_arguments(self, parser):
        parser.add_argument("--feeds", type=int, default=1000, help="Number of feeds to generate")
        parser.add_argument("--likes", type=int, default=200, help="Number of likes to generate")
        parser.add_argument("--comments", type=int, default=100, help="Number of comments to generate")

    def handle(self, *args, **options):
        feeds = options["feeds"]
        likes = options["likes"]
        comments = options["comments"]

        # Ensure some users exist
        if not User.objects.exists():
            self.stdout.write(self.style.WARNING("No users found! Creating sample users."))
            for _ in range(5):
                UserFactory()

        users = list(User.objects.all())

        self.stdout.write(f"Generating {feeds} feeds...")
        feed_instances = FeedFactory.create_batch(size=feeds, author=random.choice(users))

        self.stdout.write(f"Generating {likes} likes...")
        for _ in range(likes):
            FeedLikeFactory(feed=random.choice(feed_instances), liked_by=random.choice(users))

        self.stdout.write(f"Generating {comments} comments...")
        for _ in range(comments):
            FeedCommentFactory(feed=random.choice(feed_instances), commented_by=random.choice(users))

        self.stdout.write(self.style.SUCCESS("Data generation complete!"))
