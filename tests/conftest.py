from __future__ import annotations

import json

import pytest

from meridian import paths
from meridian.core import scenario
from meridian.stages import s23_pipeline as pipeline


@pytest.fixture(scope="session")
def base():
    return scenario.load_baseline(paths.CONFIG / "baseline.json")


@pytest.fixture
def assumptions(base):
    return dict(base["assumptions"])


@pytest.fixture(scope="session")
def demo_run(tmp_path_factory):
    """One full demo in a temporary folder: (summary, output folder, database path)."""
    root = tmp_path_factory.mktemp("demo")
    mp = pytest.MonkeyPatch()
    mp.setenv("MERIDIAN_OUT", str(root))
    try:
        out = pipeline.demo(root / "demo.db")
    finally:
        mp.undo()
    return out, root, root / "demo.db"


@pytest.fixture
def db(tmp_path):
    d = pipeline.open_store(tmp_path / "t.db")
    yield d
    d.close()


@pytest.fixture(scope="session")
def truth():
    return json.loads((paths.FEEDS / "ground_truth.json").read_text(encoding="utf-8"))


@pytest.fixture
def ledger_db(db):
    """Both feeds imported and matched, before any person has acted."""
    from meridian.stages.s23_cases import Cases
    pipeline.load_feeds(db, paths.FEEDS, "2027-01-04T09:00:00Z")
    cases = Cases(db)
    cases.run_matching()
    return cases


@pytest.fixture
def ledger_db_with_wrong_matches(db, monkeypatch):
    """As `ledger_db`, with the twin-payee control off, so the planted suffix twins are matched wrongly.

    The control stops those two, but not every lookalike: v1.1 still falls for held-out shapes. The challenge and
    correction path must keep working on a wrong match, so these tests need one.
    """
    from meridian.stages.s23_cases import Cases
    from meridian.stages.s23_config import config
    monkeypatch.setitem(config()["controls"], "twin_payee_review", False)
    pipeline.load_feeds(db, paths.FEEDS, "2027-01-04T09:00:00Z")
    cases = Cases(db)
    cases.run_matching()
    return cases
