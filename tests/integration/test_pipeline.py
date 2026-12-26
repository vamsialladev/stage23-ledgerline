from __future__ import annotations

import json

import pytest

from meridian.stages import s23_cohorts, s23_experiment, s23_pipeline
from meridian.stages.s23_config import benchmarks, config


def tree(root):
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob("*.json")}


def test_reset_then_demo_gives_identical_files(demo_run, tmp_path, monkeypatch):
    monkeypatch.setenv("MERIDIAN_OUT", str(tmp_path))
    s23_pipeline.demo(tmp_path / "again.db")
    s23_pipeline.demo(tmp_path / "again.db")
    assert tree(tmp_path) == tree(demo_run[1])


def test_committed_reports_match_the_code(demo_run):
    """A number in a document cites a committed report, so the committed report must be what the code produces."""
    from meridian import paths
    for rel, raw in tree(demo_run[1]).items():
        if rel.startswith("reports/"):
            assert (paths.ROOT / rel).read_bytes() == raw, f"{rel} is stale: run `python -m meridian demo`"


def test_weak_week4_retention_segmented(demo_run):
    r = demo_run[0]["results"]
    c = r["cohorts"]
    assert c["registrations_per_week"][-1] > 2 * c["registrations_per_week"][0]
    s = c["segments"]
    assert s["selfserve"]["week4"]["rate"] < 0.35 < 0.6 < s["midmarket"]["week4"]["rate"]
    assert c["largest_loss_segment"] == "selfserve" and s["selfserve"]["share_of_loss"] > 0.9
    assert sum(x["lost_by_week4"] for x in s.values()) == c["lost_by_week4"]
    plan = r["onboarding_plan"]
    assert "guided bank-feed" in plan["question"] and plan["sample_per_arm"] > 300
    text = json.dumps(r).lower()
    assert "no customer interviews were held" in text
    assert not any(w in text for w in ("customers told us", "interviewees", "in interviews"))


def test_retention_counts_only_cohorts_seen_long_enough():
    rows = s23_cohorts.generate(1)
    curve = s23_cohorts.report(rows)["segments"]["selfserve"]["curve"]
    assert curve[4]["cohorts_observed"] == 12 and curve[8]["cohorts_observed"] == 8
    assert s23_cohorts.wilson(0, 0) is None


def test_experiment_refuses_unregistered_or_changed_plan(db, assumptions):
    zero = {"false_matches": 0, "high_value_false_matches": 0}
    seen = {"baseline": zero, "candidate": zero}
    plan = s23_experiment.matcher_plan(7, 500)
    with pytest.raises(s23_experiment.PlanError, match="register"):
        s23_experiment.run_matcher(db, plan, assumptions, seen)
    s23_experiment.register(db, plan, "2027-01-04T09:00:00Z")
    changed = {**plan, "decision_rule": "ship if it looks good"}
    with pytest.raises(s23_experiment.PlanError, match="changed"):
        s23_experiment.run_matcher(db, changed, assumptions, seen)
    with pytest.raises(s23_experiment.PlanError, match="different plan"):
        s23_experiment.register(db, changed, "2027-01-04T09:00:00Z")
    out = s23_experiment.run_matcher(db, plan, assumptions, seen)
    for arm in out["arms"].values():
        assert arm["successes"] + arm["failed_cases"] == 500 and arm["interval"][0] < arm["success_rate"]
    with pytest.raises(s23_experiment.PlanError, match="missing"):
        s23_experiment.register(db, {"experiment_id": "EXP-1"}, "2027-01-04T09:00:00Z")


def test_experiment_result_keeps_its_guardrails_and_still_says_do_not_ship(demo_run):
    """v1.0 failed both wrong-match limits. v1.1 with the twin control passes them on this ledger, which holds none of
    the held-out shapes. The money interval still straddles zero, so the answer is unchanged."""
    x = demo_run[0]["results"]["experiment"]
    lo, hi = x["contribution_difference_interval_minor"]
    assert lo < 0 < hi and x["decision"] == "do not ship"
    assert [g["passed"] for g in x["guardrails"]] == [True, True, True, None]
    assert x["decision_reasons"] == ["the interval for the contribution difference is not above zero"]


def test_business_case_separates_time_from_cash(demo_run):
    b = demo_run[0]["results"]["business_case"]
    for o in b["options"].values():
        parts = o["monthly_revenue_minor"] + o["monthly_time_minor"] - o["monthly_extra_cost_minor"]
        assert abs(parts - o["monthly_total_minor"]) <= 1
        assert abs(o["monthly_total_minor"] - o["monthly_time_minor"] - o["monthly_cash_minor"]) <= 1
        assert abs(o["monthly_total_minor"] - o["monthly_wrong_match_cost_minor"]
                   - o["monthly_after_wrong_matches_minor"]) <= 1
    assert b["options"]["selective_low"]["monthly_after_wrong_matches_minor"] < 0
    assert b["options"]["launch_planned"]["monthly_total_minor"] == 0
    assert b["options"]["launch_planned"]["payback_months"] is None
    assert b["problem"]["monthly_rework_minor"] == 9000 * 300


def test_public_benchmarks_are_cited(demo_run):
    ops = config()["operations"]
    b = benchmarks()
    assert ops["wage_minor_per_hour"] == round(b[ops["wage_benchmark"]]["value"]["hourly"] * 100)
    share = b[ops["loading_benchmark"]]["value"]
    ratio = share["total_compensation_per_hour"] / share["wages_per_hour"]
    assert abs(ops["loaded_multiplier_bp"] / 10000 - ratio) < 0.001
    for key in (ops["wage_benchmark"], ops["loading_benchmark"], "ach_error_correction_time", "saas_cac_payback"):
        assert b[key]["url"].startswith("https://") and b[key]["verified"] and b[key]["accessed"]


def test_every_report_is_labelled(demo_run):
    for rel, raw in tree(demo_run[1]).items():
        if rel.startswith("reports/") and rel.split("/")[-1] not in (
                # A plan and a row count, not results. The scenarios hold a figure per case, checked by their own tests.
                "import.json", "onboarding_plan.json", "scenarios_observed.json"):
            assert "synthetic · " in raw.decode("utf-8"), rel
