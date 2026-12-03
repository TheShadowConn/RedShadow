from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('engagements', '0007_engagementscenario'),
    ]

    operations = [
        migrations.AddField(
            model_name='engagement',
            name='agreement_date',
            field=models.DateField(blank=True, null=True),
        ),
    ]
