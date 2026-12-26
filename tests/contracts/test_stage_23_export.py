"""The export is what other programs read. These tests are the contract."""

from __future__ import annotations

import hashlib
import json

import pytest
from jsonschema import Draft202012Validator

from meridian import paths
from meridian.stages import s23_export
from meridian.stages.s23_config import config


def schema(name):
    body = json.loads((paths.CONTRACTS / f"{name}.schema.json").read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(body)
    return Draft202012Validator(body)


@pytest.fixture(scope="module")
def folder(demo_run):
    return demo_run[1] / "exports" / "stage-23"


def load(folder, name):
    return json.loads((folder / f"{name}.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("name", s23_export.RECORDS)
def test_stage23_export_schema(folder, name):
    body = load(folder, name)
    errors = [f"{list(e.path)}: {e.message}" for e in schema(f"stage-23-{name.replace('_', '-')}").iter_errors(body)]
    assert not errors, errors[:3]


def test_manifest_schema_and_checksums(folder):
    m = load(folder, "manifest")
    assert not list(schema("stage-23-manifest").iter_errors(m))
    for f in m["files"]:
        raw = (folder / f["name"]).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == f["sha256"] and len(json.loads(raw)["records"]) == f["count"]
    assert m["fixture_inputs"] == [] and s23_export.verify(folder) == []


def test_changed_file_is_detected(folder, tmp_path):
    for p in folder.iterdir():
        (tmp_path / p.name).write_bytes(p.read_bytes())
    (tmp_path / "appeals.json").write_text("{}")
    assert s23_export.verify(tmp_path) == ["appeals.json does not match its checksum"]


@pytest.mark.parametrize("name", ["scenario", "case-event", "decision", "evidence"])
def test_shared_schemas_are_valid(name):
    schema(name)


def test_full_events_and_scenarios_match_the_shared_schemas(demo_run):
    from meridian.core import events, scenario
    from meridian.stages import s23_pipeline as pipeline
    db = pipeline.open_store(demo_run[2])
    try:
        v = schema("case-event")
        rows = [events.as_dict(r) for r in db.rows("SELECT * FROM case_events")]
        assert len(rows) > 424 and not [e for r in rows for e in v.iter_errors(r)]
        ids = [r["scenario_id"] for r in db.rows("SELECT scenario_id FROM scenarios")]
        assert len(ids) == 2 and not [e for i in ids for e in schema("scenario").iter_errors(scenario.get(db, i))]
    finally:
        db.close()


# Small readers, one per use: each reads only the fields it needs.

def test_a_reader_can_follow_a_dispute(folder):
    cases = {c["case_id"]: c for c in load(folder, "disputed_exceptions")["records"]}
    assert len(cases) >= 40 and all(c["source_records"] and c["tenant"] == "t-fins" for c in cases.values())
    for p in load(folder, "resolution_proposals")["records"]:
        assert cases[p["case_id"]]["open"] and p["requires_human_approval"]
    appeals = load(folder, "appeals")["records"]
    assert {a["outcome"] for a in appeals} == {"correct", "uphold", None}
    for a in appeals:
        assert a["original_decision"]["b_ids"] is not None and cases[a["case_id"]]["disputed"]
        if a["correction"]:
            assert a["correction"]["applied_by"] != a["original_decision"]["actor"]


def test_a_reader_can_reconcile_outcome_counts(folder):
    c = load(folder, "outcome_counts")["records"][0]
    assert c["cases"] == sum(c["by_state"].values())
    assert c["cases"] == c["matched_automatically"] + c["routed_to_review"] + c["exceptions"]
    assert 0 < c["unresolved_value_minor"] < c["total_value_minor"]


def test_a_reader_can_benchmark_on_the_tasks(folder):
    tasks = load(folder, "representative_tasks")["records"]
    assert len({t["kind"] for t in tasks}) == 12
    for t in tasks:
        have = {r["record_id"] for r in t["settlement_records"]}
        assert set(t["expected_b_ids"]) <= have


def test_a_reader_can_tie_costs_to_evidence(folder):
    ids = {e["evidence_id"] for e in load(folder, "evidence")["records"]}
    costs = load(folder, "cost_entries")["records"]
    assert {c["evidence_id"] for c in costs} <= ids and {c["kind"] for c in costs} == {"forecast"}
    for c in costs:
        if c["arm"]:
            assert c["amount_minor"] == -c["unit_cost_minor"] * c["quantity"]
    plans = load(folder, "product_economics")["records"]
    assert {p["evidence_id"] for p in plans} <= ids and sum(p["proposed"] for p in plans) == 1


def test_a_reader_can_read_versioned_records(folder):
    m, ids = load(folder, "manifest"), {e["evidence_id"] for e in load(folder, "evidence")["records"]}
    assert m["data_version"] == config()["data_version"] and m["policy_version"] == config()["policy_version"]
    for d in load(folder, "decisions")["records"]:
        assert set(d["evidence_ids"]) <= ids and d["approver"] != d["recommender"] and d["dissent"]


def test_a_reader_gets_labels_on_everything(folder):
    for name in s23_export.RECORDS:
        for r in load(folder, name)["records"]:
            if name != "decisions":
                assert r["origin"] in ("synthetic", "public") and r["status"] in ("measured", "projected", "target")
            assert not r.get("fixture")
