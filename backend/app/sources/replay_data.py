"""Deterministic, realistic Bangalore/Kadubeesanahalli social media replay posts."""

from __future__ import annotations

from app.sources.base import RawSocialPost

_REPLAY_POSTS: list[RawSocialPost] = [
    # 1. Direct owner Kadubeesanahalli 2BHK (with typo "kadubesanhalli")
    RawSocialPost(
        externalId="fb-kad-001",
        source="facebook",
        author="Anirudh Kulkarni",
        sourceUrl="https://www.facebook.com/search/posts/?q=Kadubeesanahalli%202BHK%20Prestige%20Tech%20Park%20no%20broker",
        postedAt="2026-12-01T08:30:00Z",
        title=None,
        rawText=(
            "Direct owner post! Spacious 2BHK in kadubesanhalli near Prestige Tech Park. "
            "Rent: ₹34,000/month, Deposit: 1.5L. Semi-furnished with wardrobes, modular kitchen, "
            "geyser and covered car parking. Bachelors and working friends welcome. "
            "No brokerage! Available from 1st Jan. Call/WhatsApp 9845012345."
        ),
    ),
    # 2. Cross-posted duplicate of #1 on Reddit (same phone + locality + BHK)
    RawSocialPost(
        externalId="rd-kad-001",
        source="reddit",
        author="u/anirudh_blr",
        sourceUrl="https://www.reddit.com/r/bangalore/search/?q=Kadubeesanahalli+2BHK+Cessna+no+broker&restrict_sr=1&sort=new",
        postedAt="2026-12-01T10:15:00Z",
        title="2BHK available in Kadubeesanahalli - Direct Owner, Zero Brokerage",
        rawText=(
            "Posting for my flat in Kadubeesanahalli (walkable to Cessna Business Park / Prestige Tech Park). "
            "2BHK semi-furnished, rent 34k, deposit 1.5 lakh. Bachelors allowed. "
            "Zero brokerage, direct from owner. Reach out at +91 98450 12345 or DM."
        ),
    ),
    # 3. Direct owner Kadubeesanahalli 2BHK on Twitter/X
    RawSocialPost(
        externalId="tw-kad-002",
        source="twitter",
        author="@meera_nair_blr",
        sourceUrl="https://x.com/search?q=Kadubeesanahalli%202BHK%20New%20Horizon%20no%20broker&f=live",
        postedAt="2026-12-01T11:00:00Z",
        title=None,
        rawText=(
            "2BHK flat for rent in Kadu Beesanahalli (behind New Horizon College). "
            "Fully furnished, ₹38,000/mo, 1.2L deposit. Looking for working professionals / friends. "
            "Direct owner, no broker please. Immediate possession. DM or WhatsApp 9900112233."
        ),
    ),
    # 4. Exiting tenant 2BHK in Kadubeesanahalli on Reddit
    RawSocialPost(
        externalId="rd-kad-003",
        source="reddit",
        author="u/karthik_sde",
        sourceUrl="https://www.reddit.com/r/bangalore/search/?q=Kadubeesanahalli+2BHK+moving+out+owner&restrict_sr=1&sort=new",
        postedAt="2026-12-01T12:20:00Z",
        title="2BHK in Kadubeesanahalli - Moving out, owner is super chill",
        rawText=(
            "We are vacating our 2BHK in Kadubeesanahalli as we are relocating to Hyderabad. "
            "Rent is 31k (includes maintenance), security deposit 1L. Semi-furnished, bachelor friendly. "
            "No brokerage at all, you deal directly with the owner. Available from 15th Dec. "
            "Ping me on Telegram @karthik_blr or DM."
        ),
    ),
    # 5. Cross-posted duplicate of #4 on Twitter/X (high text similarity, no phone)
    RawSocialPost(
        externalId="tw-kad-003",
        source="twitter",
        author="@karthik_sde",
        sourceUrl="https://x.com/search?q=Kadubeesanahalli%202BHK%20moving%20out%20no%20broker&f=live",
        postedAt="2026-12-01T13:05:00Z",
        title=None,
        rawText=(
            "We are vacating our 2BHK in Kadubeesanahalli as we are relocating to Hyderabad. "
            "Rent is 31k (includes maintenance), security deposit 1L. Semi-furnished, bachelor friendly. "
            "No brokerage at all, you deal directly with the owner. Available from 15th Dec. DM me."
        ),
    ),
    # 6. Flatmate replacement (Shared, NOT full 2BHK!) in Kadubeesanahalli
    RawSocialPost(
        externalId="fb-kad-004",
        source="facebook",
        author="Siddharth Verma",
        sourceUrl="https://www.facebook.com/search/posts/?q=Kadubeesanahalli%202BHK%20bachelors%20owner",
        postedAt="2026-12-01T14:10:00Z",
        title=None,
        rawText=(
            "Looking for a male flatmate replacement for 1 room in a 2BHK in Kadubeesanahalli. "
            "Fully furnished gated society with gym and pool. Rent 17.5k per person, deposit 50k. "
            "No brokerage. Ready to move. WhatsApp 9741005566."
        ),
    ),
    # 7. Nearby Panathur 2BHK direct owner
    RawSocialPost(
        externalId="fb-pan-005",
        source="facebook",
        author="Lakshmi Narayanan",
        sourceUrl="https://www.facebook.com/search/posts/?q=Panathur%202BHK%20no%20broker",
        postedAt="2026-12-01T15:00:00Z",
        title=None,
        rawText=(
            "2BHK unfurnished apartment in Panathur Road, 10 mins from Kadubeesanahalli. "
            "Rent ₹28,500/month, deposit 1 lakh. Families or bachelors both fine. "
            "I am the owner, zero brokerage. Available from 1st Jan. Call 9880223344."
        ),
    ),
    # 8. Nearby Bellandur 2BHK direct owner
    RawSocialPost(
        externalId="rd-bel-006",
        source="reddit",
        author="u/priya_ecospace",
        sourceUrl="https://www.reddit.com/r/bangalore/search/?q=Bellandur+2BHK+Ecospace+no+broker&restrict_sr=1&sort=new",
        postedAt="2026-12-01T15:45:00Z",
        title=None,
        rawText=(
            "Direct owner 2BHK in Bellandur near RMZ Ecospace. "
            "Semi-furnished, rent 39k, 4 months deposit. Working professionals welcome. "
            "Without brokerage. Available immediately. Contact 9611223344."
        ),
    ),
    # 9. Nearby Marathahalli 2BHK direct owner (family only -> bachelorFriendly=False)
    RawSocialPost(
        externalId="fb-mar-007",
        source="facebook",
        author="Suresh Babu",
        sourceUrl="https://www.facebook.com/search/posts/?q=Marathahalli%202BHK%20no%20broker",
        postedAt="2026-12-01T16:15:00Z",
        title=None,
        rawText=(
            "2BHK semi-furnished flat in Marathahalli near bridge. "
            "Rent 30,000, deposit 1.2L. Family only, no bachelors. "
            "Direct owner, no broker. Call 9845667788."
        ),
    ),
    # 10. Explicit broker post in Kadubeesanahalli
    RawSocialPost(
        externalId="fb-brk-008",
        source="facebook",
        author="ORR Prime Realty",
        sourceUrl="https://www.facebook.com/search/posts/?q=Kadubeesanahalli%202BHK%20rent%20flats",
        postedAt="2026-12-01T16:40:00Z",
        title=None,
        rawText=(
            "Multiple options available! 2BHK and 3BHK in Kadubeesanahalli and Bellandur. "
            "Rent starting 36k, deposit 1.5L. Semi-furnished. "
            "1 month rent as brokerage applicable. Call 9123456780 for visit."
        ),
    ),
    # 11. Explicit broker with negation trap ("No pets, 1 month brokerage")
    RawSocialPost(
        externalId="tw-brk-009",
        source="twitter",
        author="@orr_deals",
        sourceUrl="https://x.com/search?q=Kadubeesanahalli%20ORR%202BHK%20rent&f=live",
        postedAt="2026-12-01T17:00:00Z",
        title=None,
        rawText=(
            "2BHK in Kadubeesanahalli gated society, rent 42k, deposit 2L. "
            "No pets, 1 month brokerage. Contact 9123456789."
        ),
    ),
    # 12. Disguised broker post #1 (same phone 9988776655 & author blr_homes_rohit across 3+ listings)
    RawSocialPost(
        externalId="fb-disg-010",
        source="facebook",
        author="blr_homes_rohit",
        sourceUrl="https://www.facebook.com/search/posts/?q=Kadubeesanahalli%20flat%20for%20rent%202BHK",
        postedAt="2026-12-01T17:20:00Z",
        title=None,
        rawText=(
            "2BHK in Kadubeesanahalli, rent 35k, deposit 1.5L, semi-furnished. "
            "No brokerage. Call 9988776655."
        ),
    ),
    # 13. Disguised broker post #2 (distinct locality & BHK, same phone/author)
    RawSocialPost(
        externalId="fb-disg-011",
        source="facebook",
        author="blr_homes_rohit",
        sourceUrl="https://www.facebook.com/search/posts/?q=Kadubeesanahalli%20semi%20furnished%202BHK",
        postedAt="2026-12-01T17:25:00Z",
        title=None,
        rawText=(
            "1BHK in Bellandur, rent 22k, deposit 80k, fully furnished. "
            "No brokerage. Call 9988776655."
        ),
    ),
    # 14. Disguised broker post #3 (distinct locality & BHK, same phone/author)
    RawSocialPost(
        externalId="tw-disg-012",
        source="twitter",
        author="blr_homes_rohit",
        sourceUrl="https://x.com/search?q=Kadubeesanahalli%202BHK%20semi%20furnished&f=live",
        postedAt="2026-12-01T17:30:00Z",
        title=None,
        rawText=(
            "3BHK in Panathur, rent 52k, deposit 2L, semi-furnished. "
            "No brokerage. Call 9988776655."
        ),
    ),
    # 15. Disguised broker post #4 (distinct locality, same phone/author)
    RawSocialPost(
        externalId="rd-disg-013",
        source="reddit",
        author="blr_homes_rohit",
        sourceUrl="https://www.reddit.com/r/bangalore/search/?q=Kadubeesanahalli+2BHK+rent&restrict_sr=1&sort=new",
        postedAt="2026-12-01T17:35:00Z",
        title=None,
        rawText=(
            "2BHK in Marathahalli, rent 33k, deposit 1.2L, unfurnished. "
            "No brokerage. Call 9988776655."
        ),
    ),
    # 16. Munnekollal 1BHK direct owner on Reddit
    RawSocialPost(
        externalId="rd-mun-014",
        source="reddit",
        author="u/deepak_munnekollal",
        sourceUrl="https://www.reddit.com/r/bangalore/search/?q=Munnekollal+1BHK+no+broker&restrict_sr=1&sort=new",
        postedAt="2026-12-01T18:00:00Z",
        title=None,
        rawText=(
            "1BHK in Munnekollal, 10 mins to Kadubeesanahalli. Rent 19k, deposit 60k. "
            "Semi-furnished, bachelors welcome. Direct owner, zero brokerage. WhatsApp 9448011223."
        ),
    ),
]


def get_replay_posts(source: str | None = None) -> list[RawSocialPost]:
    """Return deterministic realistic replay posts, optionally filtered by source."""
    if source is None:
        return list(_REPLAY_POSTS)
    return [p for p in _REPLAY_POSTS if p.source == source]
