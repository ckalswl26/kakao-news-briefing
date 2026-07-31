from django.conf import settings
from django.db import models
import uuid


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


class KakaoToken(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    kakao_user_id = models.CharField(max_length=64, blank=True)
    access_token = models.TextField()
    refresh_token = models.TextField()
    access_expires_at = models.DateTimeField()
    refresh_expires_at = models.DateTimeField(null=True, blank=True)
    scope = models.CharField(max_length=255, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return f"Kakao token: {self.user}"


class BriefingPreference(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    enabled = models.BooleanField(default=True)
    keywords = models.TextField(default=DEFAULT_KEYWORDS)
    rss_urls = models.TextField(default=DEFAULT_RSS)
    max_items = models.PositiveSmallIntegerField(default=10)
    send_hour = models.PositiveSmallIntegerField(default=8)
    send_minute = models.PositiveSmallIntegerField(default=0)
    last_sent_on = models.DateField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    def keyword_list(self) -> list[str]:
        return [x.strip() for x in self.keywords.replace("\n", ",").split(",") if x.strip()]

    def rss_url_list(self) -> list[str]:
        return [x.strip() for x in self.rss_urls.splitlines() if x.strip()]

    def __str__(self) -> str:
        return f"Briefing preference: {self.user}"


class DeliveryLog(models.Model):
    STATUS_CHOICES = [("success", "성공"), ("failed", "실패"), ("skipped", "건너뜀")]
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=16, choices=STATUS_CHOICES)
    item_count = models.PositiveSmallIntegerField(default=0)
    detail = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.created_at:%Y-%m-%d %H:%M} {self.status}"


class DailyBriefing(models.Model):
    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    briefing_date = models.DateField()
    items = models.JSONField(default=list)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-briefing_date", "-created_at"]

    def __str__(self) -> str:
        return f"{self.briefing_date} daily briefing"
