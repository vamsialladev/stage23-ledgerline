"""The business case, recomputed by hand from the demo's own inputs."""

import pytest


@pytest.fixture(scope="module")
def case(demo_run):
    return demo_run[0]["results"]["business_case"]


def test_routing_todays_model_saves_cash_and_changes_no_match(case):
    x = case["options"]["route_today"]
    # 60,000 payments, 324 of 424 never reach the model, 20 cents each.
    assert x["monthly_cash_minor"] == round(60_000 * 324 / 424 * 20)
    assert x["monthly_time_minor"] == 0 and x["extra_wrong_matches_per_month"] == 0


def test_gate_is_stated_on_the_leftovers_and_not_on_all_payments(case):
    g = case["gates"]
    share = 100 / 424
    extra = 65 * share
    assert g["cash_break_even_pp_all"] == round(extra / 200 * 100, 1) == 7.7
    assert g["cash_break_even_per_100_leftovers"] == round(extra / 200 * 100 / share, 1) == 32.5
    assert g["low_case_per_100_leftovers"] < g["cash_break_even_per_100_leftovers"] < g["planned_per_100_leftovers"]


def test_wrong_matches_are_charged_to_every_option_that_uses_the_new_model(case):
    for name, x in case["options"].items():
        charged = x["monthly_total_minor"] - x["monthly_after_wrong_matches_minor"]
        assert abs(charged - x["monthly_wrong_match_cost_minor"]) <= 1
        assert (charged == 0) == (name == "route_today"), name


def test_one_time_costs_add_up(case):
    o = case["one_time"]
    assert case["shadow_test"]["total_minor"] == o["validation_minor"] + o["shadow_model_calls_minor"]
    assert case["options"]["selective_planned"]["one_time_minor"] == \
        case["shadow_test"]["total_minor"] + o["integration_minor"]
    assert case["options"]["route_both"]["one_time_minor"] == \
        case["options"]["selective_planned"]["one_time_minor"] + o["routing_minor"]


def test_path_to_break_even_adds_its_levers(case, demo_run):
    path = case["path_to_break_even"]
    assert path["gap_minor"] == -demo_run[0]["results"]["book"]["operating_result_minor"]
    assert path["total_minor"] == sum(x["monthly_minor"] for x in path["levers"])


def test_book_at_measured_rates_is_worse(case, demo_run):
    planned = demo_run[0]["results"]["book"]["operating_result_minor"]
    assert case["at_measured_rates"]["operating_result_minor"] < planned


def test_every_option_against_figures_worked_out_by_hand(case):
    """Worked from the planning rates: 60,000 payments, $2.00 a match, $3.00 a failure, $0.20 and $0.65 a try.

    Leftovers are 100 of 424 payments, so running the new model on them adds 60,000 x 100/424 x $0.65 = $9,198.11.
    Wrong matches use v1.1's held-out rate (D-31): 84 more than today's matcher in 8,660 held-out payments, or
    9.70 per 1,000. That is 581.99 a month at $26.10 each = $15,189.84. Each "after" is its total minus that.
    """
    expected = {  # cash, time, total, after wrong matches, one-time, payback after wrong matches
        "route_today": (916981, 0, 916981, 916981, 560000, 0.6),
        "launch_planned": (-1620000, 1620000, 0, -1518984, 4000000, None),
        "selective_planned": (160189, 1620000, 1780189, 261205, 4849057, 18.6),
        "selective_low": (-319811, 900000, 580189, -938795, 4849057, None),
        "route_both": (1360189, 1620000, 2980189, 1461205, 5409057, 3.7)}
    for name, want in expected.items():
        x = case["options"][name]
        assert (x["monthly_cash_minor"], x["monthly_time_minor"], x["monthly_total_minor"],
                x["monthly_after_wrong_matches_minor"], x["one_time_minor"],
                x["payback_after_wrong_matches_months"]) == want, name


def test_shadow_test_and_onboarding_against_figures_worked_out_by_hand(case):
    # 60,000 x 100/424 x 48/52 months = 13,062 payments at $0.65, plus $12,000 of validation.
    assert case["shadow_test"]["total_minor"] == 849057 + 1200000
    # 521 sign-ups in 12 weeks is 188.1 a month. Ten points keeps 18.8 more, each worth $33.00 a month.
    # 8% leave each month.
    stock = total = 0.0
    for _ in range(12):
        stock = stock * 0.92 + 521 / 12 * 52 / 12 * 0.10
        total += stock * 3300
    assert case["onboarding"]["first_year_minor"] == pytest.approx(total, abs=1)
    assert case["wrong_match"]["handling_cost_minor"] == 2610


def test_pages_show_the_report_figures(case, demo_run):
    from meridian.web.pages import Site
    r = demo_run[0]["results"]
    page = Site(static=True).business_case(r)
    row = page.split("New model on leftovers, planning rates</th>")[1].split("</tr>")[0]
    assert row.index("+$1,602") < row.index("+$16,200") < row.index("+$17,802") < row.index("+$2,612")
    assert "18.6 months" in row and "2.7 months" not in row
    assert "do not ship" in page and "not measured yet" in page
    a = r["comparison"]["assumptions"]
    text = Site(static=True).compare(a, r["comparison"], {"scenario_id": "S", "parent_id": None}, r["sensitivity"],
                                     r["matching"], r["ledger_spread"])
    assert "breaks even at $0.65 an attempt. A pilot opens at $0.59" in text


def test_onboarding_plan_is_registered_before_any_result(demo_run):
    from meridian.stages import s23_pipeline as pipeline
    db = pipeline.open_store(demo_run[2])
    try:
        rows = {x["experiment_id"]: x for x in db.rows("SELECT * FROM experiments")}
        plan = demo_run[0]["results"]["onboarding_plan"]
        assert rows[plan["experiment_id"]]["status"] == "registered"
    finally:
        db.close()
