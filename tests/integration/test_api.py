"""The running server, over HTTP. Rules must hold here even when the browser is skipped."""

from __future__ import annotations

import http.client
import json
import shutil
import threading
from concurrent.futures import ThreadPoolExecutor

import pytest

from meridian.stages.s23_i18n import MESSAGES
from meridian.web import server

API = "/api/v1/stage23"


class Client:
    def __init__(self, port):
        self.port = port

    def raw(self, method, path, body=None, headers=None):
        con = http.client.HTTPConnection("127.0.0.1", self.port, timeout=20)
        try:
            con.request(method, path, body, headers or {})
            r = con.getresponse()
            return r.status, r.read().decode("utf-8"), dict(r.getheaders())
        finally:
            con.close()

    def call(self, method, path, user=None, body=None):
        h = {"Content-Type": "application/json"} | ({"X-Meridian-User": user} if user else {})
        status, text, _ = self.raw(method, API + path, None if body is None else json.dumps(body), h)
        return status, json.loads(text)

    def page(self, path, user=None):
        return self.raw("GET", path, headers={"Cookie": f"persona={user}"} if user else {})


@pytest.fixture
def start(demo_run, tmp_path, monkeypatch):
    monkeypatch.setenv("MERIDIAN_OUT", str(demo_run[1]))
    db = tmp_path / "api.db"
    shutil.copy(demo_run[2], db)
    running = []

    def go():
        s = server.make_server(db)
        threading.Thread(target=s.serve_forever, daemon=True).start()
        running.append(s)
        return s, Client(s.server_address[1])

    def stop(s):
        s.shutdown()
        s.server_close()
        s.RequestHandlerClass.app.db.close()
        running.remove(s)
    go.stop = stop
    yield go
    for s in list(running):
        stop(s)


@pytest.fixture
def api(start):
    return start()[1]


def first(api, user, state):
    return api.call("GET", f"/cases?state={state}", user)[1]["cases"][0]


def customer_case(api, state="matched"):
    c = first(api, "u-product-1", state)
    return c["case_id"], f"u-cust-{int(c['customer_id'][-2:])}"


def test_unknown_identity_is_401(api):
    for user in (None, "u-nobody"):
        status, body = api.call("GET", "/cases", user)
        assert status == 401 and body["error"]["code"] == "unknown_identity"


def test_wrong_tenant_and_role_are_403(api):
    case, owner = customer_case(api)
    other = "u-cust-1" if owner != "u-cust-1" else "u-cust-2"
    assert api.call("GET", f"/cases/{case}", "u-hosp-1")[0] == 403
    assert api.call("GET", "/cases", "u-hosp-1")[0] == 403
    assert api.call("GET", f"/cases/{case}", other)[0] == 403
    assert api.call("GET", "/economics", owner)[0] == 403
    assert api.call("POST", f"/cases/{case}/challenge", "u-analyst-1",
                    {"action_key": "k", "reason": "other"})[0] == 403


def test_other_divisions_cannot_read_reports_through_the_api(api):
    for path in ("/economics", "/cohorts", "/experiment", "/business-case", "/decisions", "/outcomes"):
        assert api.call("GET", path, "u-hosp-1")[0] == 403, path
        assert api.call("GET", path, "u-product-1")[0] == 200, path
    assert api.call("POST", "/scenarios", "u-hosp-1", {"changes": {"price_per_success_minor": 1}})[0] == 403


def test_reviewer_independence_enforced_by_server(api):
    """The challenger and whoever decided get 403; an independent reviewer gets 201."""
    made = first(api, "u-product-1", "resolved")
    case, owner = made["case_id"], f"u-cust-{int(made['customer_id'][-2:])}"
    decider = api.call("GET", f"/cases/{case}", "u-product-1")[1]["decisions"][-1]["actor"]
    assert api.call("POST", f"/cases/{case}/challenge", owner, {"action_key": "c1", "reason": "other"})[0] == 201
    review = {"action_key": "r1", "outcome": "uphold", "reason": "Checked against both feeds"}
    assert api.call("POST", f"/cases/{case}/review", owner, review)[0] == 403
    assert api.call("POST", f"/cases/{case}/correct", owner, {"action_key": "x"})[0] == 403
    assert api.call("POST", f"/cases/{case}/review", decider, review)[0] == 403
    free = next(r for r in ("u-reviewer-1", "u-reviewer-2") if r != decider)
    assert api.call("POST", f"/cases/{case}/review", free, review)[0] == 201


def test_replay_is_200_and_conflict_is_409(api):
    case, owner = customer_case(api)
    body = {"action_key": "web:1", "reason": "wrong_amount", "note": "short by $5"}
    s1, one = api.call("POST", f"/cases/{case}/challenge", owner, body)
    s2, two = api.call("POST", f"/cases/{case}/challenge", owner, body)
    assert (s1, s2) == (201, 200) and one["event_id"] == two["event_id"] and two["replayed"]
    s3, three = api.call("POST", f"/cases/{case}/challenge", owner, {**body, "reason": "other"})
    assert s3 == 409 and three["error"]["code"] == "action_key_conflict"


def test_forty_identical_requests_at_once_have_one_effect(api):
    case, owner = customer_case(api)
    body = {"action_key": "web:burst", "reason": "wrong_payment"}
    with ThreadPoolExecutor(40) as pool:
        got = list(pool.map(lambda _: api.call("POST", f"/cases/{case}/challenge", owner, body), range(40)))
    assert sorted(s for s, _ in got) == [200] * 39 + [201]
    assert len({b["event_id"] for _, b in got}) == 1
    log = api.call("GET", f"/cases/{case}", "u-product-1")[1]["events"]
    assert sum(e["type"] == "challenged" for e in log) == 1


def test_restart_keeps_an_open_challenge(start):
    s, api = start()
    case, owner = customer_case(api)
    api.call("POST", f"/cases/{case}/challenge", owner, {"action_key": "web:r", "reason": "other"})
    start.stop(s)
    _, again = start()
    assert again.call("GET", f"/cases/{case}", owner)[1]["state"] == "challenged"
    assert again.call("POST", f"/cases/{case}/challenge", owner, {"action_key": "web:r", "reason": "other"})[0] == 200


def test_customer_sees_the_steps_but_not_staff_details(api):
    c = first(api, "u-product-1", "corrected")
    v = api.call("GET", f"/cases/{c['case_id']}", f"u-cust-{int(c['customer_id'][-2:])}")[1]
    text = json.dumps(v)
    for hidden in ("u-analyst", "u-reviewer", "svc-", "thresholds", "score_bp", "candidates"):
        assert hidden not in text, hidden
    assert v["state"] == "corrected" and v["original_decision"]["b_ids"]
    rows = api.call("GET", "/cases", f"u-cust-{int(c['customer_id'][-2:])}")[1]["cases"]
    assert rows and all("score_bp" not in r and r["customer_id"] == c["customer_id"] for r in rows)


def test_first_visit_without_a_cookie_can_use_the_forms(api):
    """The first page shows the Head of Product, so the API must know that person too."""
    head = api.page("/compare")[2]
    cookie = head["Set-Cookie"].split(";")[0]
    s, text, _ = api.raw("POST", f"{API}/scenarios", json.dumps({"changes": {"candidate_cost_per_attempt_minor": 20}}),
                         {"Content-Type": "application/json", "Cookie": cookie})
    assert s == 201, text
    s, _, head = api.raw("GET", "/customer/es")
    assert s == 403 and "Set-Cookie" not in head


def test_pages_give_the_planted_lookalike_figure_and_never_say_fixed(api):
    """Version 1.1 stopped 4 of the 6 planted lookalikes. The pages once said it "fixed those known shapes"."""
    for path in ("/", "/compare"):
        text = " ".join(api.page(path)[1].split())
        assert "1.1 stopped 4 of the 6 and still fell for 2" in text, path
        assert "known shapes" not in text, path


def test_comparison_download(api):
    s, text, head = api.page("/compare.csv")
    assert s == 200 and head["Content-Type"].startswith("text/csv")
    assert "contribution_minor,525000,525000" in text and "verdict,,hold" in text and "synthetic" in text
    assert api.page("/compare.csv", "u-cust-1")[0] == 403 and api.page("/compare.csv", "u-hosp-1")[0] == 403


def test_scenario_variant_leaves_the_baseline(api):
    who = "u-product-1"
    before = api.call("GET", "/economics", who)[1]
    assert before["baseline"]["contribution_minor"] == before["candidate"]["contribution_minor"] == 525000
    s, v = api.call("POST", "/scenarios", who, {"changes": {"candidate_cost_per_attempt_minor": 20}})
    assert s == 201 and v["parent_id"] == "SCN-FY27-BASE" and v["candidate"]["contribution_minor"] == 750000
    again = api.call("GET", f"/economics?scenario={v['scenario_id']}", who)[1]
    assert again["recommendation"].startswith("Run a limited")
    assert api.call("GET", "/economics", who)[1] == before
    assert api.call("POST", "/scenarios", who, {"changes": {"price_per_success_minor": 200}})[0] == 200


@pytest.mark.parametrize("body", [
    {"changes": {"seed": 1}}, {"changes": {"nonsense": 1}}, {"changes": {"cases_per_arm": 0}},
    {"changes": {"candidate_success_bp": 10001}}, {"changes": {"price_per_success_minor": "lots"}},
    {"changes": {"price_per_success_minor": None}}, {"changes": {"price_per_success_minor": 1.5}},
    {"changes": {"price_per_success_minor": True}}, {"changes": [1]}, {}, {"changes": {}, "extra": 1}])
def test_bad_scenarios_are_400(api, body):
    status, out = api.call("POST", "/scenarios", "u-product-1", body)
    assert status == 400, out


@pytest.mark.parametrize("raw", [b"{", b"[1]", b"\xff\xfe", b"", b'{"action_key": 7, "reason": "other"}',
                                 b'{"action_key": "k", "reason": ["other"]}', b'{"action_key": "k"}',
                                 b'{"action_key": "k", "reason": "other", "state": "corrected"}'])
def test_malformed_bodies_are_400_not_500(api, raw):
    case, owner = customer_case(api)
    s, text, _ = api.raw("POST", f"{API}/cases/{case}/challenge", raw,
                         {"X-Meridian-User": owner, "Content-Type": "application/json"})
    assert s == 400, text


def test_wrong_state_and_missing_things(api):
    case, _ = customer_case(api)
    who = "u-reviewer-1"
    assert api.call("POST", f"/cases/{case}/correct", who, {"action_key": "a"})[0] == 409
    assert api.call("GET", "/cases/CASE-999999", who)[0] == 404
    assert api.call("GET", "/nothing", who)[0] == 404
    assert api.call("GET", "/economics?scenario=SCN-NOPE", who)[0] == 400


def test_other_sites_cannot_reach_the_app(api):
    h = {"X-Meridian-User": "u-product-1", "Content-Type": "application/json"}
    assert api.raw("GET", f"{API}/cases", headers={**h, "Host": "evil.test"})[0] == 403
    assert api.raw("POST", f"{API}/scenarios", "{}", {**h, "Origin": "http://evil.test"})[0] == 403
    form = {"X-Meridian-User": "u-product-1", "Content-Type": "application/x-www-form-urlencoded"}
    assert api.raw("POST", f"{API}/scenarios", "changes=1", form)[0] == 400
    assert api.raw("POST", f"{API}/scenarios", "x" * 40_000, h)[0] == 400


def test_pages_have_security_headers_and_hide_errors(api, monkeypatch):
    s, text, head = api.page("/")
    assert s == 200 and "script-src 'self'" in head["Content-Security-Policy"] and "Python" not in head["Server"]
    assert "<script>" not in text and " style=" not in text and "onclick" not in text
    monkeypatch.setattr("meridian.web.server.decisions.all_latest", lambda _: 1 / 0)
    s, text, _ = api.page("/")
    assert s == 500 and "by zero" not in text and "Traceback" not in text


def test_every_page_loads_for_the_right_person(api):
    case, owner = customer_case(api)
    for path in ("/", "/compare", "/pricing", "/business-case", "/inbox", f"/case/{case}"):
        assert api.page(path)[0] == 200, path
        assert api.page(path, owner)[0] == 403, path
        assert api.page(path, "u-hosp-1")[0] == 403, path
    for lang in ("en", "es"):
        s, text, _ = api.page(f"/customer/{lang}/{case}", owner)
        assert s == 200 and f'<html lang="{lang}">' in text
        assert api.page(f"/customer/{lang}", owner)[0] == 200
        assert api.page(f"/customer/{lang}/{case}")[0] == 403
    assert api.page("/nope")[0] == 404 and api.page("/static/../server.py")[0] == 404


def test_text_from_people_is_escaped(api):
    case, owner = customer_case(api)
    api.call("POST", f"/cases/{case}/challenge", owner,
             {"action_key": "x", "reason": "other", "note": "<script>alert(1)</script>"})
    text = api.page(f"/case/{case}")[1]
    assert "<script>alert" not in text and "&lt;script&gt;alert" in text


def test_localized_copy_complete():
    en, es = MESSAGES["en"], MESSAGES["es"]
    assert set(en) == set(es) and all(v.strip() for v in es.values())
    same = {k for k in en if en[k] == es[k]}
    assert not same, f"not translated: {same}"


def test_customer_who_asks_for_a_person_gets_an_answer(api):
    case, owner = customer_case(api)
    assert api.call("POST", f"/cases/{case}/escalate", owner, {"action_key": "esc-1"})[0] == 201
    assert "Asked for a person</strong>" in api.page("/inbox", "u-analyst-1")[1]
    assert "Answer the customer" in api.page(f"/case/{case}", "u-analyst-1")[1]
    status, _ = api.call("POST", f"/cases/{case}/answer", "u-analyst-1",
                         {"action_key": "ans-1", "message": "We are <b>checking</b> it."})
    assert status == 201
    text = api.page(f"/customer/es/{case}", owner)[1]
    assert "Una persona le respondió" in text and "&lt;b&gt;checking" in text


def test_old_evidence_is_flagged_and_cannot_be_exported(start, demo_run):
    from meridian.core import evidence
    from meridian.stages import s23_export, s23_pipeline
    s, client = start()
    db = s.RequestHandlerClass.app.db
    assert "out of date" not in client.page("/")[1]
    evidence.withdraw(db, "EV-230008", "the vendor changed its price list")
    assert "Some evidence is out of date.</strong> EV-230008" in client.page("/")[1]
    with pytest.raises(evidence.EvidenceError, match="EV-230008"):
        s23_export.build(db, demo_run[0]["results"], s23_pipeline.load_truth(s23_pipeline.paths.FEEDS))


def test_opening_the_store_under_a_new_policy_invalidates_old_results(demo_run, tmp_path, monkeypatch):
    from meridian.core import evidence
    from meridian.stages import s23_pipeline
    from meridian.stages.s23_config import config
    db_path = tmp_path / "old.db"
    shutil.copy(demo_run[2], db_path)
    monkeypatch.setitem(config(), "policy_version", "policy-next")
    db = s23_pipeline.open_store(db_path)
    try:
        assert evidence.get(db, "EV-230001")["validity"] == "invalidated"
        assert evidence.get(db, "EV-230013")["validity"] == "current", "a public wage figure does not depend on policy"
    finally:
        db.close()


def test_customer_error_page_is_in_their_language(api):
    case, owner = customer_case(api)
    other = "u-cust-1" if owner != "u-cust-1" else "u-cust-2"
    status, text, _ = api.page(f"/customer/es/{case}", other)
    assert status == 403 and "No puede abrir esta página" in text and "Business case" not in text


def test_nested_or_mistyped_json_is_400(api):
    case = first(api, "u-analyst-1", "in_review")["case_id"]
    for bad in ([["x"]], [{}]):
        assert api.call("POST", f"/cases/{case}/review", "u-analyst-1",
                        {"action_key": "k1", "outcome": "match", "reason": "Looks right", "b_ids": bad})[0] == 400
    assert api.call("POST", "/scenarios", "u-product-1", {"changes": {}, "parent_id": ["x"]})[0] == 400
    h = {"Content-Type": "application/json", "X-Meridian-User": "u-product-1"}
    assert api.raw("POST", API + "/scenarios", "[" * 30000, h)[0] == 400
