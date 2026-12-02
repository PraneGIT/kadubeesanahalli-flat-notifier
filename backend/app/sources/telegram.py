"""Telegram public channel adapter scraping t.me/s/<channel> without authentication."""

from __future__ import annotations

import os
import re
from datetime import UTC, datetime
from html import unescape

import httpx

from app.sources.base import RawSocialPost, SourceFetchResult

_MSG_BLOCK_RE = re.compile(
    r'data-post="([^"]+)"(.*?)(?=data-post="|$)',
    re.DOTALL,
)
_TEXT_RE = re.compile(
    r'<div class="tgme_widget_message_text[^"]*"[^>]*>(.*?)</div>',
    re.DOTALL,
)
_TIME_RE = re.compile(
    r'<time[^>]+datetime="([^"]+)"',
)
_TAG_RE = re.compile(r"<[^>]+>")


def _strip_html(raw_html: str) -> str:
    text = re.sub(r"<br\s*/?>", "\n", raw_html, flags=re.IGNORECASE)
    text = _TAG_RE.sub(" ", text)
    text = unescape(text)
    return re.sub(r"[ \t]+", " ", text).strip()


class TelegramAdapter:
    source_name = "telegram"

    def __init__(
        self,
        mode: str | None = None,
        client: httpx.AsyncClient | None = None,
        channels: list[str] | None = None,
    ) -> None:
        self.mode = mode or os.environ.get("TELEGRAM_ADAPTER_MODE", "auto")
        self.client = client
        self.channels = channels or ["HousingBangalore"]

    async def fetch_posts(self) -> SourceFetchResult:
        if self.mode == "manual_only":
            return SourceFetchResult(
                source=self.source_name,
                mode="manual_only",
                posts=[],
            )

        posts: list[RawSocialPost] = []
        seen_ids: set[str] = set()
        last_error: str | None = None
        owns_client = self.client is None
        client = self.client or httpx.AsyncClient(
            timeout=6.0,
            headers={"User-Agent": "KadubeesanahalliFlatNotifier/0.1"},
        )

        try:
            for channel in self.channels:
                url = f"https://t.me/s/{channel}"
                resp = await client.get(url)
                if resp.status_code != 200:
                    last_error = f"HTTP {resp.status_code} from t.me/s/{channel}"
                    continue
                html = resp.text
                for post_ref, block in _MSG_BLOCK_RE.findall(html):
                    msg_match = _TEXT_RE.search(block)
                    if not msg_match:
                        continue
                    raw_text = _strip_html(msg_match.group(1))
                    if len(raw_text) < 30:
                        continue
                    ext_id = f"tg-{post_ref.replace('/', '-')}"
                    if ext_id in seen_ids:
                        continue
                    seen_ids.add(ext_id)
                    time_match = _TIME_RE.search(block)
                    posted_at = (
                        time_match.group(1)
                        if time_match
                        else datetime.now(UTC).isoformat()
                    )
                    posts.append(
                        RawSocialPost(
                            externalId=ext_id,
                            source=self.source_name,
                            author=f"@{channel}",
                            sourceUrl=f"https://t.me/{post_ref}",
                            postedAt=posted_at,
                            title=None,
                            rawText=raw_text,
                        )
                    )
        except Exception as exc:
            last_error = str(exc)
        finally:
            if owns_client:
                await client.aclose()

        return SourceFetchResult(
            source=self.source_name,
            mode="live" if posts else "manual_only",
            posts=posts,
            lastError=last_error,
        )
