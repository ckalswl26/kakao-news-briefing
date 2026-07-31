from django.db import migrations, models


DEFAULT_KEYWORDS = "AI, 인공지능, 개발, 문화, 예술, 사회, 정치, 경제, 과학"
DEFAULT_RSS = "\n".join(
    [
        "https://news.sbs.co.kr/news/newsflashRssFeed.do?plink=RSSREADER",
        "https://www.mk.co.kr/rss/40300001/",
        "https://news.google.com/rss/search?q=site%3Achosun.com&hl=ko&gl=KR&ceid=KR%3Ako",
        "https://news.google.com/rss/search?q=site%3Ahani.co.kr&hl=ko&gl=KR&ceid=KR%3Ako",
        "https://news.google.com/rss/search?q=site%3Ajoongang.co.kr&hl=ko&gl=KR&ceid=KR%3Ako",
    ]
)


def update_existing_defaults(apps, schema_editor):
    preference = apps.get_model("briefing", "BriefingPreference")
    preference.objects.all().update(keywords=DEFAULT_KEYWORDS, rss_urls=DEFAULT_RSS)


class Migration(migrations.Migration):
    dependencies = [("briefing", "0001_initial")]

    operations = [
        migrations.AlterField(
            model_name="briefingpreference",
            name="keywords",
            field=models.TextField(default=DEFAULT_KEYWORDS),
        ),
        migrations.AlterField(
            model_name="briefingpreference",
            name="rss_urls",
            field=models.TextField(default=DEFAULT_RSS),
        ),
        migrations.RunPython(update_existing_defaults, migrations.RunPython.noop),
    ]
