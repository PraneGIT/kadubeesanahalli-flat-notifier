"""Facebook source adapter supporting webhook feed, manual_only mode, and replay fallback."""

from __future__ import annotations

import os
from datetime import datetime, timezone

import httpx

from app.sources.base import RawSocialPost, SourceFetchResult
from app.sources.replay_data import get_replay_posts


class FacebookAdapter:
    source_name = "facebook"

    def __init__(
        self,
        mode: str | None = None,
        client: httpx.AsyncClient | None = None,
        webhook_feed_url: str | None = None,
    ) -> None:
        self.mode = mode or os.environ.get("FACEBOOK_ADAPTER_MODE", "auto")
        self.client = client
        self.webhook_feed_url = (
            webhook_feed_url
            if webhook_feed_url is not None
            else os.environ.get("FACEBOOK_WEBHOOK_FEED_URL")
        )

    async def fetch_posts(self) -> SourceFetchResult:
        if self.mode == "manual_only":
            return SourceFetchResult(
                source=self.source_name,
                mode="manual_only",
                posts=[],
            )

        if self.mode == "replay" or not self.webhook_feed_url:
            reason = (
                None
                if self.mode == "replay"
                else "FACEBOOK_WEBHOOK_FEED_URL not configured; using replay feed"
            )
            return SourceFetchResult(
                source=self.source_name,
                mode="fallback_replay",
                posts=get_replay_posts(self.source_name),
                lastError=reason,
            )

        posts: list[RawSocialPost] = []
        last_error: str | None = None
        owns_client = self.client is None
        client = self.client or httpx.AsyncClient(timeout=4.0)

        try:
            resp = await client.get(self.webhook_feed_url)
            if resp.status_code != 200:
                last_error = f"HTTP {resp.status_code} from Facebook webhook feed"
            else:
                items = resp.json()
                if isinstance(items, dict):
                    items = items.get("posts", [])
                for item in items:
                    ext_id = str(item.get("externalId") or item.get("id") or "").strip()
                    raw_text = str(item.get("rawText") or item.get("text") or "").strip()
                    if not ext_id or not raw_text:
                        continue
                    posts.append(
                        RawSocialPost(
                            externalId=ext_id,
                            source="facebook",
                            author=str(item.get("author") or "Facebook User"),
                            sourceUrl=str(item.get("sourceUrl") or "https://facebook.com"),
                            postedAt=str(item.get("postedAt") or datetime.now(timezone.utc).isoformat()),
                            rawText=raw_text,
                            title=item.get("title"),
                        )
                    )
        except Exception as exc:
            last_error = str(exc)
        finally:
            if owns_client:
                await client.aclose()

        if posts:
            return SourceFetchResult(
                source=self.source_name,
                mode="live",
                posts=posts,
                lastError=last_error,
            )

        return SourceFetchResult(
            source=self.source_name,
            mode="fallback_replay",
            posts=get_replay_posts(self.source_name),
            lastError=last_error or "No live Facebook posts retrieved; using replay feed",
        )
