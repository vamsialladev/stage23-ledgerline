"""Acceptance checks and the arithmetic behind the decision. Expected values were worked out by hand."""

from __future__ import annotations

import pytest

from meridian.stages import s23_economics as econ
from meridian.stages import s23_scenarios


def test_acceptance_equal_contribution_hold(assumptions):
    r = econ.compare(assumptions)
    # 4,250 x $2 - 5,000 x $0.20 - 750 x $3 and 4,700 x $2 - 5,000 x $0.65 - 300 x $3
    assert r["baseline"]["contribution_minor"] == 525_000 and r["candidate"]["contribution_minor"] == 525_000
    assert (r["baseline"]["successes"], r["candidate"]["successes"]) == (4250, 4700)
    assert r["verdict"] == "hold" and r["recommendation"] == "Hold the upgrade"


def test_acceptance_cheaper_candidate_pilot(assumptions):
    r = econ.compare({**assumptions, "candidate_cost_per_attempt_minor": 20})
    assert r["candidate"]["contribution_minor"] == 750_000
    assert r["recommendation"] == "Run a limited pilot, subject to quality checks"


@pytest.mark.parametrize(("change", "verdict"), [
    ({}, "hold"),                                                  # the planning rates
    ({"candidate_cost_per_attempt_minor": 20}, "limited_pilot"),   # a cheaper new model
    ({"candidate_cost_per_attempt_minor": 20, "price_per_success_minor": 0}, "rework_both")])  # and no price
def test_three_verdicts(assumptions, change, verdict):
    """The three answers the comparison can give, from the simplest change that leads to each."""
    assert econ.compare({**assumptions, **change})["verdict"] == verdict


def test_break_even_points(assumptions):
    be = econ.compare(assumptions)["break_even"]
    # 0.20 + 0.09 x (2 + 3) = 0.65; 0.45 / 0.09 - 2 = 3.00; 0.45 / 5 = 9 points; low end of lift 7.81 -> 0.59
    assert be == {"candidate_cost_minor": 65.0, "pilot_trigger_cost_minor": 59, "rework_minor": 300.0, "lift_pp": 9.0}


@pytest.mark.parametrize(("cost", "verdict", "why"), [
    (59, "limited_pilot", "even at the low end"), (60, "hold", "could vanish"), (64, "hold", "could vanish"),
    (65, "hold", "does not increase"), (66, "hold", "does not increase")])
def test_verdict_flips_exactly_at_the_pilot_trigger(assumptions, cost, verdict, why):
    r = econ.compare({**assumptions, "candidate_cost_per_attempt_minor": cost})
    assert r["verdict"] == verdict and why in r["why"]
    assert (cost <= r["break_even"]["pilot_trigger_cost_minor"]) == (verdict == "limited_pilot")


def test_noise_and_margin_block_a_pilot(assumptions):
    small = {**assumptions, "candidate_cost_per_attempt_minor": 20, "cases_per_arm": 50}
    assert econ.compare(small)["why"] == "The quality gain is within the noise."
    strict = {**assumptions, "candidate_cost_per_attempt_minor": 20, "minimum_margin_bp": 9000}
    assert econ.compare(strict)["why"] == "The candidate misses the minimum margin."


def test_zero_successes_give_an_undefined_unit_value_not_zero():
    r = econ.arm(100, 0, 200, 20, 300)
    assert r["contribution_per_success_minor"] is None and "undefined" in r["contribution_per_success_reason"]
    assert r["margin_bp"] is None and r["contribution_minor"] == -32_000


@pytest.mark.parametrize("bad", [{"cases_per_arm": 0}, {"baseline_success_bp": 10001}, {"price_per_success_minor": 2.5},
                                 {"price_per_success_minor": "200"}, {"price_per_success_minor": True},
                                 {"rework_per_failure_minor": -1}, {"unknown": 1}])
def test_invalid_assumption_is_refused(assumptions, bad):
    with pytest.raises(econ.InvalidAssumption):
        econ.compare({**assumptions, **bad})


def test_rounding_is_half_away_from_zero_once():
    assert [econ.cents(x) for x in (0.5, -0.5, 1.5, 2.5, 0.49)] == [1, -1, 2, 3, 0]


def test_book_adds_up_and_shows_the_overhead_gap(assumptions):
    b = econ.book(assumptions)
    assert b["monthly_cases"] == assumptions["monthly_cases"] == 60_000
    for total, part in (("revenue_minor", "revenue_minor"), ("contribution_minor", "contribution_minor"),
                        ("support_minor", "support_minor")):
        assert b[total] == sum(p[part] for p in b["plans"])
    # Usage 420 x $42, subscription 110 x $251, enterprise 14 x $1,260; support 3,780 + 7,150 + 5,880
    assert (b["contribution_minor"], b["support_minor"]) == (6_289_000, 1_681_000)
    assert b["operating_result_minor"] == 6_289_000 - 1_681_000 - 6_500_000 == -1_892_000
    assert b["break_even_monthly_cases"] == 84_636


def test_premium_gain_is_a_price_gain_not_a_model_gain(assumptions):
    p = econ.premium_case(assumptions)
    # 14 customers x 1,200 cases x (0.94 x 2.40 - 0.65 - 0.18 - 1.05)
    assert p["monthly_gain_minor"] == 631_680
    assert p["gain_from_model_alone_minor"] == 0 and p["gain_from_price_alone_minor"] == 571_200
    assert p["customers_asked"] == 0


def test_sensitivity_shows_which_assumption_moves_the_verdict(assumptions):
    s = econ.sensitivity(assumptions)
    moves = {row["key"]: row["changes_verdict"] for row in s["one_way"]}
    assert not moves.pop("price_per_success_minor"), "a price of $1.50 to $2.50 does not justify the model by itself"
    assert len(moves) == 3 and all(moves.values())
    here = next(r for r in s["grid"] if r["rework_minor"] == 300)["cells"]
    assert {c["candidate_cost_minor"]: c["delta_minor"] for c in here}[65] == 0


@pytest.mark.parametrize("sid", ["07", "08", "09"])
def test_scenarios_07_08_09(sid):
    r = s23_scenarios.run(sid)
    assert r["passed"], r["differences"]
    assert r["baseline_unchanged"] and r["recovery"] and r["customer_impact"]


def test_scenario_reports_a_difference_instead_of_hiding_it(monkeypatch):
    wrong = s23_scenarios.fixture("09")
    wrong["expected"]["cost_of_matching_minor"] = 1
    monkeypatch.setattr(s23_scenarios, "fixture", lambda _: wrong)
    r = s23_scenarios.run("09")
    assert not r["passed"] and r["differences"]["cost_of_matching_minor"] == {"expected": 1, "observed": 212_500}
