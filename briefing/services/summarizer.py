import html
import re
from collections import Counter

TAG_RE = re.compile(r"<[^>]+>")
WORD_RE = re.compile(r"[가-힣A-Za-z0-9]{2,}")
SENTENCE_RE = re.compile(r"(?<=[.!?。])\s+|\n+")
STOPWORDS = {
    "그리고", "하지만", "대한", "위한", "통해", "관련", "이번", "있는", "없는", "한다", "했다",
    "에서", "으로", "라고", "밝혔다", "기자", "뉴스", "the", "and", "for", "with", "that",
}


def clean_text(value: str) -> str:
    value = html.unescape(value or "")
    value = TAG_RE.sub(" ", value)
    value = re.sub(r"\s+", " ", value).strip()
    return value


def summarize_free(text: str, max_chars: int = 500, max_sentences: int = 5) -> str:
    """외부 AI 비용 없이 RSS 설명에서 핵심 문장 한두 개를 뽑습니다."""
    text = clean_text(text)
    if not text:
        return "기사 원문에서 자세한 내용을 확인하세요."
    if len(text) <= max_chars:
        return text

    sentences = [s.strip() for s in SENTENCE_RE.split(text) if len(s.strip()) >= 12]
    if not sentences:
        return text[: max_chars - 1].rstrip() + "…"

    words = [w.lower() for w in WORD_RE.findall(text) if w.lower() not in STOPWORDS]
    freq = Counter(words)
    scored: list[tuple[float, int, str]] = []
    for idx, sentence in enumerate(sentences):
        sentence_words = [w.lower() for w in WORD_RE.findall(sentence)]
        score = sum(freq[w] for w in sentence_words) / max(len(sentence_words), 1)
        score += max(0, 0.15 - idx * 0.03)
        scored.append((score, idx, sentence))

    chosen = sorted(sorted(scored, reverse=True)[:max_sentences], key=lambda x: x[1])
    result = " ".join(item[2] for item in chosen)
    return result if len(result) <= max_chars else result[: max_chars - 1].rstrip() + "…"
