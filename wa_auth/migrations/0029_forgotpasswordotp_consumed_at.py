from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("wa_auth", "0028_usertoken"),
    ]

    operations = [
        migrations.AddField(
            model_name="forgotpasswordotp",
            name="consumed_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
    ]
