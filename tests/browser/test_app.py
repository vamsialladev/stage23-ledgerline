from __future__ import annotations

import os
from pathlib import Path

import pytest
from playwright.sync_api import expect

from meridian.stages.s23_config import identify

pytestmark = pytest.mark.browser
AXE = Path(os.environ.get("AXE_PATH", Path(__file__).parents[2] / "node_modules/axe-core/axe.min.js"))


def a_case(site, state="matched"):
    c = site[1].cases.list(identify("u-product-1"), state=state)[0]
    return c["case_id"], f"u-cust-{int(c['customer_id'][-2:])}"


def every_page(site):
    case, owner = a_case(site)
    review, _ = a_case(site, "exception")
    staff = [(p, "u-reviewer-1") for p in ("/", "/compare", "/pricing", "/business-case", "/inbox", f"/case/{case}",
                                           f"/case/{review}")]
    return staff + [(f"/customer/{x}", owner) for x in ("en", f"es/{case}")]


def test_keyboard_only_challenge_in_spanish(site, open_page):
    """No mouse at all: reach the payment, choose a reason, write a note, send it, read the status."""
    case, owner = a_case(site)
    page = open_page(f"/customer/es/{case}", owner)
    assert page.get_attribute("html", "lang") == "es"

    def tab_to(selector):
        for _ in range(40):
            page.keyboard.press("Tab")
            if page.evaluate("s => document.activeElement.matches(s)", selector):
                assert page.evaluate("getComputedStyle(document.activeElement).outlineStyle") != "none"
                return
        raise AssertionError(f"Tab never reached {selector}")

    tab_to("#reason")
    page.keyboard.press("ArrowDown")
    tab_to("#note")
    page.keyboard.type("El importe no coincide. Mi correo es ana@correo.test")
    tab_to("form[data-api$=challenge] button")
    page.keyboard.press("Enter")
    status = page.locator("form[data-api$=challenge] [role=status]")
    expect(page.locator("form[data-api$=challenge] [role=status]")).not_to_be_empty()
    assert "is-error" not in (status.get_attribute("class") or "")
    tab_to("form[data-api$=escalate] button")
    page.keyboard.press("Enter")
    expect(page.locator("form[data-api$=escalate] [role=status]")).not_to_be_empty()
    v = site[1].cases.view(identify("u-reviewer-1"), case)
    done = [e for e in v["events"] if e["type"] == "challenged"]
    assert len(done) == 1 and done[0]["payload"]["lang"] == "es" and done[0]["payload"]["reason"] == "wrong_amount"
    assert "ana@" not in done[0]["payload"]["note"] and v["escalated"]



def test_the_page_never_makes_an_action_key_the_server_refuses(browser, tmp_path):
    """The page's own key generator, run 5,000 times, against the server's own check.

    The old generator made random hex, and 2% of those keys had 12 digits in a row, which the server refuses."""
    from meridian import paths
    from meridian.core import events
    from meridian.stages import s23_pipeline as pipeline
    line = next(x for x in (paths.ROOT / "meridian/web/static/app.js").read_text(encoding="utf-8").splitlines()
                if "const newKey" in x)
    page = browser.new_page()
    keys = page.evaluate(f"() => {{ {line.strip()} return Array.from({{length: 5000}}, newKey); }}")
    page.close()
    assert len(set(keys)) == 5000
    db = pipeline.open_store(tmp_path / "keys.db")
    try:
        for key in keys:  # raises ValueError for a key the server would refuse with 400
            assert events.replay_or_none(db, tenant="t", action_key=key, case_id="C", actor="a", type_="x",
                                         payload={}) is None
    finally:
        db.close()


@pytest.mark.parametrize("width", [375, 1280])
def test_pages_at_two_widths_without_errors(site, open_page, width):
    for path, user in every_page(site):
        page = open_page(path, user, width)
        assert page.evaluate("document.documentElement.scrollWidth") <= width, f"{path} scrolls sideways at {width}"
        assert page.locator("h1").count() == 1, path


def test_inbox_filter(site, open_page):
    page = open_page("/inbox")
    page.select_option("#route", "exception")
    n = int(page.inner_text("#shown"))
    assert n == page.locator("#cases tbody tr:visible").count() == len(
        site[1].cases.list(identify("u-product-1"), route="exception"))


def test_inbox_empty_state(site, open_page, monkeypatch):
    monkeypatch.setattr(site[1].cases, "list", lambda *a, **k: [])
    page = open_page("/inbox")
    assert page.locator("#none").is_visible() and page.inner_text("#shown") == "0"


def test_scenario_edit_and_reset(open_page):
    page = open_page("/compare")
    assert "Hold the upgrade" in page.inner_text(".verdict")
    page.fill("#f-candidate_cost_per_attempt_minor", "0.20")
    page.click("form[data-api$=scenarios] button")
    page.wait_for_url("**/compare?scenario=*")
    assert "limited pilot" in page.inner_text(".verdict") and "$7,500" in page.inner_text(".verdict ~ .scroll")
    page.get_by_role("link", name="Back to the baseline").click()
    page.wait_for_url("**/compare")
    assert "Hold the upgrade" in page.inner_text(".verdict")


def test_failed_request_is_explained_and_can_be_retried(site, open_page):
    case, owner = a_case(site)
    page = open_page(f"/customer/en/{case}", owner, expect_errors=True)
    page.route("**/challenge", lambda r: r.abort())
    button, status = (page.locator(f"form[data-api$=challenge] {s}") for s in ("button", "[role=status]"))
    button.click()
    page.wait_for_selector("form[data-api$=challenge] .is-error")
    assert status.inner_text() and button.is_enabled()
    page.unroute("**/challenge")
    button.click()
    page.wait_for_selector("form[data-api$=challenge] [role=status]:not(.is-error)")
    v = site[1].cases.view(identify("u-reviewer-1"), case)
    assert sum(e["type"] == "challenged" for e in v["events"]) == 1


def test_review_challenge_and_correct_in_the_browser(site, open_page):
    """Two reviewers, in the browser: one agrees with the customer, the other applies the correction."""
    case, owner = a_case(site)
    page = open_page(f"/customer/en/{case}", owner)
    page.click("form[data-api$=challenge] button")
    expect(page.locator("form[data-api$=challenge] [role=status]")).not_to_be_empty()
    page = open_page(f"/case/{case}", "u-reviewer-1")
    page.select_option("#outcome", "correct")
    page.fill("#reason", "The settlement belongs to another payment")
    page.click("form[data-api$=review] button")
    page.wait_for_selector("form[data-api$=review] [data-reload]:visible")
    page = open_page(f"/case/{case}", "u-reviewer-2")
    page.click("form[data-api$=correct] button")
    page.wait_for_selector("form[data-api$=correct] [data-reload]:visible")
    page = open_page(f"/customer/en/{case}", owner)
    v = site[1].cases.view(identify("u-reviewer-1"), case)
    assert v["state"] == "corrected" and v["original_decision"]["b_ids"] and v["current_b_ids"] == []


@pytest.mark.parametrize("dark", [False, True])
def test_pages_pass_axe(site, open_page, dark):
    if not AXE.exists():
        pytest.skip("axe-core is not installed; set AXE_PATH")
    for path, user in every_page(site):
        page = open_page(path, user, dark=dark)
        page.evaluate(AXE.read_text(encoding="utf-8"))
        found = page.evaluate("axe.run().then(r => r.violations.map(v => v.id + ': ' + v.nodes[0].html))")
        assert found == [], f"{path}: {found}"
