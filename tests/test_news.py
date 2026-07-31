from datetime import date, datetime, timezone
from unittest.mock import patch

from django.test import SimpleTestCase

from briefing.models import DEFAULT_KEYWORDS, DEFAULT_RSS
from briefing.services.news import fetch_news


class NewsDefaultsTests(SimpleTestCase):
    def test_requested_keywords_are_defaults(self):
        self.assertEqual(
            [keyword.strip() for keyword in DEFAULT_KEYWORDS.split(",")],
            ["AI", "인공지능", "개발", "문화", "예술", "사회", "정치", "경제", "과학"],
        )

    def test_requested_publishers_are_defaults(self):
        for domain in (
            "news.sbs.co.kr",
            "mk.co.kr",
            "chosun.com",
            "hani.co.kr",
            "joongang.co.kr",
        ):
            self.assertIn(domain, DEFAULT_RSS)

    @patch("briefing.services.news.feedparser.parse")
    def test_only_articles_from_requested_date_are_selected(self, parse):
        parse.return_value.entries = [
            {
                "title": "오늘의 AI 개발 뉴스",
                "summary": "인공지능 개발 관련 오늘 기사입니다.",
                "link": "https://example.com/today",
                "published": "Fri, 31 Jul 2026 01:00:00 +0900",
            },
            {
                "title": "어제의 AI 개발 뉴스",
                "summary": "인공지능 개발 관련 어제 기사입니다.",
                "link": "https://example.com/yesterday",
                "published": "Thu, 30 Jul 2026 01:00:00 +0900",
            },
        ]

        items = fetch_news(
            ["https://example.com/rss"],
            ["AI"],
            published_on=date(2026, 7, 31),
        )

        self.assertEqual([item.link for item in items], ["https://example.com/today"])

    @patch("briefing.services.news.feedparser.parse")
    def test_recent_24_hour_fallback_excludes_older_articles(self, parse):
        parse.return_value.entries = [
            {
                "title": "최근 AI 뉴스",
                "summary": "최근 인공지능 기사입니다.",
                "link": "https://example.com/recent",
                "published": "Thu, 30 Jul 2026 23:00:00 +0000",
            },
            {
                "title": "오래된 AI 뉴스",
                "summary": "오래된 인공지능 기사입니다.",
                "link": "https://example.com/old",
                "published": "Wed, 29 Jul 2026 23:00:00 +0000",
            },
        ]

        items = fetch_news(
            ["https://example.com/rss"],
            ["AI"],
            published_after=datetime(2026, 7, 30, 12, 0, tzinfo=timezone.utc),
        )

        self.assertEqual([item.link for item in items], ["https://example.com/recent"])
