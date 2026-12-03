from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('engagements', '0009_checklist'),
    ]

    operations = [
        migrations.AddField(
            model_name='engagementcost',
            name='scenarios',
            field=models.ManyToManyField(blank=True, related_name='costs', to='engagements.engagementscenario'),
        ),
    ]
