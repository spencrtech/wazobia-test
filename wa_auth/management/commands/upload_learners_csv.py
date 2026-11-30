from django.core.management import BaseCommand


class Command(BaseCommand):
    """Uploads user from a csv"""

    def add_arguments(self, parser):
        parser.add_argument("--filename", type=str, required=True, help="Filename of the file to Upload format (csv).")
        parser.add_argument("--delimiter", type=str, required=False)
        return super().add_arguments(parser)

    def handle(self, *args, **options):

        filenames = options["filename"].split(" ")
        delimiter = options.get("delimiter", ";")
        for filename in filenames:
            self.process_file_to_users(filename, delimiter)

        return super(*args, **options)

    def process_file_to_users(self, filename, delimiter=","):
        import csv
        import secrets
        import pprint
        from datetime import datetime
        from django.contrib.auth import get_user_model

        User = get_user_model()
        all_users = []
        errors = []
        with open(filename, "r") as f:
            dict_readers = csv.DictReader(f, delimiter=delimiter)
            for dict_reader in dict_readers:
                parsed = dict(
                    email=dict_reader["email"],
                    first_name=dict_reader.get("firstname"),
                    last_name=dict_reader.get("lastname"),
                    phone_number=dict_reader.get("metaphonenumber (Phone number)"),
                    gender=dict_reader.get("metagender (Gender )"),
                    country=dict_reader.get("metacountry (Country)"),
                    age_range=dict_reader.get("metaage (Age)"),
                    password=secrets.token_hex(8),
                )
                if created_at := dict_reader.get("created"):
                    parsed["created_at"] = datetime.fromisoformat(created_at)
                try:
                    usr = User.objects.create_user(**parsed)
                    print(self.style.SUCCESS(usr))
                    all_users.append(usr)
                except Exception as e:
                    print(self.style.ERROR(str(e)))
                    errors.append(str(e))
        if errors:
            print(self.style.ERROR(pprint.pformat(errors)))
        print(self.style.SUCCESS(f"Total No. of {len(all_users)} Users Added"))
