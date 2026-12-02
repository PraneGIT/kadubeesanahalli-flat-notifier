from __future__ import annotations

import pytest
from conftest import ingest_manual_post, unique_phone, unique_token

pytestmark = [pytest.mark.api]


# ============================================================================
# Feature #3: Fuzzy Locality & Metadata Parser
# ============================================================================


@pytest.mark.tier1
def test_f3_normalizes_kadubesanhalli_typo(api_client):
    tok = unique_token("typo")
    data = ingest_manual_post(
        api_client,
        source="reddit",
        raw_text=f"Looking for flatmates or renting 2bhk in kadubesanhalli ({tok}), rent 32000, no broker {unique_phone()}",
    )
    assert data["listing"]["locality"] == "Kadubeesanahalli"


@pytest.mark.tier1
@pytest.mark.parametrize(
    ("raw_locality", "expected"),
    [
        ("Bellandur", "Bellandur"),
        ("Panathur", "Panathur"),
        ("Marathahalli", "Marathahalli"),
    ],
)
def test_f3_extracts_orr_localities(api_client, raw_locality, expected):
    tok = unique_token("loc")
    data = ingest_manual_post(
        api_client,
        source="facebook",
        raw_text=f"2BHK flat in {raw_locality} ({tok}), rent 35000, direct owner {unique_phone()}",
    )
    assert data["listing"]["locality"] == expected


@pytest.mark.tier1
@pytest.mark.parametrize(
    ("bhk_text", "expected_bhk"),
    [
        ("2bhk", "2BHK"),
        ("2 BHK", "2BHK"),
        ("3 BHK", "3BHK"),
        ("1BHK", "1BHK"),
    ],
)
def test_f3_extracts_bhk_variants(api_client, bhk_text, expected_bhk):
    tok = unique_token("bhk")
    data = ingest_manual_post(
        api_client,
        source="twitter",
        raw_text=f"{bhk_text} in Kadubeesanahalli ({tok}), rent 30000, no broker {unique_phone()}",
    )
    assert data["listing"]["bhk"] == expected_bhk


@pytest.mark.tier1
def test_f3_extracts_rent_and_deposit_inr(api_client):
    tok = unique_token("money")
    data = ingest_manual_post(
        api_client,
        source="reddit",
        raw_text=f"2BHK Kadubeesanahalli ({tok}), Monthly Rent 34000, Security Deposit 120000, no broker {unique_phone()}",
    )
    listing = data["listing"]
    assert listing["monthlyRentINR"] == 34000
    assert listing["depositINR"] == 120000


@pytest.mark.tier1
def test_f3_extracts_furnishing_bachelor_and_contact(api_client):
    tok = unique_token("meta")
    phone = unique_phone()
    data = ingest_manual_post(
        api_client,
        source="reddit",
        raw_text=(
            f"Semi-furnished 2BHK in Kadubeesanahalli ({tok}), bachelors allowed, "
            f"available immediately, rent 33000, direct owner {phone}"
        ),
    )
    listing = data["listing"]
    assert listing["furnishing"] == "semi_furnished"
    assert listing["bachelorFriendly"] is True
    assert any(phone in hint for hint in listing["contactHints"])


@pytest.mark.tier2
@pytest.mark.parametrize("variant", ["kadubesanhalli", "kadubeesanhalli", "kadubisanahalli", "kadubesanhali"])
def test_f3_kadubeesanahalli_spelling_variants(api_client, variant):
    tok = unique_token("var")
    data = ingest_manual_post(
        api_client,
        source="facebook",
        raw_text=f"2BHK flat near {variant} ({tok}), rent 34000, owner post {unique_phone()}",
    )
    assert data["listing"]["locality"] == "Kadubeesanahalli"


@pytest.mark.tier2
def test_f3_rent_vs_deposit_disambiguation(api_client):
    tok = unique_token("disambig")
    data = ingest_manual_post(
        api_client,
        source="reddit",
        raw_text=f"2BHK Kadubeesanahalli ({tok}), Deposit 1.5L, Rent 32k/month, no brokerage {unique_phone()}",
    )
    listing = data["listing"]
    assert listing["monthlyRentINR"] == 32000
    assert listing["depositINR"] == 150000


@pytest.mark.tier2
def test_f3_k_and_lakh_shorthand_parsing(api_client):
    tok = unique_token("shorthand")
    data = ingest_manual_post(
        api_client,
        source="twitter",
        raw_text=f"Fully furnished 2BHK in Kadubeesanahalli ({tok}). Rent 38k, deposit 1.2 lakhs. {unique_phone()}",
    )
    listing = data["listing"]
    assert listing["monthlyRentINR"] == 38000
    assert listing["depositINR"] == 120000
    assert listing["furnishing"] == "fully_furnished"


@pytest.mark.tier2
def test_f3_missing_metadata_returns_safe_defaults(api_client):
    tok = unique_token("sparse")
    data = ingest_manual_post(
        api_client,
        source="twitter",
        raw_text=f"Flat available near ORR {tok} DM for details",
    )
    listing = data["listing"]
    assert listing["bhk"] in {"1BHK", "2BHK", "3BHK", "Shared", "Unknown"}
    assert listing["furnishing"] in {"fully_furnished", "semi_furnished", "unfurnished", "unknown"}
    assert isinstance(listing["contactHints"], list)


@pytest.mark.tier2
def test_f3_indian_phone_formats_extracted(api_client):
    tok = unique_token("phone")
    phone = unique_phone()
    formatted = f"+91 {phone[:5]} {phone[5:]}"
    data = ingest_manual_post(
        api_client,
        source="facebook",
        raw_text=f"2BHK Kadubeesanahalli ({tok}), rent 31000, call {formatted}",
    )
    hints_joined = " ".join(data["listing"]["contactHints"]).replace(" ", "").replace("-", "")
    assert phone in hints_joined


# ============================================================================
# Feature #4: Negation-Aware No-Broker Scorer
# ============================================================================


@pytest.mark.tier1
def test_f4_direct_owner_post_scores_high(api_client):
    tok = unique_token("owner")
    data = ingest_manual_post(
        api_client,
        source="reddit",
        raw_text=(
            f"Direct owner posting 2BHK in Kadubeesanahalli ({tok}). "
            f"No brokerage, brokers please excuse. Rent 34000, deposit 100000. Call {unique_phone()}"
        ),
    )
    listing = data["listing"]
    assert listing["noBrokerScore"] >= 75
    assert listing["brokerVerdict"] == "direct_owner"


@pytest.mark.tier1
def test_f4_explicit_broker_post_scores_low(api_client):
    tok = unique_token("broker")
    data = ingest_manual_post(
        api_client,
        source="facebook",
        raw_text=(
            f"2BHK available in Kadubeesanahalli ({tok}). Multiple options available, "
            f"1 month brokerage applicable, agency fee, site visit charges. Call {unique_phone()}"
        ),
    )
    listing = data["listing"]
    assert listing["noBrokerScore"] < 50
    assert listing["brokerVerdict"] == "likely_broker"


@pytest.mark.tier1
def test_f4_verdict_reasons_are_non_empty_strings(api_client):
    tok = unique_token("reasons")
    data = ingest_manual_post(
        api_client,
        source="reddit",
        raw_text=f"Direct owner 2BHK in Kadubeesanahalli ({tok}), zero brokerage, rent 32000, {unique_phone()}",
    )
    reasons = data["listing"]["verdictReasons"]
    assert isinstance(reasons, list) and len(reasons) >= 1
    assert all(isinstance(r, str) and r.strip() for r in reasons)


@pytest.mark.tier1
def test_f4_score_bounds_0_to_100(api_client):
    for text in [
        f"Direct owner no brokerage zero commission {unique_token('hi')} {unique_phone()}",
        f"Broker agency 1 month brokerage commission multiple flats {unique_token('lo')} {unique_phone()}",
    ]:
        listing = ingest_manual_post(api_client, source="twitter", raw_text=text)["listing"]
        assert 0 <= listing["noBrokerScore"] <= 100


@pytest.mark.tier1
def test_f4_uncertain_post_valid_verdict_enum(api_client):
    tok = unique_token("ambig")
    data = ingest_manual_post(
        api_client,
        source="twitter",
        raw_text=f"2BHK flat in Kadubeesanahalli ({tok}), rent 35000, call {unique_phone()}",
    )
    listing = data["listing"]
    assert listing["brokerVerdict"] in {"direct_owner", "uncertain", "likely_broker"}


@pytest.mark.tier2
def test_f4_negation_no_brokerage_vs_one_month_brokerage(api_client):
    no_brok = ingest_manual_post(
        api_client,
        source="reddit",
        raw_text=f"2BHK Kadubeesanahalli {unique_token('nb')}, no brokerage, rent 34000, {unique_phone()}",
    )["listing"]
    one_mo = ingest_manual_post(
        api_client,
        source="reddit",
        raw_text=f"2BHK Kadubeesanahalli {unique_token('ob')}, 1 month brokerage, rent 34000, {unique_phone()}",
    )["listing"]
    assert no_brok["noBrokerScore"] > one_mo["noBrokerScore"]
    assert no_brok["noBrokerScore"] >= 70
    assert one_mo["noBrokerScore"] < 55


@pytest.mark.tier2
def test_f4_negation_brokers_excuse_not_penalized_as_broker(api_client):
    tok = unique_token("excuse")
    listing = ingest_manual_post(
        api_client,
        source="facebook",
        raw_text=(
            f"2BHK in Kadubeesanahalli ({tok}), owner moving out, "
            f"brokers please excuse, no broker, rent 33000, {unique_phone()}"
        ),
    )["listing"]
    assert listing["noBrokerScore"] >= 75
    assert listing["brokerVerdict"] == "direct_owner"


@pytest.mark.tier2
def test_f4_multi_post_same_phone_frequency_penalty(api_client):
    shared_phone = unique_phone()
    scores = []
    for idx, loc in enumerate(["Kadubeesanahalli", "Bellandur", "Panathur", "Marathahalli"]):
        tok = unique_token(f"freq{idx}")
        res = ingest_manual_post(
            api_client,
            source="facebook",
            raw_text=f"2BHK in {loc} ({tok}), rent {30000 + idx * 1000}, call {shared_phone}",
        )["listing"]
        scores.append(res["noBrokerScore"])
    # By the 3rd/4th distinct listing from the same phone, frequency penalty should reduce score
    assert scores[-1] < scores[0], f"Expected frequency penalty on repeated phone, got scores={scores}"


@pytest.mark.tier2
def test_f4_agent_commission_and_site_visit_charges_penalized(api_client):
    tok = unique_token("comm")
    listing = ingest_manual_post(
        api_client,
        source="twitter",
        raw_text=f"2BHK Kadubeesanahalli ({tok}), agency commission applies, site visit fee 500, {unique_phone()}",
    )["listing"]
    assert listing["noBrokerScore"] < 50
    assert listing["brokerVerdict"] == "likely_broker"


@pytest.mark.tier2
def test_f4_verdict_matches_score_thresholds(api_client):
    for text in [
        f"Direct owner 2BHK Kadubeesanahalli no broker {unique_token('t1')} {unique_phone()}",
        f"2BHK Kadubeesanahalli rent 34000 {unique_token('t2')} {unique_phone()}",
        f"Brokerage 1 month agency multiple options {unique_token('t3')} {unique_phone()}",
    ]:
        listing = ingest_manual_post(api_client, source="reddit", raw_text=text)["listing"]
        score = listing["noBrokerScore"]
        verdict = listing["brokerVerdict"]
        if score >= 75:
            assert verdict == "direct_owner"
        elif score >= 50:
            assert verdict == "uncertain"
        else:
            assert verdict == "likely_broker"
