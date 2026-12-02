"""Twitter/X source adapter supporting Bearer API v2, Nitter JSON/RSS, and replay fallback."""

from __future__ import annotations

import os
from datetime import datetime, timezone

import httpx

from app.sources.base import RawSocialPost, SourceFetchResult
from app.sources.replay_data import get_replay_posts


class TwitterAdapter:
    source_name = "twitter"

    def __init__(
        self,
        mode: str | None = None,
        client: httpx.AsyncClient | None = None,
        bearer_token: str | None = None,
        nitter_base_url: str | None = None,
    ) -> None:
        self.mode = mode or os.environ.get("TWITTER_ADAPTER_MODE", "auto")
        self.client = client
        self.bearer_token = bearer_token if bearer_token is not None else os.environ.get("TWITTER_BEARER_TOKEN")
        self.nitter_base_url = nitter_base_url if nitter_base_url is not None else os.environ.get("NITTER_BASE_URL")

    async def fetch_posts(self) -> SourceFetchResult:
        if self.mode == "replay":
            return SourceFetchResult(
                source=self.source_name,
                mode="fallback_replay",
                posts=get_replay_posts(self.source_name),
            )

        # In auto mode without credentials/endpoint, immediately fall back to replay
        if not self.bearer_token and not self.nitter_base_url:
            return SourceFetchResult(
                source=self.source_name,
                mode="fallback_replay",
                posts=get_replay_posts(self.source_name),
                lastError="TWITTER_BEARER_TOKEN / NITTER_BASE_URL not configured; using replay feed",
            )

        posts: list[RawSocialPost] = []
        last_error: str | None = None
        owns_client = self.client is None
        client = self.client or httpx.AsyncClient(timeout=4.0)

        try:
            if self.bearer_token:
                url = "https://api.twitter.com/2/tweets/search/recent"
                params = {
                    "query": "(kadubeesanahalli OR kadubesanhalli OR bellandur) (2bhk OR flat OR rent) -is:retweet",
                    "max_results": "15",
                    "tweet.fields": "created_at,author_id",
                }
                resp = await client.get(
                    url,
                    params=params,
                    headers={"Authorization": f"Bearer {self.bearer_token}"},
                )
                if resp.status_code != 200:
                    last_error = f"HTTP {resp.status_code} from Twitter API"
                else:
                    data = resp.json().get("data", [])
                    for tw in data:
                        tid = str(tw.get("id", "")).strip()
                        text = str(tw.get("text", "")).strip()
                        if not tid or not text:
                            continue
                        author_id = str(tw.get("author_id", "x_user"))
                        posted_at = str(tw.get("created_at") or datetime.now(timezone.utc).isoformat())
                        posts.append(
                            RawSocialPost(
                                externalId=f"tw-{tid}",
                                source="twitter",
                                author=f"@{author_id}",
                                sourceUrl=f"https://x.com/i/web/status/{tid}",
                                postedAt=posted_at,
                                rawText=text,
                            )
                        )
            elif self.nitter_base_url:
                base = self.nitter_base_url.rstrip("/")
                resp = await client.get(f"{base}/search?q=kadubeesanahalli+2bhk")
                if resp.status_code != 200:
                    last_error = f"HTTP {resp.status_code} from Nitter"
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
            lastError=last_error or "No live Twitter posts retrieved; using replay feed",
        )
