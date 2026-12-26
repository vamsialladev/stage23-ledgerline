from __future__ import annotations

import pytest

from meridian.stages import s23_feeds as feeds
from meridian.stages import s23_matching as m
from meridian.stages import s23_pipeline as pipeline
from meridian.stages.s23_config import config, customers

CFG = config()["matching"]


@pytest.fixture(scope="module")
def rows():
    led = feeds.generate(config()["ledger_seeds"]["reported"], config()["customers"])
    known = set(customers())
    return ([feeds.validate_row("A", r, known) for r in led.a], [feeds.validate_row("B", r, known) for r in led.b],
            led.truth)


def test_feed_is_the_specified_shape(rows):
    a, b, truth = rows
    kinds = [t["kind"] for t in truth.values()]
    assert 380 <= len(a) <= 450 and len(b) >= 400
    assert kinds.count("exact") > len(a) / 2
    for kind in ("fee", "partial_ref", "partial_noref", "stripped", "ambiguous", "duplicate", "reversal_paired",
                 "reversal_unpaired", "no_counterpart", "decoy", "lookalike"):
        assert kinds.count(kind) == feeds.MIX[kind], kind


def test_seed_writes_the_same_bytes_as_the_committed_feeds(tmp_path):
    from meridian import paths
    pipeline.seed(tmp_path)
    for name in ("feed_a_bank.csv", "feed_b_processor.csv", "ground_truth.json"):
        assert (tmp_path / name).read_bytes() == (paths.FEEDS / name).read_bytes(), name


@pytest.mark.parametrize("arm", m.ARMS)
def test_deterministic_first_is_always_correct(rows, arm):
    a, b, truth = rows
    by_rule = [d for d in m.match_all(a, b, arm, CFG) if d.reason.startswith("rule_")]
    assert len(by_rule) > 300
    assert all(sorted(d.b_ids) == truth[d.a_id]["b_ids"] for d in by_rule)


@pytest.mark.parametrize("arm", m.ARMS)
def test_uncertain_cases_routed_to_review(rows, arm):
    a, b, truth = rows
    ds = m.match_all(a, b, arm, CFG)
    for d in ds:
        if d.reason == "score_uncertain":
            assert d.route == m.REVIEW and CFG[arm]["review_bp"] <= d.score_bp < CFG[arm]["auto_bp"]
        if d.reason == "score_above_threshold":
            assert d.route == m.AUTO and d.score_bp >= CFG[arm]["auto_bp"]
    ambiguous = [d for d in ds if truth[d.a_id]["kind"] == "ambiguous"]
    assert ambiguous and all(d.route == m.REVIEW for d in ambiguous)


@pytest.mark.parametrize("arm", m.ARMS)
def test_no_settlement_is_used_twice(rows, arm):
    a, b, _ = rows
    used = [i for d in m.match_all(a, b, arm, CFG) if d.route == m.AUTO for i in d.b_ids]
    assert len(used) == len(set(used))


def test_both_arms_get_the_same_workload_and_the_truth_is_never_an_input(rows):
    a, b, truth = rows
    values = {r["record_id"]: r["amount_minor"] for r in a}
    e = {arm: m.evaluate(m.match_all(a, b, arm, CFG), truth, values) for arm in m.ARMS}
    assert e["baseline"]["cases"] == e["candidate"]["cases"] == len(a)
    assert e["baseline"]["decided_by_rules"] == e["candidate"]["decided_by_rules"]
    for r in e.values():
        assert r["resolved"] + r["needs_person"] + r["false_matches"] == r["cases"]
        assert r["resolved"] <= r["ceiling_cases"]
    assert "truth" not in m.match_all.__code__.co_varnames


def test_candidate_v1_0_gain_came_with_more_wrong_matches(rows):
    """v1.0's finding, kept reproducible: it fell for all six planted lookalikes, so the controls blocked it."""
    a, b, truth = rows
    values = {r["record_id"]: r["amount_minor"] for r in a}
    base = m.evaluate(m.match_all(a, b, "baseline", CFG), truth, values)
    v10 = m.evaluate(m.match_all(a, b, "candidate", pipeline.v1_0_config()), truth, values)
    assert (base["resolved"], v10["resolved"]) == (332, 368)
    assert (base["false_matches"], v10["false_matches"]) == (2, 6)
    assert v10["by_kind"]["lookalike"]["false_match"] == 6


def test_candidate_v1_1_keeps_the_gain_and_stops_four_planted_lookalikes(rows):
    """v1.1 was designed after v1.0 failed, by the author of the lookalikes, so this result is not independent."""
    a, b, truth = rows
    values = {r["record_id"]: r["amount_minor"] for r in a}
    assert CFG["candidate"]["model_version"] == "matcher-candidate-1.1" and CFG["candidate"]["whole_word_guard"]
    v11 = m.evaluate(m.match_all(a, b, "candidate", CFG), truth, values)
    assert (v11["resolved"], v11["false_matches"]) == (368, 2)
    assert v11["by_kind"]["lookalike"] == {"cases": 6, "resolved": 0, "needs_person": 4, "false_match": 2}


def test_held_out_lookalikes_are_reported_even_though_v1_1_fails_them():
    """Shapes written after v1.1 was frozen. The current result is a failure, and the test pins it honestly."""
    r = pipeline.lookalike_versions(pipeline.ledger_spread(4), pipeline.baseline()["assumptions"], ledgers=4)
    fell = r["holdout"]["fallen_for"]
    assert fell["baseline"] == 0 and fell["candidate_v1_1"] > 0
    assert fell["candidate_v1_0"] >= fell["candidate_v1_1"]
    assert r["holdout"]["shapes"]["holdout_shared_abbreviation"]["candidate_v1_1"]["fallen_for"] == 12


def test_holdout_off_leaves_the_ledger_unchanged():
    seed_ = config()["ledger_seeds"]["reported"]
    assert feeds.generate(seed_, config()["customers"]) == feeds.generate(seed_, config()["customers"], holdout=0)


def row(**kw):
    return {"record_id": "BNK-000001", "customer_id": "CUS-000001", "booked_on": "2027-01-05", "amount": "10.00",
            "currency": "USD", "reference": "R", "payee": "P"} | kw


@pytest.mark.parametrize(("change", "reason"), [
    ({"amount": "1,250.00"}, "plain decimal"), ({"amount": "12.345"}, "plain decimal"),
    ({"amount": ""}, "plain decimal"),
    ({"amount": "0.00"}, "zero"), ({"currency": "EUR"}, "not supported"), ({"currency": "usd"}, "not supported"),
    ({"booked_on": "13/01/2027"}, "YYYY-MM-DD"), ({"customer_id": "CUS-999999"}, "unknown customer"),
    ({"record_id": "XX-1"}, "record_id"), ({"payee": None}, "columns")])
def test_invalid_feed_row_rejected_with_reason(change, reason):
    with pytest.raises(ValueError, match=reason):
        feeds.validate_row("A", row(**change), set(customers()))


def test_corrupt_rows_are_stored_and_the_batch_continues(ledger_db):
    bad = ledger_db.db.rows("SELECT * FROM rejected_rows ORDER BY line")
    assert [r["reason"].split(" ")[0] for r in bad] == ["amount", "currency", "date"]
    assert all("1,250.00" in r["raw"] or r["reason"] for r in bad)
    assert ledger_db.db.count("cases") == 424


def test_reimport_is_a_no_op_and_changed_content_is_refused(ledger_db):
    from meridian import paths
    db = ledger_db.db
    text = (paths.FEEDS / "feed_b_processor.csv").read_text(encoding="utf-8")
    again = feeds.import_feed(db, "B", text, "t-fins", set(customers()), "2027-01-04T10:00:00Z")
    assert again["accepted"] == 0 and again["already_present"] == len(text.splitlines()) - 1
    lines = text.splitlines()
    cells = lines[1].split(",")
    cells[3] = "1.00"
    changed = "\n".join([lines[0], ",".join(cells)]) + "\n"
    out = feeds.import_feed(db, "B", changed, "t-fins", set(customers()), "2027-01-04T10:00:00Z")
    assert out == {"accepted": 0, "rejected": 1, "already_present": 0}


def test_wrong_header_is_refused(db):
    with pytest.raises(ValueError, match="header"):
        feeds.import_feed(db, "A", "a,b\n1,2\n", "t-fins", set(customers()), "2027-01-04T09:00:00Z")


def test_spread_varies_the_mix_and_the_gain_is_not_a_property_of_one_ledger():
    s = pipeline.ledger_spread(12)
    decided = [r["decided_by_rules_pct"] for r in s["rows"]]
    gains = [r["gain_pp"] for r in s["rows"]]
    assert max(decided) - min(decided) > 5 and max(gains) - min(gains) > 2, "every ledger has the same difficulty"
    assert min(gains) > 0
    assert all(r["candidate_resolved_pct"] <= r["ceiling_pct"] for r in s["rows"])
    assert pipeline.ledger_spread(12) == s
