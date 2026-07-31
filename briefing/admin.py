from django.contrib import admin
from .models import BriefingPreference, DeliveryLog, KakaoToken

admin.site.register(BriefingPreference)
admin.site.register(DeliveryLog)
admin.site.register(KakaoToken)
