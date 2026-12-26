"""The case workflow: who may act, what is preserved, and what happens when something fails."""

from __future__ import annotations

import pytest

from meridian import paths
from meridian.core.approvals import RoleViolation, SeparationViolation, TenantViolation
from meridian.core.events import ActionKeyConflict
from meridian.stages import s23_pipeline as pipeline
from meridian.stages.s23_cases import Cases, InvalidRequest, InvalidState, NotFound, redact
from meridian.stages.s23_config import identify, identities

A1, A2, R1, R2 = (identify(u) for u in ("u-analyst-1", "u-analyst-2", "u-reviewer-1", "u-reviewer-2"))
OWNER = {i.customer_id: i for i in identities().values() if i.customer_id}


def pick(cases, truth, kind, state, n=0, high=None):
    limit = cases.cfg["high_value_minor"]
    rows = [r for r in cases.list(A1) if truth[r["a_id"]]["kind"] == kind and r["state"] == state
            and (high is None or (r["value_minor"] >= limit) == high)]
    return rows[n]


def challenged(cases, row, key="c1"):
    cases.challenge(OWNER[row["customer_id"]], row["case_id"], key, "wrong_payment", "Not ours")
    return row["case_id"]


def test_correction_preserves_original(ledger_db_with_wrong_matches, truth):
    ledger_db = ledger_db_with_wrong_matches
    row = pick(ledger_db, truth, "lookalike", "matched")
    before = ledger_db.view(A1, row["case_id"])["original_decision"]
    cid = challenged(ledger_db, row)
    ledger_db.review(R1, cid, "r1", "correct", "Sister company, not this payee", [])
    ledger_db.correct(R1, cid, "x1")
    after = ledger_db.view(A1, cid)
    assert after["original_decision"] == before and after["state"] == "corrected"
    fix = after["corrections"][0]
    assert fix["original_match_id"] == before["match_id"] and fix["reason"] and fix["reviewer"] == "u-reviewer-1"
    assert before["b_ids"] and after["current_b_ids"] == []
    assert [e["type"] for e in after["events"]] == ["match_decided", "challenged", "review_recorded", "corrected"]


def test_correction_can_move_to_the_right_settlement(ledger_db, truth):
    row = pick(ledger_db, truth, "ambiguous", "in_review")
    cid, right = row["case_id"], truth[row["a_id"]]["b_ids"]
    options = [c["record_id"] for c in ledger_db.matches(cid)[0]["evidence"]["candidates"]]
    wrong = [o for o in options if o not in right][:1]
    ledger_db.review(A1, cid, "r0", "match", "Looks closest by date", wrong)
    challenged(ledger_db, row)
    ledger_db.review(R1, cid, "r1", "correct", "The other invoice is the right one", right)
    ledger_db.correct(R2, cid, "x1")
    v = ledger_db.view(A1, cid)
    assert v["current_b_ids"] == right and ledger_db.allocations()[right[0]] == cid
    assert wrong[0] not in ledger_db.allocations()


def test_original_decider_and_challenger_cannot_review_or_correct(ledger_db, truth):
    row = pick(ledger_db, truth, "ambiguous", "in_review")
    cid = row["case_id"]
    ledger_db.review(R1, cid, "r0", "match", "First review by reviewer A", truth[row["a_id"]]["b_ids"])
    challenged(ledger_db, row)
    with pytest.raises(SeparationViolation):
        ledger_db.review(R1, cid, "r1", "uphold", "My own match is fine")
    with pytest.raises(SeparationViolation):
        ledger_db.correct(R1, cid, "x1")
    with pytest.raises(RoleViolation):
        ledger_db.correct(OWNER[row["customer_id"]], cid, "x2")
    with pytest.raises(RoleViolation):
        ledger_db.review(A2, cid, "r2", "uphold", "Analysts do not rule on challenges")
    assert ledger_db.view(A1, cid)["state"] == "challenged"


def test_second_challenge_needs_a_new_reviewer(ledger_db, truth):
    row = pick(ledger_db, truth, "exact", "matched")
    cid = challenged(ledger_db, row)
    ledger_db.review(R1, cid, "r1", "uphold", "Reference and amount agree")
    challenged(ledger_db, row, "c2")
    with pytest.raises(SeparationViolation):
        ledger_db.review(R1, cid, "r2", "uphold", "I already ruled on this")
    assert ledger_db.review(R2, cid, "r3", "uphold", "Second reviewer agrees")["state"] == "upheld"


def test_high_value_correction_needs_a_second_reviewer(ledger_db, truth):
    row = pick(ledger_db, truth, "exact", "matched", high=True)
    cid = challenged(ledger_db, row)
    ledger_db.review(R1, cid, "r1", "correct", "Withdraw this match", [])
    with pytest.raises(SeparationViolation, match="second reviewer"):
        ledger_db.correct(R1, cid, "x1")
    assert ledger_db.correct(R2, cid, "x2")["state"] == "corrected"


def test_same_challenge_twice_is_one_challenge(ledger_db, truth):
    row = pick(ledger_db, truth, "exact", "matched")
    who, cid = OWNER[row["customer_id"]], row["case_id"]
    first = ledger_db.challenge(who, cid, "k", "other", "note")
    again = ledger_db.challenge(who, cid, "k", "other", "note")
    other_key = ledger_db.challenge(who, cid, "k2", "other", "note")
    assert again["replayed"] and again["event_id"] == first["event_id"] == other_key["event_id"]
    assert other_key["already_open"]
    with pytest.raises(ActionKeyConflict):
        ledger_db.challenge(who, cid, "k", "other", "a different note")
    assert ledger_db.outcome_counts()["challenged"] == 1


def test_correct_twice_has_one_effect(ledger_db_with_wrong_matches, truth):
    ledger_db = ledger_db_with_wrong_matches
    cid = challenged(ledger_db, pick(ledger_db, truth, "lookalike", "matched"))
    ledger_db.review(R1, cid, "r1", "correct", "Wrong company", [])
    one, two = ledger_db.correct(R2, cid, "x"), ledger_db.correct(R2, cid, "x")
    assert two["replayed"] and one["event_id"] == two["event_id"] and ledger_db.db.count("corrections") == 1
    with pytest.raises(InvalidState):
        ledger_db.correct(R2, cid, "another-key")


def test_tenant_and_customer_isolation(ledger_db, truth):
    row = pick(ledger_db, truth, "exact", "matched")
    stranger = next(i for c, i in OWNER.items() if c != row["customer_id"])
    for call in (lambda: ledger_db.view(identify("u-hosp-1"), row["case_id"]),
                 lambda: ledger_db.list(identify("u-hosp-1")),
                 lambda: ledger_db.view(stranger, row["case_id"]),
                 lambda: ledger_db.challenge(stranger, row["case_id"], "k", "other")):
        with pytest.raises(TenantViolation):
            call()
    mine = ledger_db.list(stranger)
    assert mine and {r["customer_id"] for r in mine} == {stranger.customer_id}
    with pytest.raises(NotFound):
        ledger_db.view(A1, "CASE-999999")


def test_a_match_must_balance_and_cannot_take_a_used_settlement(ledger_db, truth):
    row = pick(ledger_db, truth, "ambiguous", "in_review")
    cid = row["case_id"]
    held = next(b for b, c in ledger_db.allocations().items() if c != cid and ledger_db.db.one(
        "SELECT 1 FROM feed_records WHERE record_id = ? AND customer_id = ?", (b, row["customer_id"])))
    with pytest.raises(InvalidState, match="already matched"):
        ledger_db.review(A1, cid, "r1", "match", "Take a used one", [held])
    both = [c["record_id"] for c in ledger_db.matches(cid)[0]["evidence"]["candidates"]]
    with pytest.raises(InvalidRequest, match="add up"):
        ledger_db.review(A1, cid, "r2", "match", "Take both copies", both)
    with pytest.raises(InvalidRequest, match="not a settlement"):
        ledger_db.review(A1, cid, "r3", "match", "Unknown record", ["STL-999999"])
    assert ledger_db.db.count("matches") == 424


def test_missing_feed_b_marks_unresolved(db, truth):
    pipeline.load_feeds(db, paths.FEEDS, "2027-01-04T09:00:00Z", "A")
    cases = Cases(db)
    cases.run_matching()
    out = cases.outcome_counts()
    assert out["matched_automatically"] == 0 and out["unresolved_cases"] == out["cases"] == 424
    assert out["unresolved_value_minor"] == out["total_value_minor"] > 0
    pipeline.load_feeds(db, paths.FEEDS, "2027-01-05T09:00:00Z", "B")
    assert cases.run_matching()["rematched"] == 424
    v = cases.view(A1, pick(cases, truth, "exact", "matched")["case_id"])
    assert [d["reason"] for d in v["decisions"]] == ["feed_b_missing", "rule_reference_amount"]
    assert cases.run_matching() == {"opened": 0, "rematched": 0}


def test_restart_mid_review_recovers_state_from_the_log(ledger_db_with_wrong_matches, truth):
    ledger_db = ledger_db_with_wrong_matches
    cid = challenged(ledger_db, pick(ledger_db, truth, "lookalike", "matched"))
    ledger_db.review(R1, cid, "r1", "correct", "Wrong company", [])
    path = ledger_db.db.path
    ledger_db.db.close()
    db = pipeline.open_store(path)
    cases = Cases(db)
    assert cases.view(A1, cid)["state"] == "correction_approved"
    assert cases.review(R1, cid, "r1", "correct", "Wrong company", [])["replayed"]
    assert cases.correct(R2, cid, "x1")["state"] == "corrected"
    stamps = [e["ts"] for e in cases.view(A1, cid)["events"]]
    assert stamps == sorted(stamps) and len(set(stamps[1:])) == 3
    db.close()


def test_failed_step_leaves_nothing_behind(ledger_db, truth, monkeypatch):
    from meridian.core import events
    row = pick(ledger_db, truth, "ambiguous", "in_review")
    real = events.append

    def fail(*a, **k):
        raise OSError("disk full")
    monkeypatch.setattr(events, "append", fail)
    with pytest.raises(OSError, match="disk full"):
        ledger_db.review(A1, row["case_id"], "r1", "match", "Closest date", truth[row["a_id"]]["b_ids"])
    assert len(ledger_db.matches(row["case_id"])) == 1
    monkeypatch.setattr(events, "append", real)
    done = ledger_db.review(A1, row["case_id"], "r1", "match", "Closest date", truth[row["a_id"]]["b_ids"])
    assert done["state"] == "resolved" and not done["replayed"]


def test_personal_details_are_removed_before_storage(ledger_db, truth):
    row = pick(ledger_db, truth, "exact", "matched")
    note = "Call me on +1 (415) 555-0133 or ana@example.org, card 4111 1111 1111 1111, IBAN DE89 3704 0044 0532 0130 00"
    ledger_db.challenge(OWNER[row["customer_id"]], row["case_id"], "k", "other", note)
    stored = ledger_db.view(A1, row["case_id"])["events"][-1]["payload"]["note"]
    for secret in ("555", "ana@", "4111", "3704"):
        assert secret not in stored
    assert redact("Invoice INV-260013-001 for $1,250.00 on 2027-01-12") == \
        "Invoice INV-260013-001 for $1,250.00 on 2027-01-12"


@pytest.mark.parametrize("note", ["acct 12345678", "my account is 55779911", "555-0133", "cuenta 4455 6677",
                                  "tarjeta terminada en 4242", "llame al teléfono 5550133", "acct123456789",
                                  "4111/1111/1111/1111", "card:4111111111111111USD"])
def test_short_account_and_phone_numbers_are_removed_too(note):
    assert "[number removed]" in redact(note) and not any(ch.isdigit() for ch in redact(note))


@pytest.mark.parametrize("note", ["paid $12,500.00 on 2027-01-12", "invoice 260013", "two of 12 payments"])
def test_amounts_dates_and_invoice_numbers_stay(note):
    assert redact(note) == note


@pytest.mark.parametrize("kw", [{"reason": "because"}, {"reason": "other", "lang": "fr"},
                                {"reason": "other", "note": "x" * 501}])
def test_invalid_challenge(ledger_db, truth, kw):
    row = pick(ledger_db, truth, "exact", "matched")
    with pytest.raises(InvalidRequest):
        ledger_db.challenge(OWNER[row["customer_id"]], row["case_id"], "k", **kw)


A_HEAD = "record_id,customer_id,booked_on,amount,currency,reference,payee\n"
B_HEAD = "record_id,customer_id,booked_on,gross,fee,currency,reference,payee\n"
TS = "2027-01-05T09:00:00Z"


def add(cases, feed, line):
    from meridian.stages import s23_feeds
    head = A_HEAD if feed == "A" else B_HEAD
    assert s23_feeds.import_feed(cases.db, feed, head + line + "\n", cases.tenant, {"CUS-000003"}, TS)["accepted"] == 1


def test_new_payment_cannot_take_a_settlement_a_person_already_used(db):
    cases = Cases(db)
    add(cases, "A", "BNK-000001,CUS-000003,2027-01-06,125.00,USD,,MAPLE KITCHENS")
    cases.run_matching()
    add(cases, "B", "STL-000001,CUS-000003,2027-01-05,125.00,0.00,USD,INV-9,Maple Kitchens Ltd")
    cases.review(A1, "CASE-000001", "r1", "match", "Same amount, one day apart", ["STL-000001"])
    add(cases, "A", "BNK-000002,CUS-000003,2027-01-05,125.00,USD,INV-9,MAPLE KITCHENS")
    cases.run_matching()
    v = cases.view(A1, "CASE-000002")
    assert v["state"] == "in_review" and v["original_decision"]["reason"] == "settlement_already_used"
    assert v["current_b_ids"] == [] and cases.allocations() == {"STL-000001": "CASE-000001"}


def test_late_settlement_already_used_does_not_reopen_another_case(db):
    cases = Cases(db)
    add(cases, "A", "BNK-000001,CUS-000003,2027-01-06,125.00,USD,,MAPLE KITCHENS")
    add(cases, "A", "BNK-000002,CUS-000003,2027-01-05,125.00,USD,INV-9,MAPLE KITCHENS")
    cases.run_matching()
    add(cases, "B", "STL-000001,CUS-000003,2027-01-05,125.00,0.00,USD,INV-9,Maple Kitchens Ltd")
    cases.review(A1, "CASE-000001", "r1", "match", "Same amount, one day apart", ["STL-000001"])
    assert cases.run_matching()["rematched"] == 0
    assert cases.view(A1, "CASE-000002")["state"] == "exception"


def test_an_approved_correction_that_cannot_apply_can_be_ruled_on_again(db):
    cases = Cases(db)
    for n in (1, 2):
        add(cases, "B", f"STL-00000{n},CUS-000003,2027-01-05,125.00,0.00,USD,INV-{n},Maple Kitchens Ltd")
        add(cases, "A", f"BNK-00000{n},CUS-000003,2027-01-05,125.00,USD,INV-{n},MAPLE KITCHENS")
    add(cases, "B", "STL-000003,CUS-000003,2027-01-05,125.00,0.00,USD,INV-3,Maple Kitchens Ltd")
    cases.run_matching()
    for n in (1, 2):
        cid = f"CASE-00000{n}"
        cases.challenge(OWNER["CUS-000003"], cid, f"c{n}", "wrong_payment")
        cases.review(R1, cid, f"r{n}", "correct", "It belongs to the third invoice", ["STL-000003"])
    cases.correct(R1, "CASE-000001", "x1")
    with pytest.raises(InvalidState, match="already matched"):
        cases.correct(R1, "CASE-000002", "x2")
    cases.review(R1, "CASE-000002", "again", "uphold", "The third invoice went to another payment")
    v = cases.view(A1, "CASE-000002")
    assert v["state"] == "upheld" and v["current_b_ids"] == ["STL-000002"]


def test_a_correction_must_change_something(ledger_db, truth):
    row = pick(ledger_db, truth, "exact", "matched")
    cid = challenged(ledger_db, row)
    with pytest.raises(InvalidRequest, match="current match"):
        ledger_db.review(R1, cid, "r1", "correct", "Same record again", ledger_db.view(A1, cid)["current_b_ids"])


def test_a_request_for_a_person_is_seen_and_answered(ledger_db, truth):
    row = pick(ledger_db, truth, "exact", "matched")
    cid, owner = row["case_id"], OWNER[row["customer_id"]]
    with pytest.raises(InvalidState):
        ledger_db.answer(A1, cid, "a0", "Nobody asked yet")
    ledger_db.escalate(owner, cid, "e1", "es")
    assert [r["case_id"] for r in ledger_db.list(A1) if r["wants_person"]] == [cid]
    with pytest.raises(RoleViolation):
        ledger_db.answer(owner, cid, "a1", "I answer myself")
    ledger_db.answer(A1, cid, "a2", "We checked it. Call 415-555-0133 with questions.")
    seen = ledger_db.view(owner, cid)
    assert not seen["escalated"] and seen["state"] == "matched"
    assert seen["events"][-1]["payload"] == {"message": "We checked it. Call [number removed] with questions."}
    assert "actor" not in seen["events"][-1]
    assert not any(r["wants_person"] for r in ledger_db.list(A1))


def test_reasons_written_by_reviewers_are_redacted_too(ledger_db, truth):
    cid = pick(ledger_db, truth, "ambiguous", "in_review")["case_id"]
    ledger_db.review(A1, cid, "r1", "no_match", "Asked ana@example.org about card 4111 1111 1111 1111")
    assert not any(x in str(ledger_db.view(A1, cid)) for x in ("ana@", "4111"))


@pytest.mark.parametrize("key", ["ana@example.org", "4111111111111111", "two words", ""])
def test_action_keys_cannot_carry_personal_details(ledger_db, truth, key):
    row = pick(ledger_db, truth, "exact", "matched")
    with pytest.raises(ValueError, match="action_key"):
        ledger_db.challenge(OWNER[row["customer_id"]], row["case_id"], key, "other")
