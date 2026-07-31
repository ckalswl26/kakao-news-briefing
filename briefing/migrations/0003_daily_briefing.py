import uuid

from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


def set_ten_items(apps, schema_editor):
    preference = apps.get_model("briefing", "BriefingPreference")
    preference.objects.all().update(max_items=10)


class Migration(migrations.Migration):
    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("briefing", "0002_news_sources_and_keywords"),
    ]

    operations = [
        migrations.CreateModel(
            name="DailyBriefing",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("public_id", models.UUIDField(default=uuid.uuid4, editable=False, unique=True)),
                ("briefing_date", models.DateField()),
                ("items", models.JSONField(default=list)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                (
                    "user",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={"ordering": ["-briefing_date", "-created_at"]},
        ),
        migrations.AlterField(
            model_name="briefingpreference",
            name="max_items",
            field=models.PositiveSmallIntegerField(default=10),
        ),
        migrations.RunPython(set_ten_items, migrations.RunPython.noop),
    ]
