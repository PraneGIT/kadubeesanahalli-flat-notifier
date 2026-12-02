"""Base protocol and models for social media source adapters."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, Protocol

from app.models import AdapterMode, SourceType


@dataclass
class RawSocialPost:
    externalId: str
    source: SourceType
    author: str
    sourceUrl: str
    postedAt: str
    rawText: str
    title: str | None = None


@dataclass
class SourceFetchResult:
    source: str
    mode: AdapterMode
    posts: list[RawSocialPost]
    lastError: str | None = None


class SourceAdapter(Protocol):
    source_name: str

    async def fetch_posts(self) -> SourceFetchResult:
        ...
