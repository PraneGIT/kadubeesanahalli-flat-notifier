"""Pydantic v2 domain and API schemas for the Kadubeesanahalli Flat-Hunting Notifier."""

from __future__ import annotations

from typing import Any, Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

SourceType = Literal["facebook", "twitter", "reddit", "telegram", "manual"]
BHKType = Literal["1BHK", "2BHK", "3BHK", "Shared", "Unknown"]
FurnishingType = Literal["fully_furnished", "semi_furnished", "unfurnished", "unknown"]
BrokerVerdict = Literal["direct_owner", "uncertain", "likely_broker"]
ShortlistStatus = Literal["Interested", "Contacted", "Visited", "Rejected"]
AdapterMode = Literal["live", "fallback_replay", "manual_only"]
VALID_SYNC_SOURCES = {"reddit", "twitter", "facebook", "telegram"}


def _require_non_empty_stripped(value: str) -> str:
    stripped = value.strip()
    if not stripped:
        raise ValueError("Must not be empty or whitespace-only")
    return stripped


def _normalize_alert_aliases(data: Any) -> Any:
    if not isinstance(data, dict):
        return data
    normalized = dict(data)

    if "localities" not in normalized and "locality" in normalized:
        loc = normalized.pop("locality")
        if isinstance(loc, list):
            normalized["localities"] = [str(x).strip() for x in loc if str(x).strip()]
        elif isinstance(loc, str):
            s = loc.strip()
            normalized["localities"] = [s] if s else []
        elif loc is None:
            normalized["localities"] = []

    if "bhk" in normalized:
        bhk_val = normalized["bhk"]
        if isinstance(bhk_val, str):
            s = bhk_val.strip()
            normalized["bhk"] = [s] if s else []
        elif isinstance(bhk_val, list):
            normalized["bhk"] = [str(x).strip() for x in bhk_val if str(x).strip()]

    if "maxRentINR" not in normalized and "maxRent" in normalized:
        normalized["maxRentINR"] = normalized.pop("maxRent")

    if "minNoBrokerScore" not in normalized and "minScore" in normalized:
        normalized["minNoBrokerScore"] = normalized.pop("minScore")

    return normalized


class AlsoPostedOn(BaseModel):
    source: str
    sourceUrl: str


class ShortlistEntryIn(BaseModel):
    status: ShortlistStatus
    updatedBy: str = Field(..., min_length=1)

    @field_validator("updatedBy")
    @classmethod
    def validate_updated_by(cls, v: str) -> str:
        return _require_non_empty_stripped(v)


class ShortlistEntryOut(BaseModel):
    listingId: int
    status: ShortlistStatus
    updatedBy: str
    updatedAt: str


class NoteIn(BaseModel):
    author: str = Field(..., min_length=1)
    content: str = Field(..., min_length=1)

    @field_validator("author", "content")
    @classmethod
    def validate_non_empty(cls, v: str) -> str:
        return _require_non_empty_stripped(v)


class NoteOut(BaseModel):
    id: int
    listingId: int
    author: str
    content: str
    createdAt: str


class ListingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    externalId: str
    source: SourceType
    author: str
    sourceUrl: str
    postedAt: str
    rawText: str
    title: str
    locality: str
    bhk: BHKType
    monthlyRentINR: int | None = None
    depositINR: int | None = None
    furnishing: FurnishingType = "unknown"
    bachelorFriendly: bool = True
    availableFrom: str | None = None
    contactHints: list[str] = Field(default_factory=list)
    noBrokerScore: int = Field(..., ge=0, le=100)
    brokerVerdict: BrokerVerdict
    verdictReasons: list[str] = Field(default_factory=list)
    alsoPostedOn: list[AlsoPostedOn] = Field(default_factory=list)
    shortlistStatus: ShortlistStatus | None = None
    shortlistedBy: str | None = None
    notesCount: int = 0


class ListingDetailOut(ListingOut):
    notes: list[NoteOut] = Field(default_factory=list)
    shortlistEntry: ShortlistEntryOut | None = None


class ListingsListOut(BaseModel):
    items: list[ListingOut]
    total: int


class AlertRuleIn(BaseModel):
    name: str = Field(..., min_length=1)
    localities: list[str] = Field(default_factory=list)
    bhk: list[str] = Field(default_factory=list)
    maxRentINR: int | None = Field(default=None, ge=0)
    maxDepositINR: int | None = Field(default=None, ge=0)
    minNoBrokerScore: int = Field(default=70, ge=0, le=100)
    bachelorFriendlyOnly: bool = False
    furnishing: list[str] = Field(default_factory=list)
    sources: list[str] = Field(default_factory=list)
    webhookUrl: str | None = None
    digestEnabled: bool = False
    active: bool = True

    @model_validator(mode="before")
    @classmethod
    def apply_aliases(cls, data: Any) -> Any:
        return _normalize_alert_aliases(data)

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: str) -> str:
        return _require_non_empty_stripped(v)


class AlertRuleUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1)
    localities: list[str] | None = None
    bhk: list[str] | None = None
    maxRentINR: int | None = Field(default=None, ge=0)
    maxDepositINR: int | None = Field(default=None, ge=0)
    minNoBrokerScore: int | None = Field(default=None, ge=0, le=100)
    bachelorFriendlyOnly: bool | None = None
    furnishing: list[str] | None = None
    sources: list[str] | None = None
    webhookUrl: str | None = None
    digestEnabled: bool | None = None
    active: bool | None = None

    @model_validator(mode="before")
    @classmethod
    def apply_aliases(cls, data: Any) -> Any:
        return _normalize_alert_aliases(data)

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: str | None) -> str | None:
        if v is None:
            return None
        return _require_non_empty_stripped(v)


class AlertRuleOut(AlertRuleIn):
    id: int
    createdAt: str
    updatedAt: str


class NotificationOut(BaseModel):
    id: int
    ruleId: int
    ruleName: str | None = None
    listingId: int
    listingTitle: str | None = None
    locality: str | None = None
    monthlyRentINR: int | None = None
    noBrokerScore: int | None = None
    message: str
    isRead: bool
    createdAt: str


class NotificationsListOut(BaseModel):
    items: list[NotificationOut]
    unreadCount: int


class DeliveryLogOut(BaseModel):
    id: int
    notificationId: int | None = None
    ruleId: int | None = None
    channel: str
    status: str
    target: str | None = None
    detail: str | None = None
    createdAt: str


class CoHuntersIn(BaseModel):
    meName: str = Field(..., min_length=1)
    friendName: str = Field(..., min_length=1)

    @field_validator("meName", "friendName")
    @classmethod
    def validate_names(cls, v: str) -> str:
        return _require_non_empty_stripped(v)


class CoHuntersOut(CoHuntersIn):
    pass


class ManualIngestIn(BaseModel):
    source: SourceType = "manual"
    rawText: str = Field(..., min_length=1)
    sourceUrl: str | None = None
    author: str | None = None
    title: str | None = None

    @field_validator("rawText")
    @classmethod
    def validate_raw_text(cls, v: str) -> str:
        return _require_non_empty_stripped(v)


class ManualIngestOut(BaseModel):
    listing: ListingOut
    isDuplicate: bool
    notificationsCreated: int


class SyncRequest(BaseModel):
    sources: list[str] | None = None

    @field_validator("sources")
    @classmethod
    def validate_sources(cls, v: list[str] | None) -> list[str] | None:
        if v is None:
            return None
        cleaned: list[str] = []
        for s in v:
            norm = s.strip().lower()
            if norm not in VALID_SYNC_SOURCES:
                raise ValueError(f"Unknown sync source: {s!r}")
            cleaned.append(norm)
        return cleaned


class SourceStatusOut(BaseModel):
    source: str
    mode: AdapterMode
    lastSyncedAt: str | None = None
    lastError: str | None = None
    postsFetched: int = 0


class SyncResult(BaseModel):
    newListings: int
    duplicatesMerged: int
    notificationsCreated: int
    sourceStatuses: list[SourceStatusOut]


class FlagBrokerIn(BaseModel):
    reason: str | None = None
    flaggedBy: str = Field(..., min_length=1)

    @field_validator("flaggedBy")
    @classmethod
    def validate_flagged_by(cls, v: str) -> str:
        return _require_non_empty_stripped(v)
