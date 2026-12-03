import django.db.models.deletion
import uuid
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0002_asset_identifiers'),
        ('engagements', '0008_agreement_date'),
    ]

    operations = [
        migrations.CreateModel(
            name='EngagementChecklistItem',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('title', models.CharField(max_length=300)),
                ('due_date', models.DateField(blank=True, null=True)),
                ('done', models.BooleanField(default=False)),
                ('created_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='+', to='accounts.user')),
                ('engagement', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='checklist_items', to='engagements.engagement')),
            ],
            options={
                'ordering': ['done', models.OrderBy(models.F('due_date'), nulls_last=True), 'created_at'],
            },
        ),
    ]
