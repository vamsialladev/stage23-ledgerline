"""HTML pages. The live app and the public snapshot use the same functions; `static=True` leaves out every form."""

from __future__ import annotations

import json
from html import escape
from typing import Any

from meridian.core.approvals import Identity
from meridian.core.money import fmt
from meridian.stages.s23_cases import CHALLENGE_REASONS, CHALLENGEABLE, OPEN_STATES
from meridian.stages.s23_config import customers, identities
from meridian.stages.s23_i18n import long_date, t

NAV = (("home", "Decision"), ("compare", "Compare models"), ("pricing", "Plans and retention"),
       ("business-case", "Business case"), ("inbox", "Inbox"))
OPTION_ORDER = ("route_today", "route_both", "selective_planned", "selective_ledger", "selective_low", "launch_planned",
                "launch_ledger")
ROUTES = {"auto_matched": "Matched automatically", "analyst_review": "Analyst review", "exception": "Exception",
          "analyst_matched": "Matched by an analyst", "analyst_no_match": "No match, says an analyst"}
REASONS = {
    "rule_reference_amount": "Reference and amount are the same",
    "rule_reference_net_of_fee": "Same reference; the difference is the processor's fee",
    "rule_reference_split": "Same reference; the parts add up", "rule_reversal": "Reversal with the same reference",
    "duplicate_bank_line": "The bank line appears twice", "reversal_without_settlement": "Reversal with no settlement",
    "score_above_threshold": "Amount, date and payee agree", "score_uncertain": "Amount agrees, payee is unclear",
    "settlement_already_used": "The settlement was already used for another payment",
    "two_plausible_matches": "Two settlements fit equally well", "only_poor_matches": "Nothing close enough",
    "possible_split_payment": "Two settlements add up to it", "no_settlement_found": "No settlement in the file",
    "feed_b_missing": "The settlement file has not arrived", "analyst_decision": "Decided by a person",
    "twin_payee_in_file": "Two payees differ only by legal suffix"}
STATES = {"matched": "Matched", "in_review": "Needs review", "exception": "Exception", "resolved": "Matched by analyst",
          "duplicate_closed": "Duplicate, closed", "challenged": "Challenged", "correction_approved": "Correction approved",
          "corrected": "Corrected", "upheld": "Upheld"}
EVENTS = {"match_decided": "Matcher decided", "review_recorded": "Review recorded", "challenged": "Customer challenged",
          "corrected": "Correction applied", "escalated": "Customer asked for a person",
          "answered": "A person answered the customer"}


def esc(x: Any) -> str:
    return escape(str(x), quote=True)


def pct(x: float | None, places: int = 0) -> str:
    return "not available" if x is None else f"{x * 100:.{places}f}%"


def words(x: str) -> str:
    return esc(x.replace("_", " "))


class Site:
    def __init__(self, static: bool = False):
        self.static = static

    def url(self, page: str) -> str:
        if self.static:
            return "index.html" if page == "home" else f"{page.replace('/', '-')}.html"
        return "/" if page == "home" else f"/{page}"

    def csv_link(self, scenario_id: str) -> str:
        return "data/comparison.csv" if self.static else f"/compare.csv?scenario={esc(scenario_id)}"

    def asset(self, name: str) -> str:
        return name if self.static else f"/static/{name}"

    def page(self, title: str, body: str, *, current: str = "", who: Identity | None = None, lang: str = "en",
             customer: bool = False) -> str:
        links = "".join(
            f'<li><a href="{self.url(k)}"{" aria-current=page" if k == current else ""}>{esc(v)}</a></li>'
            for k, v in NAV)
        if customer:
            nav, notice = "", esc(t(lang, "demo_note"))
        else:
            nav = f'<nav aria-label="Main"><ul>{links}</ul></nav>'
            notice = "Fictional company, synthetic data. No AI model is called: the \u201cnew model\u201d is simulated with " \
                "ordinary code, and its price is an assumption. " + (
                "This is a recorded example: it is read-only and its controls are simulated." if self.static
                else "Runs on this computer only. People are simulated.")
        persona = "" if self.static or customer else self._persona(who)
        return f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<title>{esc(title)} · Ledgerline</title>
<link rel="stylesheet" href="{self.asset('app.css')}">
<link rel="icon" href="data:,">
<script src="{self.asset('app.js')}" defer></script>
</head>
<body>
<a class="skip" href="#main">{'Ir al contenido' if lang == 'es' else 'Skip to content'}</a>
<header class="top"><div class="notice"><div class="wrap"><p>{notice}</p></div></div><div class="wrap"><div class="bar"><a class="brand" href="{self.url('home') if not customer else '#main'}">Ledgerline</a>{nav}{persona}</div></div></header>
<main id="main"><div class="wrap">
{body}
</div></main>
</body>
</html>
"""

    @staticmethod
    def _persona(who: Identity | None) -> str:
        opts = "".join(f'<option value="{i.user_id}"{" selected" if who and i.user_id == who.user_id else ""}>'
                       f'{esc(i.name)} ({esc(i.role)})</option>' for i in identities().values())
        return (f'<form class="inline" method="post" action="/session"><div><label for="persona">Viewing as</label>'
                f'<select id="persona" name="user_id">{opts}</select></div><button class="quiet">Switch</button></form>')

    # Decision ---------------------------------------------------------------------------------------------------

    @staticmethod
    def comparison_csv(a: dict[str, Any], c: dict[str, Any], scenario_id: str) -> str:
        keys = ("attempts", "successes", "failures", "revenue_minor", "attempt_cost_minor", "rework_cost_minor",
                "contribution_minor")
        rows = [("scenario", scenario_id, scenario_id), ("label", c["label"], c["label"]),
                *((k, a.get(k, ""), a.get(k, "")) for k in ("cases_per_arm", "price_per_success_minor",
                                                           "rework_per_failure_minor")),
                *((k, c["baseline"][k], c["candidate"][k]) for k in keys), ("verdict", "", c["verdict"])]
        return "line,current_model,new_model\n" + "".join(",".join(map(str, r)) + "\n" for r in rows)

    def home(self, r: dict[str, Any], ds: list[dict[str, Any]], who: Identity | None = None,
             stale: frozenset[str] = frozenset()) -> str:
        c, b, d = r["comparison"], r["business_case"], ds[0]
        p, w = b["problem"], b["options"]["selective_planned"]
        alts = "".join(f'<tr><th scope="row">{esc(a["name"])}</th><td data-label="Decision">'
                       f'{"Chosen" if a["chosen"] else "Not now"}</td>'
                       f'<td data-label="Why">{esc(a["reason"])}</td></tr>' for a in d["alternatives"])
        old = sorted(stale & {e for x in ds for e in x["evidence_ids"]})
        warning = (f'<p class="verdict"><strong>Some evidence is out of date.</strong> {esc(", ".join(old))} no longer '
                   'counts. Check the decision before you use it.</p>' if old else "")
        others = "".join(
            f'<h3>{esc(x["question"])}</h3><p><strong>{esc(x["recommendation"])}</strong> {esc(x["rationale"])}</p>'
            f'<p class="muted">Disagreement: {esc(x["dissent"])}</p>' for x in ds[1:])
        body = f"""<h1>Should we sell a more accurate model at a premium?</h1>
<p class="lead">Ledgerline matches bank payments to processor settlements. A new model matches more of them, but costs more than three times as much to run.</p>
<div class="verdict"><strong>{esc(d['recommendation'])}</strong><p>{esc(d['rationale'])}</p></div>
{warning}<dl class="facts">
<div><dt>Contribution, today's model</dt><dd>{fmt(c['baseline']['contribution_minor'], 0)}<small>per {c['baseline']['attempts']:,} cases</small></dd></div>
<div><dt>Contribution, new model</dt><dd>{fmt(c['candidate']['contribution_minor'], 0)}<small>per {c['candidate']['attempts']:,} cases</small></dd></div>
<div><dt>Manual rework today</dt><dd>{fmt(p['monthly_rework_minor'], 0)}<small>a month, {p['monthly_analyst_hours']} analyst hours</small></dd></div>
<div><dt>New model on leftovers only</dt><dd>{fmt(w['monthly_after_wrong_matches_minor'], 0)} to {fmt(w['monthly_total_minor'], 0)}<small>a month, depending on wrong matches. {fmt(w['monthly_cash_minor'], 0)} of it is cash</small></dd></div>
</dl>
<p class="label">synthetic · projected</p>
<h2>What we considered</h2>
<div class="scroll" tabindex="0" role="region" aria-label="Options"><table class="stack"><thead><tr><th scope="col">Option</th><th scope="col">Decision</th><th scope="col">Why</th></tr></thead><tbody>{alts}</tbody></table></div>
<h2>Who disagreed</h2><p>{esc(d['dissent'])}</p>
<h2>When we look again</h2><p>{esc(d['reopen_trigger'])}</p>
<h2>If a customer's payment is matched wrongly</h2><p>{esc(d['customer_impact'])}</p>
<h2>Who decides</h2>
<dl class="pairs"><dt>Recommended by</dt><dd>{esc(d['recommender'])}</dd><dt>Approved by</dt><dd>{esc(d['approver'])}</dd><dt>Runs it</dt><dd>{esc(d['operator'])}</dd><dt>Handles appeals</dt><dd>{esc(d['appeal_owner'])}</dd><dt>Next review</dt><dd>{esc(d['review_date'])}</dd><dt>Evidence</dt><dd>{esc(', '.join(d['evidence_ids']))}</dd></dl>
<h2>Two decisions that go with it</h2>{others}"""
        return self.page("Decision", body, current="home", who=who)

    # Comparison -------------------------------------------------------------------------------------------------

    def compare(self, a: dict[str, Any], c: dict[str, Any], scenario: dict[str, Any], sens: dict[str, Any],
                matching: dict[str, Any], spread: dict[str, Any], lookalikes: dict[str, Any] | None = None,
                who: Identity | None = None) -> str:
        be = c["break_even"]
        base = scenario["parent_id"] is None
        lines = [("Cases tried", "attempts", False), ("Settled correctly", "successes", False),
                 ("Needed a person", "failures", False), ("Revenue", "revenue_minor", True),
                 ("Model cost", "attempt_cost_minor", True), ("Rework cost", "rework_cost_minor", True),
                 ("Contribution", "contribution_minor", True)]

        def cell(arm: str, key: str, money: bool) -> str:
            v = c[arm][key]
            return fmt(v, 0) if money else f"{v:,}"
        rows = "".join(f'<tr{" class=total" if k == "contribution_minor" else ""}><th scope="row">{n}</th>'
                       f'<td class="num">{cell("baseline", k, m)}</td><td class="num">{cell("candidate", k, m)}</td></tr>'
                       for n, k, m in lines)
        ledger = "".join(
            f'<tr><th scope="row">{n}</th><td class="num">{matching["baseline"][k]}</td>'
            f'<td class="num">{matching["candidate"][k]}</td></tr>' for n, k in (
                ("Settled correctly, no person", "resolved"), ("Needed a person", "needs_person"),
                ("Matched wrongly", "false_matches")))
        n = matching["baseline"]["cases"]
        ceiling = matching["baseline"]["ceiling_cases"]
        tags = {"limited_pilot": "pilot", "hold": "hold", "rework_both": "rework both"}
        head = "".join(f'<th scope="col" class="num">{fmt(x["candidate_cost_minor"])}</th>' for x in sens["grid"][0]["cells"])
        grid = "".join(
            f'<tr><th scope="row">{fmt(g["rework_minor"])}</th>' + "".join(
                f'<td class="num{" on" if x["verdict"] == "limited_pilot" else ""}">{fmt(x["delta_minor"], 0)}'
                f'<br><span class="small">{tags[x["verdict"]]}</span></td>' for x in g["cells"]) + "</tr>"
            for g in sens["grid"])
        note = ("These are the baseline assumptions." if base else
                f'Your variant {esc(scenario["scenario_id"])}. The baseline has not changed.')
        body = f"""<h1>Same payments, two models</h1>
<p class="lead">Both models get the same workload. Contribution is what is left after paying for the model and for rework, before overhead.</p>
<div class="verdict"><strong>{esc(c['recommendation'])}</strong><p>{esc(c['why'].replace('The candidate', 'The new model'))} The new model's difference: {fmt(c['delta_minor'], 0)}.</p></div>
<p>{note}</p>
<div class="scroll" tabindex="0" role="region" aria-label="Contribution by model"><table><caption>Contribution by model (synthetic · projected)</caption><thead><tr><th scope="col">Line</th><th scope="col" class="num">Today's model</th><th scope="col" class="num">New model</th></tr></thead><tbody>{rows}</tbody></table></div>
<p><a href="{self.csv_link(scenario['scenario_id'])}" download>Download this comparison (CSV)</a></p>
{self._assumptions(a, base)}
<h2>What would change the answer</h2>
<ul><li>The new model breaks even at {_be(be['candidate_cost_minor'])} an attempt. A pilot opens at {fmt(be['pilot_trigger_cost_minor'])} or less, and only if it makes no more wrong matches than today's model.</li>
<li>At today's price it also breaks even if one failure costs {_be(be['rework_minor'])} to rework, or if it settles {be['lift_pp']} points more cases.</li></ul>
<div class="scroll" tabindex="0" role="region" aria-label="Cost against rework"><table><caption>Extra contribution per {a['cases_per_arm']:,} cases, by rework cost (rows) and new model's cost per attempt (columns). The success rates are the ones above. A gain still says hold if it could vanish at the low end of the quality range, or if the margin is under {a['minimum_margin_bp'] / 100:.0f}%. synthetic · projected</caption><thead><tr><th scope="col">Rework per failure</th>{head}</tr></thead><tbody>{grid}</tbody></table></div>
<h2>What we measured on our own ledger</h2>
<p>The rates above are planning assumptions. We also ran two matchers on {n} synthetic payments with known answers. Both are ordinary code. The new one stands in for the costlier model.</p>
<div class="scroll" tabindex="0" role="region" aria-label="Ledger results"><table><caption>{n} payments, both matchers (synthetic · measured)</caption><thead><tr><th scope="col">Result</th><th scope="col" class="num">Today's matcher</th><th scope="col" class="num">New matcher</th></tr></thead><tbody>{ledger}</tbody></table></div>
<ul><li>Plain rules decided {matching['baseline']['decided_by_rules']} of {n} before either model ran.</li>
<li>No matcher could pass {ceiling} of {n} ({pct(ceiling / n)}). In the rest the settlement is missing, or two are identical.</li>
{self._lookalike_story(lookalikes, spread)}
<li>On {spread['ledgers']} more ledgers with other mixes, the new matcher settled {spread['summary']['gain_pp']['min']} to {spread['summary']['gain_pp']['max']} points more, with the twin-payee control on both matchers.</li></ul>"""
        return self.page("Compare models", body, current="compare", who=who)

    @staticmethod
    def _lookalike_story(lk: dict[str, Any] | None, spread: dict[str, Any]) -> str:
        """v1.0 fell for all 6 planted lookalikes, v1.1 for 2 of them, and v1.1 failed the held-out shapes."""
        if not lk:
            return ""
        rep, ho = lk["reported_ledger"], lk["holdout"]
        cost = lk["twin_control_cost"]
        v11 = rep["candidate_v1_1"]
        return (f"<li>Six lookalike companies were planted to test the controls. New matcher v1.0 fell for "
                f"{rep['candidate_v1_0']['lookalikes_fallen_for']} of {rep['candidate_v1_0']['lookalikes']}, so the "
                "controls held it back.</li>"
                f"<li>Version 1.1 stopped {v11['lookalikes'] - v11['lookalikes_fallen_for']} of the {v11['lookalikes']} "
                f"and still fell for {v11['lookalikes_fallen_for']}. It was designed after seeing them, so that result is not "
                f"independent. On {ho['cases']} held-out lookalikes it had never seen, v1.1 fell for "
                f"{ho['fallen_for']['candidate_v1_1']}. Today's matcher fell for {ho['fallen_for']['baseline']}. "
                "So the controls still hold the launch.</li>"
                "<li>A twin-payee control sends any score-based match to a payee whose name differs from another "
                "payee's only by its legal suffix to an analyst, for both matchers. That is why the table shows no "
                f"wrong matches. Here it sent {cost['baseline']['extra_to_a_person']} more payments to a person for "
                f"today's matcher and {cost['candidate_v1_1']['extra_to_a_person']} for the new one.</li>")

    def _assumptions(self, a: dict[str, Any], base: bool) -> str:
        if self.static:
            return ('<div class="panel"><h2>Change the assumptions</h2><p>Editing is switched off in this recorded example. '
                    'Run the app locally to try your own numbers.</p></div>')
        fields = (("cases_per_arm", "Cases per model", 1, 1), ("baseline_success_bp", "Today's model, % settled", 100, 0.1),
                  ("candidate_success_bp", "New model, % settled", 100, 0.1),
                  ("price_per_success_minor", "Price per settled case, $", 100, 0.01),
                  ("baseline_cost_per_attempt_minor", "Today's model, $ per attempt", 100, 0.01),
                  ("candidate_cost_per_attempt_minor", "New model, $ per attempt", 100, 0.01),
                  ("rework_per_failure_minor", "Rework per failure, $", 100, 0.01))
        inputs = "".join(
            f'<div><label for="f-{k}">{esc(n)}</label><input id="f-{k}" name="{k}" type="number" inputmode="decimal" '
            f'min="0" step="{step}" data-scale="{scale}" value="{a[k] / scale:g}" required></div>'
            for k, n, scale, step in fields)
        reset = "" if base else '<a class="button quiet" href="/compare">Back to the baseline</a>'
        return (f'<form class="panel" data-api="/api/v1/stage23/scenarios" data-kind="scenario"><h2>Change the assumptions</h2>'
                f'<p>Your numbers are saved as a new variant. The baseline never changes.</p><div class="fields">{inputs}</div>'
                f'<button type="submit">Compare with these numbers</button> {reset}'
                f'<p role="status" aria-live="polite"></p></form>')

    # Plans and cohorts ------------------------------------------------------------------------------------------

    def pricing(self, r: dict[str, Any], who: Identity | None = None) -> str:
        b, p, co = r["book"], r["premium"], r["cohorts"]
        plans = [*b["plans"], p["proposed"]]
        cols = "".join(f'<th scope="col" class="num">{esc(x["name"])}</th>' for x in plans)

        def line(name: str, f, total: str = "") -> str:
            return (f'<tr><th scope="row">{name}</th>' + "".join(f'<td class="num">{f(x)}</td>' for x in plans)
                    + f'<td class="num">{total}</td></tr>')
        months = "".join([
            line("Customers", lambda x: f"{x['customers']:,}", f"{sum(x['customers'] for x in b['plans']):,}"),
            line("Cases a month", lambda x: f"{x['monthly_cases']:,}", f"{b['monthly_cases']:,}"),
            line("Revenue a month", lambda x: fmt(x["revenue_minor"], 0), fmt(b["revenue_minor"], 0)),
            line("Contribution a month", lambda x: fmt(x["contribution_minor"], 0), fmt(b["contribution_minor"], 0)),
            line("Support a month", lambda x: fmt(x["support_minor"], 0), fmt(b["support_minor"], 0)),
            line("Contribution per settled case", lambda x: fmt(round(x["contribution_per_resolved_case_minor"]))),
            line("Cost to win one kept customer", lambda x: fmt(x["acquisition_per_retained_customer_minor"], 0)),
            line("Months to earn it back", lambda x: x["payback_months"] or "not available"),
            line("Leave each month, after week four", lambda x: pct(x["monthly_churn_bp"] / 10000))])
        seg = co["segments"]
        rows = "".join(
            f'<tr><th scope="row">{esc(s["name"])}</th><td class="num" data-label="Signed up">{s["registrations"]}</td>'
            f'<td class="num" data-label="First statement">{s["activation"]["numerator"]} ({pct(s["activation"]["rate"])})</td>'
            f'<td class="num" data-label="Active in week four">{s["week4"]["numerator"]} ({pct(s["week4"]["rate"])})</td>'
            f'<td class="num" data-label="95% range">{pct(s["week4"]["interval"][0])} to {pct(s["week4"]["interval"][1])}</td>'
            f'<td class="num" data-label="Lost">{s["lost_by_week4"]}</td></tr>' for s in seg.values())
        x = r["onboarding_plan"]
        body = f"""<h1>Plans, and who stays</h1>
<p class="lead">Sign-ups doubled in twelve weeks, from {co['registrations_per_week'][0]} a week to {co['registrations_per_week'][-1]}. Only {pct(co['week4']['rate'])} of new accounts were still active in week four.</p>
<h2>Where the loss is</h2>
{self._retention_chart(seg)}
<div class="scroll" tabindex="0" role="region" aria-label="Retention by segment"><table class="stack"><caption>New accounts by segment (synthetic · measured)</caption><thead><tr><th scope="col">Segment</th><th scope="col" class="num">Signed up</th><th scope="col" class="num">Got a first reconciled statement</th><th scope="col" class="num">Active in week four</th><th scope="col" class="num">95% range</th><th scope="col" class="num">Lost</th></tr></thead><tbody>{rows}</tbody></table></div>
<p>{seg['selfserve']['lost_by_week4']} of the {co['lost_by_week4']} lost accounts are self-serve, and {seg['selfserve']['lost_not_activated']} of those never got a first reconciled statement. {esc(co['basis'])}</p>
<div class="panel"><h3>The test we propose</h3><p>{esc(x['question'])}</p><dl class="pairs"><dt>Unit</dt><dd>{esc(x['assignment_unit'])}</dd><dt>Size</dt><dd>{x['sample_per_arm']} accounts per group, about {x['enrolment_weeks']} weeks of sign-ups</dd><dt>Can detect</dt><dd>{esc(x['minimum_effect'])}</dd><dt>Must hold</dt><dd>{esc('; '.join(x['guardrails']))}</dd><dt>Decides by</dt><dd>{esc(x['decision_rule'])}</dd></dl><p class="label">Registered, not run. No result yet.</p></div>
<h2>What each plan earns</h2>
<div class="scroll" tabindex="0" role="region" aria-label="Plan economics"><table><caption>One month. The total leaves out the proposed plan. synthetic · projected</caption><thead><tr><th scope="col">Line</th>{cols}<th scope="col" class="num">Today, total</th></tr></thead><tbody>{months}</tbody></table></div>
<h2>Contribution is not profit</h2>
<dl class="pairs"><dt>Contribution</dt><dd>{fmt(b['contribution_minor'], 0)}</dd><dt>Less support</dt><dd>{fmt(b['support_minor'], 0)}</dd><dt>Less fixed overhead</dt><dd>{fmt(b['overhead_minor'], 0)}</dd><dt>Result for the month</dt><dd class="bad"><strong>{fmt(b['operating_result_minor'], 0)}</strong></dd></dl>
<p>Ledgerline would need {b['break_even_monthly_cases']:,} cases a month to cover its overhead. It has {b['monthly_cases']:,}.</p>
<h2>Is the premium about the model?</h2>
<p>Charging enterprise customers 20% more would add {fmt(p['monthly_gain_minor'], 0)} a month. The price rise alone would add {fmt(p['gain_from_price_alone_minor'], 0)}. The model alone would add {fmt(p['gain_from_model_alone_minor'], 0)}. The gain is gone if more than {p['break_even_loss_bp'] / 100:.0f}% of those {p['customers']} customers leave, and none of them has been asked.</p>"""
        return self.page("Plans and retention", body, current="pricing", who=who)

    @staticmethod
    def _retention_chart(seg: dict[str, Any]) -> str:
        w, h, left, right, top, bottom = 760, 320, 48, 170, 16, 40
        sx = (w - left - right) / 8

        def xy(week: int, rate: float) -> tuple[float, float]:
            return round(left + week * sx, 1), round(top + (1 - rate) * (h - top - bottom), 1)
        grid = "".join(
            f'<line class="grid" x1="{left}" x2="{w - right}" y1="{xy(0, v)[1]}" y2="{xy(0, v)[1]}"/>'
            f'<text x="{left - 8}" y="{xy(0, v)[1] + 4}" text-anchor="end">{int(v * 100)}%</text>'
            for v in (0, .25, .5, .75, 1))
        ticks = "".join(f'<text x="{xy(i, 0)[0]}" y="{h - 18}" text-anchor="middle">{i}</text>' for i in range(9))
        marks, points = "", []
        for i, s in enumerate(seg.values(), 1):
            pts = [xy(c["week"], c["rate"]) for c in s["curve"]]
            marks += f'<polyline class="l{i}" points="{" ".join(f"{x},{y}" for x, y in pts)}"/>'
            marks += f'<circle class="d{i}" cx="{pts[4][0]}" cy="{pts[4][1]}" r="5"/>'
            marks += f'<circle class="d{i}" cx="{pts[-1][0] + 12}" cy="{pts[-1][1]}" r="4"/>'
            marks += f'<text class="name" x="{pts[-1][0] + 20}" y="{pts[-1][1] + 4}">{esc(s["name"].split(",")[0])}</text>'
        for week in range(9):
            points.append({"x": xy(week, 0)[0], "text": f"Week {week}: " + ", ".join(
                f"{s['name'].split(',')[0]} {pct(s['curve'][week]['rate'])}" for s in seg.values())})
        four = ", ".join(f"{s['name']} {pct(s['week4']['rate'])}" for s in seg.values())
        table = "".join(f'<tr><th scope="row">{i}</th>' + "".join(
            f'<td class="num">{s["curve"][i]["numerator"]} of {s["curve"][i]["denominator"]} '
            f'({pct(s["curve"][i]["rate"])})</td>' for s in seg.values()) + "</tr>" for i in range(9))
        heads = "".join(f'<th scope="col" class="num">{esc(s["name"])}</th>' for s in seg.values())
        return f"""<figure><div class="scroll" tabindex="0" role="region" aria-label="Retention chart"><svg viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="Share of new accounts still active, by week since sign-up. In week four: {esc(four)}." data-points="{esc(json.dumps(points))}" data-readout="#readout">{grid}{ticks}<text x="{left + 4 * sx}" y="{h - 2}" text-anchor="middle">Weeks since sign-up</text><line class="axis cursor" y1="{top}" y2="{h - bottom}" visibility="hidden"/>{marks}</svg></div>
<p id="readout" class="small">Week 4: {esc(four)}</p>
<figcaption>Share of new accounts still active each week. Weeks 5 to 8 use only the sign-up weeks we have followed that long. synthetic · measured</figcaption></figure>
<details><summary>The same numbers as a table</summary><div class="scroll" tabindex="0" role="region" aria-label="Retention by week"><table><thead><tr><th scope="col">Week</th>{heads}</tr></thead><tbody>{table}</tbody></table></div></details>"""

    # Business case ----------------------------------------------------------------------------------------------

    def business_case(self, r: dict[str, Any], who: Identity | None = None) -> str:
        b = r["business_case"]
        p, o, w, s, q, on = b["problem"], b["options"], b["wrong_match"], b["shadow_test"], b["people"], b["onboarding"]
        rows = "".join(
            f'<tr><th scope="row" class="wide">{esc(x["name"])}</th><td class="num" data-label="Cash">{_signed(x["monthly_cash_minor"])}</td>'
            f'<td class="num" data-label="Analyst time">{_signed(x["monthly_time_minor"])}</td>'
            f'<td class="num" data-label="Total">{_signed(x["monthly_total_minor"])}</td>'
            f'<td class="num" data-label="After wrong matches">{_signed(x["monthly_after_wrong_matches_minor"])}</td>'
            f'<td class="num" data-label="One-time cost">{fmt(x["one_time_minor"], 0)}</td>'
            f'<td class="num" data-label="Payback">{_months(x["payback_after_wrong_matches_months"])}</td>'
            f'<td class="num" data-label="Cash payback">{_months(x["cash_payback_months"])}</td></tr>' for x in (o[k] for k in OPTION_ORDER))
        mins = "".join(f'<tr><th scope="row">{x["minutes"]} minutes ({fmt(x["rework_minor"])})</th>'
                       f'<td class="num">{_signed(x["launch_monthly_minor"])}</td>'
                       f'<td class="num">{_signed(x["selective_monthly_minor"])}</td></tr>' for x in b["rework_minutes"])
        sel = o["selective_planned"]
        x = r["experiment"]
        rails = "".join(f'<li>{esc(g["name"])}: <strong>{"not measured yet" if g["passed"] is None else "passed" if g["passed"] else "failed"}</strong></li>'
                        for g in x["guardrails"])
        share = p["ledger_unresolved_value_minor"] / p["ledger_total_value_minor"]
        body = f"""<h1>What the problem costs, and what fixing it is worth</h1>
<p class="lead">Today {p['monthly_failures']:,} of {p['monthly_cases']:,} payments a month need a person. That is {fmt(p['annual_rework_minor'], 0)} a year of analyst time.</p>
<dl class="facts">
<div><dt>Analysts</dt><dd>{p['monthly_analyst_hours']} hours<small>of manual matching a month, all of the team's {p['analysts']} people</small></dd></div>
<div><dt>Finance teams</dt><dd>{pct(share)}<small>of payment value still open on our test ledger after one scripted working day ({fmt(p['ledger_unresolved_value_minor'], 0)} of {fmt(p['ledger_total_value_minor'], 0)})</small></dd></div>
<div><dt>New customers</dt><dd>{p['lost_by_week4']} of {p['registrations']}<small>gone by week four</small></dd></div>
</dl>
<p class="label">Analysts: synthetic · projected. Finance teams and new customers: synthetic · measured</p>
<h2>Where the new model pays, and where it does not</h2>
<p>Running it on every payment pays for nothing extra. Running it only on the {pct(b['leftover_share']['rate'])} that rules cannot decide could be worth {fmt(sel['monthly_total_minor'], 0)} a month, before fixing any extra wrong matches. Only {fmt(sel['monthly_cash_minor'], 0)} of that is cash. The rest is analyst time, and time becomes cash only if it replaces hiring or overtime.</p>
<p><strong>There is a cheaper first step.</strong> We count today's model as a charge on every payment. If the vendor bills per call, sending it only the leftovers saves {fmt(o['route_today']['monthly_cash_minor'], 0)} a month in cash, and no match changes. Ask the vendor first.</p>
<div class="scroll" tabindex="0" role="region" aria-label="Options"><table class="stack"><caption>Change against today, per month (synthetic · projected). Payback counts analyst time and comes after fixing wrong matches. Cash payback comes before them. The first two rows need a vendor that bills per call.</caption><thead><tr><th scope="col">Option</th><th scope="col" class="num">Cash</th><th scope="col" class="num">Analyst time</th><th scope="col" class="num">Total</th><th scope="col" class="num">After wrong matches</th><th scope="col" class="num">One-time cost</th><th scope="col" class="num">Payback</th><th scope="col" class="num">Cash payback</th></tr></thead><tbody>{rows}</tbody></table></div>
<h2>The number that could sink it</h2>
<p>On held-out lookalike ledgers, new matcher v1.1 made {w['extra_per_1000']} more wrong matches per 1,000 payments than today's. Correcting one takes about {w['handling_minutes']} minutes by a public estimate, or {fmt(w['handling_cost_minor'])}. At that rate {fmt(sel['monthly_total_minor'], 0)} a month becomes {fmt(sel['monthly_after_wrong_matches_minor'], 0)}. Above {fmt(sel['break_even_cost_per_wrong_match_minor'])} each, the gain is gone. {esc(w['note'])}</p>
<h2>If a failure takes longer to fix than we think</h2>
<div class="scroll" tabindex="0" role="region" aria-label="Rework time"><table><caption>Total monthly change by rework time, at {fmt(p['loaded_hourly_minor'])} an hour (synthetic · projected)</caption><thead><tr><th scope="col">Time per failure</th><th scope="col" class="num">New model on every case</th><th scope="col" class="num">New model on leftovers</th></tr></thead><tbody>{mins}</tbody></table></div>
<p>At ten minutes a failure, the full launch would pay, before one-time costs and wrong matches. Nobody has timed it, so the test starts with a time study.</p>
<h2>A simulated experiment says do not ship</h2>
<p>We wrote the plan and the stop rules first, then ran {x['arms']['baseline']['attempts']:,} simulated payments through each model at the planning rates. The new model earned {fmt(x['contribution_difference_minor'], 0)} more. The 95% range runs from {fmt(x['contribution_difference_interval_minor'][0], 0)} to {fmt(x['contribution_difference_interval_minor'][1], 0)}, so it could be a loss.</p>
<ul>{rails}</ul>
<h2>What we ask for</h2>
<dl class="pairs"><dt>Shadow test</dt><dd>{fmt(s['total_minor'], 0)} for {s['weeks']} weeks. The new model runs unseen, and no customer is affected.</dd><dt>Onboarding test</dt><dd>{fmt(on['one_time_minor'], 0)}. If it keeps {on['target_pp']} more of every 100 sign-ups, it returns {fmt(on['first_year_minor'], 0)} in its first year. Below {on['break_even_first_year_pp']} it does not pay back in a year.</dd><dt>Total</dt><dd><strong>{fmt(b['ask_minor'], 0)}</strong></dd></dl>
<h2>What it means for people</h2>
<p>Full use on leftovers would free about {q['hours_released_if_piloted']} hours a month, the work of {q['analysts_equivalent']} of {q['analysts']} analysts. The plan is to move that time to missing settlements and customer disputes, not to cut posts. Training takes {q['training_hours']} hours across analysts and reviewers ({fmt(q['training_cost_minor'], 0)} of their time).</p>"""
        return self.page("Business case", body, current="business-case", who=who)

    # Inbox and case ---------------------------------------------------------------------------------------------

    def inbox(self, rows: list[dict[str, Any]], outcome: dict[str, Any], who: Identity | None = None,
              total: int | None = None) -> str:
        names = customers()
        open_n = outcome["unresolved_cases"]
        opts = "".join(f'<option value="{k}">{v}</option>' for k, v in (
            ("open", "Open cases"), ("", "All cases"), ("auto_matched", "Matched automatically"),
            ("analyst_review", "Sent to review"), ("exception", "Exceptions"), ("challenged-ever", "Challenged by a customer"),
            ("wants-person", "Asked for a person")))
        body_rows = ""
        for r in rows:
            groups = [r["route"], *(["open"] if r["state"] in OPEN_STATES else []),
                      *(["wants-person"] if r["wants_person"] else []),
                      *(["challenged-ever"] if r["state"] in ("challenged", "correction_approved", "corrected", "upheld")
                        else [])]
            body_rows += (
                f'<tr data-group="{" ".join(groups)}"><th scope="row" data-label="Case"><a href="{self.url("case/" + r["case_id"])}">'
                f'{r["case_id"]}</a></th><td data-label="Customer">{esc(names[r["customer_id"]]["name"])}</td>'
                f'<td class="num" data-label="Value">{fmt(r["value_minor"])}</td><td data-label="Route">{ROUTES[r["route"]]}</td>'
                f'<td data-label="Why">{REASONS[r["reason"]]}</td><td data-label="Status">{STATES[r["state"]]}{"<br><strong>Asked for a person</strong>" if r["wants_person"] else ""}</td></tr>')
        some = (f"<p>This recorded example lists {len(rows)} of {total} cases: every one that needed a person, and a few that "
                "did not.</p>" if self.static and total else "")
        body = f"""<h1>Reconciliation inbox</h1>
<p class="lead">{open_n} cases are open, worth {fmt(outcome['unresolved_value_minor'])}. {outcome['rejected_rows']} damaged bank rows were set aside with a reason.</p>{some}
<div class="inline"><div><label for="route">Show</label><select id="route" name="route" data-filter="#cases" data-empty="#none" data-count="#shown">{opts}</select></div><p class="small" role="status" aria-live="polite"><span id="shown">{len(rows)}</span> cases</p></div>
<div class="scroll" tabindex="0" role="region" aria-label="Cases"><table id="cases" class="stack"><thead><tr><th scope="col">Case</th><th scope="col">Customer</th><th scope="col" class="num">Value</th><th scope="col">First route</th><th scope="col">Why</th><th scope="col">Status now</th></tr></thead><tbody>{body_rows}</tbody></table></div>
<p id="none" hidden>No cases here. Choose another view.</p>"""
        return self.page("Inbox", body, current="inbox", who=who)

    def case(self, v: dict[str, Any], who: Identity | None = None) -> str:
        first = v["original_decision"]
        recs = "".join(
            f'<tr><th scope="row" data-label="Record">{r["record_id"]}</th><td data-label="From">{"Bank" if r["feed"] == "A" else "Processor"}</td>'
            f'<td data-label="Date">{r["booked_on"]}</td><td class="num" data-label="Amount">{fmt(r["amount_minor"])}</td>'
            f'<td class="num" data-label="Fee">{fmt(r["fee_minor"])}</td><td data-label="Reference">{esc(r["reference"]) or "none"}</td>'
            f'<td data-label="Payee">{esc(r["payee"])}</td><td data-label="Matched now">{"yes" if r["record_id"] in v["current_b_ids"] else "this payment" if r["feed"] == "A" else "no"}</td></tr>'
            for r in v["records"].values())
        log = ""
        for e in v["events"]:
            p = e["payload"]
            detail = p.get("reason", "")
            detail = REASONS.get(detail, words(detail) if e["type"] in ("challenged", "match_decided") else esc(detail))
            if e["type"] == "review_recorded":
                detail = f'<strong>{words(p["outcome"])}</strong>: {detail}'
            if e["type"] == "answered":
                detail = f'“{esc(p["message"])}”'
            if p.get("note"):
                detail += f'. “<span lang="{esc(p["lang"])}">{esc(p["note"])}</span>”'
            if e["type"] == "corrected":
                detail = f'{words(p["outcome"])}; the original decision {p["original_match_id"]} is kept'
            log += (f'<li><strong>{EVENTS[e["type"]]}</strong> <span class="muted small">{e["ts"].replace("T", " ").rstrip("Z")} UTC, '
                    f'{esc(e["actor"])}</span><br>{detail}</li>')
        score = f'{first["score_bp"] / 100:.0f} of 100' if first["score_bp"] is not None else "not scored"
        body = f"""<p><a href="{self.url('inbox')}">Back to the inbox</a></p>
<h1>{v['case_id']}</h1>
<p class="lead">{esc(customers()[v['customer_id']]['name'])}, {fmt(v['value_minor'])}. Status: <strong data-state-text>{STATES[v['state']]}</strong></p>
<h2>First decision</h2>
<dl class="pairs"><dt>Route</dt><dd>{ROUTES[first['route']]}</dd><dt>Why</dt><dd>{REASONS[first['reason']]}</dd><dt>Score</dt><dd>{score}</dd><dt>Matched to</dt><dd>{', '.join(first['b_ids']) or 'nothing'}</dd><dt>Decided by</dt><dd>{esc(first['actor'])}, {esc(first['evidence'].get('model_version', 'a person'))}</dd></dl>
<h2>Source records</h2>
<div class="scroll" tabindex="0" role="region" aria-label="Source records"><table class="stack"><thead><tr><th scope="col">Record</th><th scope="col">From</th><th scope="col">Date</th><th scope="col" class="num">Amount</th><th scope="col" class="num">Fee</th><th scope="col">Reference</th><th scope="col">Payee</th><th scope="col">Matched now</th></tr></thead><tbody>{recs}</tbody></table></div>
{self._actions(v, who)}
<h2>History</h2><p>Nothing here is ever edited. Each step is added.</p><ol class="log">{log}</ol>"""
        return self.page(v["case_id"], body, who=who)

    def _actions(self, v: dict[str, Any], who: Identity | None) -> str:
        if self.static or who is None:
            return ""
        api = f'/api/v1/stage23/cases/{v["case_id"]}'
        end = ('<p role="status" aria-live="polite"></p>'
               f'<p><a data-reload hidden href="/case/{v["case_id"]}">Show the updated case</a></p></form>')
        reply = (f'<form class="panel" data-api="{api}/answer"><h2>Answer the customer</h2><p>This customer asked for a person. '
                 f'They will read your message on the payment page.</p><label for="message">Message</label><textarea '
                 f'id="message" name="message" rows="2" minlength="5" maxlength="500" required></textarea><p></p>'
                 f'<button type="submit">Send answer</button>{end}' if v["escalated"] else "")
        if v["state"] not in OPEN_STATES:
            return reply
        apply = ""
        if v["state"] == "correction_approved":
            apply = (f'<form class="panel" data-api="{api}/correct"><h2>Apply the correction</h2><p>A reviewer agreed with the '
                    f'customer. High-value cases need a second reviewer.</p><button type="submit">Apply correction</button>{end}')
        rule = v["state"] in ("challenged", "correction_approved")
        outcomes = (("uphold", "Keep the match"), ("correct", "The customer is right")) if rule else (
            ("match", "Match to the record below"), ("no_match", "No settlement fits"))
        want = v["records"][v["a_id"]]["amount_minor"]
        bs = [r for r in v["records"].values() if r["feed"] == "B"]
        opts = '<option value="">None</option>' + "".join(
            f'<option value="{r["record_id"]}">{r["record_id"]}, {r["booked_on"]}, {esc(r["payee"])}</option>'
            for r in bs if want in (r["amount_minor"], r["amount_minor"] - r["fee_minor"]))
        if len(bs) == 2 and sum(r["amount_minor"] for r in bs) == want:
            opts += f'<option value="{",".join(r["record_id"] for r in bs)}">Both parts together</option>'
        radios = "".join(f'<option value="{k}">{n}</option>' for k, n in outcomes)
        title = "Rule again" if apply else "Review the challenge" if rule else "Review this case"
        return reply + apply + (f'<form class="panel" data-api="{api}/review"><h2>{title}</h2>'
                f'<div class="fields"><div><label for="outcome">Decision</label><select id="outcome" name="outcome">{radios}</select></div>'
                f'<div><label for="b_ids">Settlement record</label><select id="b_ids" name="b_ids">{opts}</select></div></div>'
                f'<label for="reason">Reason (kept on record)</label><textarea id="reason" name="reason" rows="2" minlength="5" '
                f'maxlength="500" required></textarea><p></p><button type="submit">Record decision</button>{end}')

    # Customer pages ---------------------------------------------------------------------------------------------

    def customer_list(self, rows: list[dict[str, Any]], who: Identity, lang: str) -> str:
        items = "".join(
            f'<tr data-group="{"open" if r["state"] in OPEN_STATES else "done"}"><th scope="row" data-label="{t(lang, "payment")}">'
            f'<a href="/customer/{lang}/{r["case_id"]}">{r["case_id"]}</a></th>'
            f'<td class="num" data-label="{t(lang, "amount")}">{fmt(r["value_minor"])}</td>'
            f'<td data-label="{t(lang, "status")}">{t(lang, "state_" + r["state"])}</td></tr>' for r in rows)
        opts = "".join(f'<option value="{k}">{t(lang, m)}</option>' for k, m in (
            ("", "filter_all"), ("open", "filter_open"), ("done", "filter_done")))
        other = "es" if lang == "en" else "en"
        body = f"""<p><a href="/customer/{other}" lang="{other}" hreflang="{other}">{t(lang, 'switch')}</a></p>
<h1>{t(lang, 'list_title')}</h1><p class="lead">{esc(who.name)}. {t(lang, 'list_intro')}</p>
<div class="inline"><div><label for="show">{t(lang, 'filter_label')}</label><select id="show" name="show" data-filter="#mine" data-empty="#none">{opts}</select></div></div>
<div class="scroll" tabindex="0" role="region" aria-label="{t(lang, 'list_title')}"><table id="mine" class="stack"><thead><tr><th scope="col">{t(lang, 'payment')}</th><th scope="col" class="num">{t(lang, 'amount')}</th><th scope="col">{t(lang, 'status')}</th></tr></thead><tbody>{items}</tbody></table></div>
<p id="none" role="status" hidden>{t(lang, 'filter_none')}</p>"""
        return self.page(t(lang, "list_title"), body, lang=lang, customer=True)

    def customer_case(self, v: dict[str, Any], lang: str) -> str:
        a = v["records"][v["a_id"]]
        other = "es" if lang == "en" else "en"
        here = "customer-{}.html" if self.static else "/customer/{}/" + v["case_id"]

        def facts(r: dict[str, Any]) -> str:
            return (f'<dl class="pairs"><dt>{t(lang, "amount")}</dt><dd>{fmt(r["amount_minor"])}</dd><dt>{t(lang, "date")}</dt>'
                    f'<dd>{long_date(lang, r["booked_on"])}</dd><dt>{t(lang, "payee")}</dt><dd>{esc(r["payee"])}</dd>'
                    f'<dt>{t(lang, "reference")}</dt><dd>{esc(r["reference"]) or t(lang, "no_reference")}</dd></dl>')
        matched = "".join(facts(v["records"][b]) for b in v["current_b_ids"]) or f"<p>{t(lang, 'nothing_matched')}</p>"
        log = "".join(f'<li><strong>{t(lang, "event_" + e["type"])}</strong><br>'
                      + (f'“{esc(e["payload"]["message"])}”<br>' if e["type"] == "answered" else "")
                      + f'<span class="muted small">'
                      f'{long_date(lang, e["ts"])}</span></li>' for e in v["events"])
        api = f'/api/v1/stage23/cases/{v["case_id"]}'
        err = esc(t(lang, "error"))
        reasons = "".join(f'<option value="{r}">{t(lang, "reason_" + r)}</option>' for r in CHALLENGE_REASONS)
        if self.static:
            forms = f'<p class="panel">{t(lang, "read_only")}</p>'
        else:
            forms = ""
            if v["state"] in CHALLENGEABLE:
                forms += f"""<form class="panel" data-api="{api}/challenge" data-error="{err}" data-done="{esc(t(lang, 'sent'))}" data-already="{esc(t(lang, 'already_sent'))}" data-next-state="{esc(t(lang, 'state_challenged'))}"><h2>{t(lang, 'form_title')}</h2>
<input type="hidden" name="lang" value="{lang}">
<label for="reason">{t(lang, 'reason_label')}</label><select id="reason" name="reason">{reasons}</select><p></p>
<label for="note">{t(lang, 'note_label')}</label><textarea id="note" name="note" rows="3" maxlength="500" aria-describedby="hint"></textarea>
<p id="hint" class="small muted">{t(lang, 'note_hint')}</p><button type="submit">{t(lang, 'submit')}</button><p role="status" aria-live="polite"></p></form>"""
            if v["escalated"]:
                forms += f'<div class="panel"><h2>{t(lang, "human_title")}</h2><p>{t(lang, "human_open")}</p></div>'
            else:
                forms += f"""<form class="panel" data-api="{api}/escalate" data-error="{err}" data-done="{esc(t(lang, 'human_sent'))}"><h2>{t(lang, 'human_title')}</h2><p>{t(lang, 'human_text')}</p><input type="hidden" name="lang" value="{lang}"><button type="submit" class="quiet">{t(lang, 'human_button')}</button><p role="status" aria-live="polite"></p></form>"""
        back = "" if self.static else f'<a href="/customer/{lang}">{t(lang, "back")}</a> · '
        body = f"""<p>{back}<a href="{here.format(other)}" lang="{other}" hreflang="{other}">{t(lang, 'switch')}</a></p>
<h1>{t(lang, 'title')}</h1><p class="lead">{t(lang, 'intro')}</p>
<p>{t(lang, 'status')}: <strong data-state-text>{t(lang, 'state_' + v['state'])}</strong></p>
<div class="two"><section class="panel"><h2>{t(lang, 'payment')}</h2>{facts(a)}</section><section class="panel"><h2>{t(lang, 'matched_to')}</h2>{matched}</section></div>
{forms}
<h2>{t(lang, 'what_happened')}</h2><ol class="log">{log}</ol><p>{t(lang, 'first_decision')}</p>"""
        return self.page(t(lang, "title"), body, lang=lang, customer=True)

    def error(self, code: int, message: str, who: Identity | None = None, path: str = "") -> str:
        if who and who.role == "customer":
            lang = "es" if path.startswith("/customer/es") else "en"
            title = t(lang, "error_title")
            return self.page(title, f'<h1>{title}</h1><p><a href="/customer/{lang}">{t(lang, "back")}</a></p>', lang=lang,
                             customer=True)
        title = {403: "You cannot open this", 404: "We could not find that"}.get(code, "That did not work")
        return self.page(title, f'<h1>{title}</h1><p>{esc(message)}</p><p><a href="/">Go to the decision page</a>, or switch '
                                'who you are viewing as at the top.</p>', who=who)


def _be(x: float | None) -> str:
    return "no price" if x is None or x < 0 else fmt(round(x))


def _signed(x: int) -> str:
    cls = "good" if x > 0 else "bad" if x < 0 else ""
    return f'<span class="{cls}">{"+" if x > 0 else ""}{fmt(x, 0)}</span>'


def _months(x: float | None) -> str:
    return "never" if x is None else f"{x:g} months"
