from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from briefing.services.briefing import send_briefing


class Command(BaseCommand):
    help = "활성 사용자의 뉴스 브리핑을 즉시 발송합니다."

    def add_arguments(self, parser):
        parser.add_argument("--username", help="특정 Django 사용자만 발송")
        parser.add_argument("--force", action="store_true", help="오늘 발송 여부와 enabled 설정을 무시")

    def handle(self, *args, **options):
        users = get_user_model().objects.filter(is_active=True)
        if options.get("username"):
            users = users.filter(username=options["username"])
        for user in users:
            success, detail, count = send_briefing(user, force=options["force"])
            style = self.style.SUCCESS if success else self.style.WARNING
            self.stdout.write(style(f"{user.username}: {detail} ({count}건)"))
