from __future__ import annotations

import json
from datetime import timedelta
from urllib.parse import urlencode

import requests
from django.conf import settings
from django.utils import timezone

from briefing.models import KakaoToken

AUTHORIZE_URL = "https://kauth.kakao.com/oauth/authorize"
TOKEN_URL = "https://kauth.kakao.com/oauth/token"
USER_ME_URL = "https://kapi.kakao.com/v2/user/me"
MEMO_SEND_URL = "https://kapi.kakao.com/v2/api/talk/memo/default/send"


class KakaoError(RuntimeError):
    pass


def build_authorize_url(state: str) -> str:
    if not settings.KAKAO_REST_API_KEY:
        raise KakaoError("KAKAO_REST_API_KEY가 설정되지 않았습니다.")
    query = urlencode(
        {
            "client_id": settings.KAKAO_REST_API_KEY,
            "redirect_uri": settings.KAKAO_REDIRECT_URI,
            "response_type": "code",
            "scope": "talk_message",
            "state": state,
        }
    )
    return f"{AUTHORIZE_URL}?{query}"


def exchange_code(user, code: str) -> KakaoToken:
    data = {
        "grant_type": "authorization_code",
        "client_id": settings.KAKAO_REST_API_KEY,
        "redirect_uri": settings.KAKAO_REDIRECT_URI,
        "code": code,
    }
    if settings.KAKAO_CLIENT_SECRET:
        data["client_secret"] = settings.KAKAO_CLIENT_SECRET
    response = requests.post(TOKEN_URL, data=data, timeout=15)
    if not response.ok:
        raise KakaoError(f"카카오 토큰 발급 실패: {response.status_code} {response.text}")
    payload = response.json()

    access_token = payload["access_token"]
    profile = requests.get(USER_ME_URL, headers={"Authorization": f"Bearer {access_token}"}, timeout=15)
    kakao_user_id = str(profile.json().get("id", "")) if profile.ok else ""
    now = timezone.now()
    token, _ = KakaoToken.objects.update_or_create(
        user=user,
        defaults={
            "kakao_user_id": kakao_user_id,
            "access_token": access_token,
            "refresh_token": payload["refresh_token"],
            "access_expires_at": now + timedelta(seconds=payload.get("expires_in", 0)),
            "refresh_expires_at": now + timedelta(seconds=payload.get("refresh_token_expires_in", 0)),
            "scope": payload.get("scope", ""),
        },
    )
    return token


def ensure_access_token(token: KakaoToken) -> str:
    if token.access_expires_at > timezone.now() + timedelta(minutes=5):
        return token.access_token

    data = {
        "grant_type": "refresh_token",
        "client_id": settings.KAKAO_REST_API_KEY,
        "refresh_token": token.refresh_token,
    }
    if settings.KAKAO_CLIENT_SECRET:
        data["client_secret"] = settings.KAKAO_CLIENT_SECRET
    response = requests.post(TOKEN_URL, data=data, timeout=15)
    if not response.ok:
        raise KakaoError(f"카카오 토큰 갱신 실패: {response.status_code} {response.text}")
    payload = response.json()
    now = timezone.now()
    token.access_token = payload["access_token"]
    token.access_expires_at = now + timedelta(seconds=payload.get("expires_in", 0))
    if payload.get("refresh_token"):
        token.refresh_token = payload["refresh_token"]
        token.refresh_expires_at = now + timedelta(seconds=payload.get("refresh_token_expires_in", 0))
    token.save()
    return token.access_token


def send_text_to_me(token: KakaoToken, text: str, link: str, button_title: str = "원문 보기") -> None:
    access_token = ensure_access_token(token)
    template_object = {
        "object_type": "text",
        "text": text[:200],
        "link": {"web_url": link, "mobile_web_url": link},
        "button_title": button_title[:8],
    }
    response = requests.post(
        MEMO_SEND_URL,
        headers={"Authorization": f"Bearer {access_token}"},
        data={"template_object": json.dumps(template_object, ensure_ascii=False)},
        timeout=15,
    )
    if not response.ok:
        raise KakaoError(f"카카오 메시지 발송 실패: {response.status_code} {response.text}")
    payload = response.json()
    if payload.get("result_code") != 0:
        raise KakaoError(f"카카오 메시지 발송 실패: {payload}")
