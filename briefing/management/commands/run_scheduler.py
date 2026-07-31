import time

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone

from briefing.models import BriefingPreference
from briefing.services.briefing import send_briefing


class Command(BaseCommand):
    help = "설정 시각을 확인해 하루 한 번 브리핑을 발송하는 단일 프로세스 스케줄러입니다."

    def add_arguments(self, parser):
        parser.add_argument("--interval", type=int, default=30, help="확인 주기(초), 기본 30")
        parser.add_argument("--once", action="store_true", help="한 번만 확인하고 종료")

    def handle(self, *args, **options):
        interval = max(10, options["interval"])
        self.stdout.write(self.style.SUCCESS("뉴스 브리핑 스케줄러 시작 (Asia/Seoul)"))
        while True:
            now = timezone.localtime()
            prefs = BriefingPreference.objects.select_related("user").filter(
                enabled=True,
                user__is_active=True,
            )
            now_minutes = now.hour * 60 + now.minute
            for pref in prefs:
                scheduled_minutes = pref.send_hour * 60 + pref.send_minute
                if now_minutes < scheduled_minutes or pref.last_sent_on == now.date():
                    continue
                success, detail, _ = send_briefing(pref.user, force=False)
                self.stdout.write(f"[{now:%Y-%m-%d %H:%M:%S}] {pref.user.username}: {detail}")
            if options["once"]:
                break
            time.sleep(interval)
