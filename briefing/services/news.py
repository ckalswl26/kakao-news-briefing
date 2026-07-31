from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, datetime
from difflib import SequenceMatcher
from email.utils import parsedate_to_datetime
from urllib.parse import urlparse

import feedparser

from .summarizer import clean_text, summarize_free


@dataclass(frozen=True)
class NewsItem:
    title: str
    summary: str
    link: str
    source: str
    published_at: datetime | None = None


def _source_name(entry: dict, link: str) -> str:
    source = entry.get("source") or {}
    if isinstance(source, dict) and source.get("title"):
        return clean_text(source["title"])
    return urlparse(link).netloc.replace("www.", "") or "출처"


def _published(entry: dict) -> datetime | None:
    raw = entry.get("published") or entry.get("updated")
    if not raw:
        return None
    try:
        return parsedate_to_datetime(raw)
    except (TypeError, ValueError, OverflowError):
        return None


def _normalized_title(title: str) -> str:
    title = re.sub(r"\[[^]]+\]|\([^)]*\)", " ", title)
    title = re.sub(r"[^가-힣A-Za-z0-9 ]", " ", title).lower()
    return " ".join(word for word in title.split() if len(word) > 1)


def _is_duplicate(title: str, existing: list[NewsItem]) -> bool:
    normalized = _normalized_title(title)
    for item in existing:
        other = _normalized_title(item.title)
        if normalized == other:
            return True
        if SequenceMatcher(None, normalized, other).ratio() >= 0.72:
            return True
    return False


def fetch_news(
    rss_urls: list[str],
    keywords: list[str],
    max_items: int = 10,
    published_on: date | None = None,
    published_after: datetime | None = None,
) -> list[NewsItem]:
    candidates: list[NewsItem] = []
    lowered_keywords = [k.lower() for k in keywords]

    for url in rss_urls:
        feed = feedparser.parse(url)
        for entry in feed.entries[:50]:
            title = clean_text(entry.get("title", ""))
            description = clean_text(entry.get("summary") or entry.get("description") or "")
            link = entry.get("link", "")
            if not title or not link:
                continue
            haystack = f"{title} {description}".lower()
            if lowered_keywords and not any(keyword in haystack for keyword in lowered_keywords):
                continue
            published_at = _published(entry)
            if published_on is not None:
                if published_at is None:
                    continue
                article_date = published_at.astimezone().date() if published_at.tzinfo else published_at.date()
                if article_date != published_on:
                    continue
            if published_after is not None:
                if published_at is None:
                    continue
                comparable = published_at
                if comparable.tzinfo is None and published_after.tzinfo is not None:
                    comparable = comparable.replace(tzinfo=published_after.tzinfo)
                if comparable < published_after:
                    continue
            candidates.append(
                NewsItem(
                    title=title,
                    summary=summarize_free(description or title),
                    link=link,
                    source=_source_name(entry, link),
                    published_at=published_at,
                )
            )

    candidates.sort(
        key=lambda x: x.published_at.timestamp() if x.published_at else 0.0,
        reverse=True,
    )
    selected: list[NewsItem] = []
    for item in candidates:
        if _is_duplicate(item.title, selected):
            continue
        selected.append(item)
        if len(selected) >= max_items:
            break
    return selected
