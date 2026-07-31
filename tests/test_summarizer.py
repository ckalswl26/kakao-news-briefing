from django.test import SimpleTestCase
from briefing.services.summarizer import clean_text, summarize_free


class SummarizerTests(SimpleTestCase):
    def test_clean_html(self):
        self.assertEqual(clean_text("<b>안녕</b>&nbsp;하세요"), "안녕 하세요")

    def test_summary_length(self):
        text = "인공지능 기술이 빠르게 발전하고 있습니다. 기업들은 새로운 서비스를 공개했습니다. 이용자는 비용과 개인정보를 함께 살펴봐야 합니다."
        self.assertLessEqual(len(summarize_free(text, 50)), 50)
