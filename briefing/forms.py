from django import forms
from .models import BriefingPreference


class BriefingPreferenceForm(forms.ModelForm):
    class Meta:
        model = BriefingPreference
        fields = ["enabled", "keywords", "rss_urls", "max_items", "send_hour", "send_minute"]
        widgets = {
            "keywords": forms.Textarea(
                attrs={"rows": 2, "placeholder": "AI, 인공지능, 개발, 문화, 예술, 사회, 정치, 경제, 과학"}
            ),
            "rss_urls": forms.Textarea(attrs={"rows": 7}),
            "max_items": forms.NumberInput(attrs={"min": 1, "max": 10}),
            "send_hour": forms.NumberInput(attrs={"min": 0, "max": 23}),
            "send_minute": forms.NumberInput(attrs={"min": 0, "max": 59}),
        }

    def clean_max_items(self):
        value = self.cleaned_data["max_items"]
        if not 1 <= value <= 10:
            raise forms.ValidationError("1~10개 사이로 설정하세요.")
        return value

    def clean_send_hour(self):
        value = self.cleaned_data["send_hour"]
        if not 0 <= value <= 23:
            raise forms.ValidationError("0~23 사이로 설정하세요.")
        return value

    def clean_send_minute(self):
        value = self.cleaned_data["send_minute"]
        if not 0 <= value <= 59:
            raise forms.ValidationError("0~59 사이로 설정하세요.")
        return value
