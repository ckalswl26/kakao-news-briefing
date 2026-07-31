from django.test import SimpleTestCase, override_settings
from django.urls import reverse


class CronSecurityTests(SimpleTestCase):
    @override_settings(CRON_SECRET="test-cron-secret")
    def test_rejects_request_without_secret(self):
        response = self.client.get(reverse("cron_daily_briefing"))
        self.assertEqual(response.status_code, 401)
