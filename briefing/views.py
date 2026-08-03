import json
import secrets
import hmac

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.core.management import call_command
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from urllib.parse import urlparse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from .forms import BriefingPreferenceForm
from .models import BriefingPreference, DailyBriefing, DeliveryLog, KakaoToken
from .services.briefing import send_briefing
from .services.kakao import KakaoError, build_authorize_url, exchange_code, send_text_to_me


@login_required
def dashboard(request: HttpRequest) -> HttpResponse:
    pref, _ = BriefingPreference.objects.get_or_create(user=request.user)
    form = BriefingPreferenceForm(request.POST or None, instance=pref)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "브리핑 설정을 저장했습니다.")
        return redirect("dashboard")
    context = {
        "form": form,
        "kakao_connected": KakaoToken.objects.filter(user=request.user).exists(),
        "logs": DeliveryLog.objects.filter(user=request.user)[:10],
    }
    return render(request, "briefing/dashboard.html", context)


@login_required
def kakao_connect(request: HttpRequest) -> HttpResponse:
    state = secrets.token_urlsafe(24)
    request.session["kakao_oauth_state"] = state
    try:
        return redirect(build_authorize_url(state))
    except KakaoError as exc:
        messages.error(request, str(exc))
        return redirect("dashboard")


@login_required
def kakao_callback(request: HttpRequest) -> HttpResponse:
    if request.GET.get("state") != request.session.pop("kakao_oauth_state", None):
        messages.error(request, "카카오 로그인 상태값이 올바르지 않습니다.")
        return redirect("dashboard")
    if request.GET.get("error"):
        messages.error(request, f"카카오 연결이 취소됐습니다: {request.GET.get('error_description', '')}")
        return redirect("dashboard")
    code = request.GET.get("code")
    if not code:
        messages.error(request, "카카오 인증 코드를 받지 못했습니다.")
        return redirect("dashboard")
    try:
        exchange_code(request.user, code)
        messages.success(request, "카카오 나에게 보내기 연결이 완료됐습니다.")
    except KakaoError as exc:
        messages.error(request, str(exc))
    return redirect("dashboard")


@login_required
@require_POST
def send_test(request: HttpRequest) -> HttpResponse:
    try:
        token = KakaoToken.objects.get(user=request.user)
        send_text_to_me(token, "✅ 카카오 뉴스 브리핑 연결 테스트에 성공했습니다.", request.build_absolute_uri("/"), "설정 보기")
        messages.success(request, "테스트 메시지를 보냈습니다. 카카오톡 나와의 채팅을 확인하세요.")
    except KakaoToken.DoesNotExist:
        messages.error(request, "먼저 카카오 계정을 연결하세요.")
    except KakaoError as exc:
        messages.error(request, str(exc))
    return redirect("dashboard")


@login_required
@require_POST
def send_now(request: HttpRequest) -> HttpResponse:
    _, detail, _ = send_briefing(request.user, force=True)
    messages.info(request, detail)
    return redirect("dashboard")


def outbound(request: HttpRequest) -> HttpResponse:
    target = request.GET.get("url", "")
    parsed = urlparse(target)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        return HttpResponse("올바르지 않은 원문 주소입니다.", status=400)
    return redirect(target)


def daily_briefing(request: HttpRequest, public_id) -> HttpResponse:
    briefing = get_object_or_404(DailyBriefing, public_id=public_id)
    return render(request, "briefing/daily_briefing.html", {"briefing": briefing})


def cron_daily_briefing(request: HttpRequest) -> JsonResponse:
    expected = f"Bearer {settings.CRON_SECRET}"
    provided = request.headers.get("Authorization", "")
    if not settings.CRON_SECRET or not hmac.compare_digest(provided, expected):
        return JsonResponse({"ok": False, "error": "unauthorized"}, status=401)

    results = []
    preferences = BriefingPreference.objects.select_related("user").filter(
        enabled=True,
        user__is_active=True,
    )
    for preference in preferences:
        success, detail, count = send_briefing(preference.user, force=False)
        results.append(
            {
                "user": preference.user.username,
                "success": success,
                "detail": detail,
                "count": count,
            }
        )
    return JsonResponse({"ok": True, "results": results})


@csrf_exempt
@require_POST
def bootstrap(request: HttpRequest) -> JsonResponse:
    """DB 포트가 막힌 네트워크에서 배포 DB를 초기화하기 위한 1회성 엔드포인트."""
    secret = settings.CRON_SECRET.strip()
    expected = f"Bearer {secret}"
    provided = request.headers.get("Authorization", "").strip()
    if not secret or not hmac.compare_digest(provided, expected):
        return JsonResponse({"ok": False, "error": "unauthorized"}, status=401)

    call_command("migrate", interactive=False, verbosity=0)

    User = get_user_model()
    superuser_created = False
    if not User.objects.exists():
        body = json.loads(request.body or "{}")
        username = body.get("username")
        password = body.get("password")
        if username and password:
            User.objects.create_superuser(username=username, password=password)
            superuser_created = True

    return JsonResponse({"ok": True, "migrated": True, "superuser_created": superuser_created})
