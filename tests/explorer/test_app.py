"""The Results Explorer page itself. Needs Streamlit, so it is skipped where only the app's own tools are installed."""

from __future__ import annotations

from pathlib import Path

import pytest

testing = pytest.importorskip("streamlit.testing.v1")
APP = str(Path(__file__).resolve().parents[2] / "explorer" / "streamlit_app.py")


@pytest.fixture
def page():
    at = testing.AppTest.from_file(APP, default_timeout=30).run()
    assert not at.exception
    return at


def text(at) -> str:
    return " ".join(
        str(x.value) for kind in ("markdown", "info", "warning", "caption", "title") for x in getattr(at, kind)
    )


def test_it_opens_on_the_decision_and_says_what_it_is(page):
    assert "Hold the upgrade." in page.warning[0].value
    assert "Fictional company, synthetic data. No AI model is called." in page.info[0].value
    assert [m.value.replace("\\", "") for m in page.metric] == ["$5,250", "$5,250", "324 of 424", "84 of 180"]
    assert [t.label for t in page.tabs] == [
        "Decision",
        "Compare models",
        "Lookalike test",
        "Business",
        "Payments",
        "Evidence",
    ]


def test_payments_can_be_filtered_and_opened(page):
    page.multiselect(key="states").set_value(["corrected"]).run()
    assert not page.exception and "Showing 2 of 106 payments." in text(page)
    page.selectbox(key="case").set_value("CASE-000076").run()
    assert not page.exception and "the settlement belongs to another payment" in text(page)


def test_the_figures_can_be_searched(page):
    page.text_input(key="search").set_value("84 of 180").run()
    assert not page.exception and "Showing 1 of 22 figures." in text(page)


def test_dollar_signs_never_turn_into_formulas(page):
    for x in (*page.markdown, *page.warning, *page.info):
        assert "$" not in x.value.replace("\\$", ""), x.value[:80]
