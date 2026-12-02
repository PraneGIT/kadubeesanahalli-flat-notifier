"""Reddit source adapter with public JSON search and deterministic replay fallback."""

from __future__ import annotations

import os
from datetime import datetime, timezone

import httpx

from app.sources.base import RawSocialPost, SourceFetchResult
from app.sources.replay_data import get_replay_posts


class RedditAdapter:
    source_name = "reddit"

    def __init__(
        self,
        mode: str | None = None,
        client: httpx.AsyncClient | None = None,
        subreddits: list[str] | None = None,
    ) -> None:
        self.mode = mode or os.environ.get("REDDIT_ADAPTER_MODE", "auto")
        self.client = client
        self.subreddits = subreddits or [
            "bangalorerentals",
            "BangaloreFlatsRental",
            "FlatandFlatmatesBLR",
            "FlatmatesinBangalore",
            "HSRFlats",
            "HSRLayout",
            "HSR_Kora_Flats",
            "Bengaluru",
            "bangalore",
            "BangaloreRealEstate",
        ]

    async def fetch_posts(self) -> SourceFetchResult:
        if self.mode == "replay":
            return SourceFetchResult(
                source=self.source_name,
                mode="fallback_replay",
                posts=get_replay_posts(self.source_name),
            )

        posts: list[RawSocialPost] = []
        seen_ids: set[str] = set()
        last_error: str | None = None
        owns_client = self.client is None
        client = self.client or httpx.AsyncClient(
            timeout=4.0,
            headers={"User-Agent": "KadubeesanahalliFlatNotifier/0.1 (by u/flat_hunter_blr)"},
        )

        try:
            for sub in self.subreddits:
                url = (
                    f"https://www.reddit.com/r/{sub}/search.json"
                    "?q=2bhk+OR+kadubeesanahalli+OR+flat+OR+flatmate&restrict_sr=1&sort=new&limit=15"
                )
                resp = await client.get(url)
                if resp.status_code != 200:
                    last_error = f"HTTP {resp.status_code} from Reddit r/{sub}"
                    continue
                payload = resp.json()
                children = payload.get("data", {}).get("children", [])
                for item in children:
                    data = item.get("data", {})
                    ext_id = str(data.get("id", "")).strip()
                    if not ext_id or ext_id in seen_ids:
                        continue
                    seen_ids.add(ext_id)
                    title = str(data.get("title", "")).strip()
                    selftext = str(data.get("selftext", "")).strip()
                    raw_text = f"{title}\n{selftext}".strip() if selftext else title
                    if not raw_text:
                        continue
                    created_utc = data.get("created_utc")
                    if isinstance(created_utc, (int, float)):
                        posted_at = datetime.fromtimestamp(created_utc, tz=timezone.utc).isoformat()
                    else:
                        posted_at = datetime.now(timezone.utc).isoformat()
                    permalink = str(data.get("permalink", ""))
                    source_url = (
                        f"https://reddit.com{permalink}"
                        if permalink.startswith("/")
                        else f"https://reddit.com/r/{sub}/comments/{ext_id}"
                    )
                    author = str(data.get("author", "unknown"))
                    if not author.startswith("u/"):
                        author = f"u/{author}"
                    posts.append(
                        RawSocialPost(
                            externalId=f"rd-{ext_id}",
                            source="reddit",
                            author=author,
                            sourceUrl=source_url,
                            postedAt=posted_at,
                            rawText=raw_text,
                            title=title or None,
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
            lastError=last_error or "No live Reddit posts retrieved; using replay feed",
        )
