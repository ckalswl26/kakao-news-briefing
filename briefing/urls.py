from django.urls import path
from . import views

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("kakao/connect/", views.kakao_connect, name="kakao_connect"),
    path("kakao/callback/", views.kakao_callback, name="kakao_callback"),
    path("send-test/", views.send_test, name="send_test"),
    path("send-now/", views.send_now, name="send_now"),
    path("briefing/<uuid:public_id>/", views.daily_briefing, name="daily_briefing"),
    path("api/cron/daily/", views.cron_daily_briefing, name="cron_daily_briefing"),
    path("api/bootstrap/", views.bootstrap, name="bootstrap"),
    path("out/", views.outbound, name="outbound"),
]
