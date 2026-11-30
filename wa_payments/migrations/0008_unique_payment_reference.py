from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("wa_payments", "0007_alter_payment_reference"),
    ]

    operations = [
        migrations.AddConstraint(
            model_name="payment",
            constraint=models.UniqueConstraint(
                fields=("reference",),
                condition=~models.Q(reference=""),
                name="unique_nonempty_payment_reference",
            ),
        ),
    ]
