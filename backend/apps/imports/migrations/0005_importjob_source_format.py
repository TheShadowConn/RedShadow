from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('imports', '0004_import_gaps'),
    ]

    operations = [
        migrations.AddField(
            model_name='importjob',
            name='source_format',
            field=models.CharField(
                blank=True,
                choices=[
                    ('csv', 'CSV'), ('nessus', 'Nessus'), ('burp', 'Burp Suite'), ('nmap', 'Nmap'),
                    ('zap', 'OWASP ZAP'), ('nuclei', 'Nuclei'),
                ],
                max_length=8,
            ),
        ),
    ]
