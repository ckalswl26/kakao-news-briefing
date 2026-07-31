from __future__ import annotations

from datetime import timedelta

from django.conf import settings
from django.utils import timezone

from briefing.models import BriefingPreference, DailyBriefing, DeliveryLog, KakaoToken
from .kakao import KakaoError, send_text_to_me
from .news import fetch_news


def send_briefing(user, force: bool = False) -> tuple[bool, str, int]:
    pref, _ = BriefingPreference.objects.get_or_create(user=user)
    today = timezone.localdate()
    if not force and pref.last_sent_on == today:
        detail = "오늘 이미 발송했습니다."
        DeliveryLog.objects.create(user=user, status="skipped", detail=detail)
        return False, detail, 0
    if not pref.enabled and not force:
        detail = "브리핑이 비활성화되어 있습니다."
        DeliveryLog.objects.create(user=user, status="skipped", detail=detail)
        return False, detail, 0

    try:
        token = KakaoToken.objects.get(user=user)
    except KakaoToken.DoesNotExist:
        detail = "카카오 계정 연결이 필요합니다."
        DeliveryLog.objects.create(user=user, status="failed", detail=detail)
        return False, detail, 0

    items = fetch_news(
        pref.rss_url_list(),
        pref.keyword_list(),
        pref.max_items,
        published_on=today,
    )
    if not items:
        items = fetch_news(
            pref.rss_url_list(),
            pref.keyword_list(),
            pref.max_items,
            published_after=timezone.now() - timedelta(hours=24),
        )
    if not items:
        detail = "오늘 및 최근 24시간 기사 중 관심 키워드와 일치하는 기사를 찾지 못했습니다."
        DeliveryLog.objects.create(user=user, status="skipped", detail=detail)
        return False, detail, 0

    try:
        briefing = DailyBriefing.objects.create(
            user=user,
            briefing_date=today,
            items=[
                {
                    "title": item.title,
                    "summary": item.summary,
                    "link": item.link,
                    "source": item.source,
                }
                for item in items
            ],
        )
        briefing_url = f"{settings.PUBLIC_BASE_URL}/briefing/{briefing.public_id}/"
        message = (
            f"📰 {today:%m월 %d일} 오늘의 뉴스 브리핑\n"
            f"관심 키워드로 고른 오늘 기사 {len(items)}건을 정리했어요.\n"
            "아래 버튼에서 요약과 원문 링크를 한 번에 확인하세요."
        )
        send_text_to_me(token, message, briefing_url, "뉴스 보기")
    except KakaoError as exc:
        detail = str(exc)
        DeliveryLog.objects.create(user=user, status="failed", detail=detail)
        return False, detail, 0

    pref.last_sent_on = today
    pref.save(update_fields=["last_sent_on", "updated_at"])
    detail = f"오늘 뉴스 {len(items)}건을 카카오톡 한 메시지로 보냈습니다."
    DeliveryLog.objects.create(user=user, status="success", item_count=len(items), detail=detail)
    return True, detail, len(items)
