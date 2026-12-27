"""Ledgerline Results Explorer: the saved results of Stage 23, read-only.

It reads committed files in `reports/stage-23/`, `reports/real-runs/` and `exports/stage-23/`. It calls no AI model,
needs no key, runs no test and saves nothing. Run it:

    python -m pip install -r explorer/requirements.txt
    python -m streamlit run explorer/streamlit_app.py

Fictional company, synthetic data.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import streamlit as st  # noqa: E402

from explorer import figures as fx  # noqa: E402
from explorer.real import pointer, real_tab  # noqa: E402

REPO = "https://github.com/vamsialladev/stage23-ledgerline"
CASE_STUDY = "https://vamsialla.com/projects/reconciliation-product.html"
COLOURS = {"PASS": "green", "FAIL": "red", "HOLD": "orange"}
ARMS = {
    "baseline": "Today's matcher",
    "candidate_v1_0": "New v1.0",
    "candidate_v1_1": "New v1.1",
    "candidate_v1_1_twin_control": "v1.1 + twin-payee control",
    "baseline_twin_control": "Today's + twin-payee control",
}
SHAPES = {
    "holdout_swapped_letters": "Swapped letters",
    "holdout_extra_word": "An extra word",
    "holdout_shared_abbreviation": "Same shortened name",
}


def md(text: str) -> str:
    """Streamlit reads a pair of dollar signs as a formula, so every one is escaped."""
    return text.replace("$", r"\$")


def words(code: str | None) -> str:
    return (code or "").replace("_", " ")


def tried(key: str, amount: float) -> str:
    return f"{amount:g} points" if key == "candidate_success_bp" else fx.money(amount, cents=True)


def table(rows: list[dict[str, Any]]) -> None:
    st.dataframe(rows, hide_index=True, width="stretch")


def source(f: fx.Figure, key: str) -> None:
    with st.popover("Source", key=f"src-{key}-{f.id}"):
        st.markdown(md(f"**{f.label}:** {fx.value(f)}  \n{fx.basis(f)}"))
        st.code("\n".join(f"{x} = {fx.stored(f.file, x)}" for x in f.fields), language=None, wrap_lines=True)
        st.caption("Money is stored in cents, and rates in hundredths of a percent.")
        st.markdown(f"[{f.file}]({REPO}/blob/main/{f.file})")


def rows(figures: list[fx.Figure], group: str) -> None:
    for f in (x for x in figures if x.group == group):
        name, value, result, button = st.columns([5, 2.4, 1.2, 1.4], vertical_alignment="center")
        name.markdown(md(f.label + (f"  \n:gray[{f.note}]" if f.note else "")))
        value.markdown(md(f"**{fx.value(f)}**"))
        result.markdown(f":{COLOURS[f.result]}-badge[{f.result}]" if f.result else "")
        with button:
            source(f, group)


def decision_tab(figures: list[fx.Figure]) -> None:
    decisions = fx.records("decisions")
    d = decisions[0]
    st.warning(
        md(
            f"**{d['recommendation']}** The extra quality is worth exactly what it costs, and the new matcher failed "
            "a test on lookalike companies it had never seen."
        )
    )
    pointer()
    st.markdown(f"**The question:** {d['question']}")
    main = [f for f in figures if f.group == "decision"]
    for column, f in zip(st.columns(len(main)), main, strict=True):
        with column:
            st.metric(f.label, fx.value(f).replace("$", r"\$"), help=md(f.note))
            source(f, "top")
    st.subheader("What was considered")
    st.table(
        [
            {"Option": md(a["name"]), "Decision": "Chosen" if a["chosen"] else "Not now", "Why": md(a["reason"])}
            for a in d["alternatives"]
        ]
    )
    left, right = st.columns(2)
    left.markdown(md(f"**Who disagreed**  \n{d['dissent']}"))
    right.markdown(md(f"**When we look again**  \n{d['reopen_trigger']}"))
    st.subheader("The two other decisions")
    for other in decisions[1:]:
        with st.expander(md(f"{other['question']} {other['recommendation']}")):
            st.markdown(md(other["rationale"]))
            st.markdown(md(f"**Who disagreed:** {other['dissent']}"))
    st.caption("The people and their roles are simulated. Dates follow the project's simulated calendar, in 2027.")


def models_tab(figures: list[fx.Figure]) -> None:
    st.markdown(
        "At the planning rates the two models earn the same. A cheaper price for the new model would change that."
    )
    rows(figures, "models")
    st.subheader("What would change the answer")
    st.table(
        [
            {
                "Assumption": x["assumption"].replace("Candidate", "New model's"),
                "Tried": md(tried(x["key"], c["value"])),
                "Contribution change": md(fx.money(c["delta_minor"])),
                "Verdict": words(c["verdict"]),
            }
            for x in fx.data("reports/stage-23/sensitivity.json")["one_way"]
            for c in x["cases"]
        ]
    )
    st.caption("One assumption changes at a time, per 5,000 payments. Synthetic · projected.")


def lookalikes_tab(figures: list[fx.Figure]) -> None:
    st.markdown(
        "A lookalike is a different company with nearly the same name. The right answer is always to ask a person. "
        "Six were planted in the test ledger, and 180 more were written after matcher v1.1 was frozen."
    )
    rows(figures, "lookalikes")
    report = fx.data("reports/stage-23/lookalikes.json")
    st.subheader("Every version, side by side")
    st.table(
        [
            {
                "Matcher": ARMS[a],
                "Planted, fooled": f"{r['lookalikes_fallen_for']} of {r['lookalikes']}",
                "Unseen, fooled": f"{report['holdout']['fallen_for'][a]} of {report['holdout']['cases']}",
                "Settled with no person": str(r["resolved"]),
                "Sent to a person": str(r["needs_person"]),
            }
            for a, r in ((a, report["reported_ledger"][a]) for a in ARMS)
        ]
    )
    st.subheader("The unseen lookalikes, by shape")
    st.table(
        [
            {"Shape": SHAPES[s], **{ARMS[a]: f"{r[a]['fallen_for']} of {r[a]['cases']}" for a in ARMS}}
            for s, r in report["holdout"]["shapes"].items()
        ]
    )
    st.caption(
        "The same author wrote the matcher and the lookalikes, so this is not an outside test. Synthetic · measured."
    )


def business_tab(figures: list[fx.Figure]) -> None:
    rows(figures, "business")
    st.subheader("What each option is worth a month")
    st.table(
        [
            {
                "Option": o["name"],
                "Total": md(fx.money(o["monthly_total_minor"])),
                "After fixing wrong matches": md(fx.money(o["monthly_after_wrong_matches_minor"])),
                "Of which cash": md(fx.money(o["monthly_cash_minor"])),
                "Payback, in cash": fx.render(o["cash_payback_months"], "months"),
            }
            for o in fx.data("reports/stage-23/business_case.json")["options"].values()
        ]
    )
    st.caption(
        "The difference between total and cash is analyst time. It becomes money only if it replaces hiring or "
        "overtime. The minutes per failure are an assumption. Synthetic · projected."
    )


def cases_tab() -> None:
    cases = fx.records("disputed_exceptions")
    st.markdown(
        f"The {len(cases)} payments that needed a person or were challenged, out of 424, after one scripted "
        "working day."
    )
    states = st.multiselect("State", sorted({c["state"] for c in cases}), format_func=words, key="states")
    shown = [c for c in cases if not states or c["state"] in states]
    st.caption(f"Showing {len(shown)} of {len(cases)} payments.")
    table(
        [
            {
                "Case": c["case_id"],
                "Customer": c["customer_id"],
                "Value": fx.money(c["value_minor"], cents=True),
                "State": words(c["state"]),
                "Why it was routed": words(c["reason"]),
                "Challenged": "yes" if c["disputed"] else "",
            }
            for c in shown
        ]
    )
    pick = st.selectbox("Open one payment", [c["case_id"] for c in shown], key="case")
    case = next(c for c in cases if c["case_id"] == pick)
    st.markdown("**The records**")
    table(
        [
            {
                "From": "Bank" if r["feed"] == "A" else "Processor",
                "Record": r["record_id"],
                "Name": r["payee"],
                "Amount": fx.money(r["amount_minor"], cents=True),
                "Date": r["booked_on"],
                "Reference": r["reference"] or "",
            }
            for r in case["source_records"]
        ]
    )
    st.markdown("**What happened, in order**")
    table(
        [
            {
                "When (simulated)": e["ts"].replace("T", " ").rstrip("Z"),
                "Event": words(e["type"]),
                "State after": words(e["state"]),
                "By": e["actor"],
            }
            for e in case["events"]
        ]
    )
    for a in (a for a in fx.records("appeals") if a["case_id"] == pick):
        language = "Spanish" if a["language"] == "es" else "English"
        st.info(
            md(
                f"**Challenged by the customer:** {words(a['reason'])}, in {language}.  \n"
                f"**Outcome:** {words(a['outcome']) or 'open'}. {a['outcome_reason']}"
            )
        )


def evidence_tab(figures: list[fx.Figure]) -> None:
    left, right = st.columns([3, 2])
    text = left.text_input("Search the figures", key="search")
    groups = right.multiselect("Part", list(fx.GROUPS), format_func=fx.GROUPS.get, key="groups")
    shown = fx.search(figures, text, groups)
    st.caption(f"Showing {len(shown)} of {len(figures)} figures.")
    table(
        [
            {
                "Figure": f.label,
                "Value": fx.value(f),
                "Basis": fx.basis(f),
                "File": f.file,
                "Field": ", ".join(f.fields),
            }
            for f in shown
        ]
    )
    st.subheader("The evidence register")
    table(
        [
            {
                "ID": e["evidence_id"],
                "Method": e["method"],
                "Status": e["status"],
                "Limits": e["limitations"],
                "File": e["artifact"],
            }
            for e in fx.records("evidence")
        ]
    )
    m = fx.data(f"{fx.EXPORTS}/manifest.json")
    st.caption(f"Made by revision `{m['code_revision'][:7]}` of the private working "
               f"repository, with `{m['producer_command']}`, seed {m['seed']}.")


def main() -> None:
    st.set_page_config(page_title="Ledgerline Results Explorer", page_icon="📒", layout="wide")
    st.title("Ledgerline Results Explorer")
    st.markdown(
        "Should a payment-matching product sell a more accurate model at a premium? These are the **saved results**. "
        "Nothing runs here, and every headline figure has a **Source** button."
    )
    st.info(
        '**Fictional company, synthetic data. This page calls no AI model.** The "new model" is simulated '
        "with ordinary code, and its price is an assumption. The Ledgerline app itself runs on one computer "
        "and is not hosted."
    )
    figures = fx.load()
    tabs = st.tabs([*fx.GROUPS.values(), "Payments", "Evidence"])

    def real(shown: list[fx.Figure]) -> None:
        real_tab(shown, rows)

    for tab, show in zip(tabs, (decision_tab, real, models_tab, lookalikes_tab, business_tab), strict=False):
        with tab:
            show(figures)
    with tabs[5]:
        cases_tab()
    with tabs[6]:
        evidence_tab(figures)
    st.divider()
    st.caption(
        f"[Case study and demo video]({CASE_STUDY}) · [Code and reports]({REPO}) · Read-only: no model, no key, no "
        "sign-in. Built by Vamsi Alla."
    )


main()
