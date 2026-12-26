from __future__ import annotations

import json
import re
import sqlite3

import pytest

from meridian import cli, paths
from meridian.web import snapshot


@pytest.fixture
def built(demo_run, monkeypatch):
    monkeypatch.setenv("MERIDIAN_OUT", str(demo_run[1]))
    return snapshot.build(demo_run[2])


def test_snapshot_is_clean_read_only_and_linked(built):
    assert snapshot.scan(built) == []
    for name, text in built.items():
        if name.endswith(".html"):
            assert "<form" not in text and "/api/" not in text
            for href in re.findall(r'(?:href|src)="([^"#?]+)', text):
                assert href.startswith("data:") or href in built, f"{name} links to missing {href}"


@pytest.mark.parametrize("bad", [
    "see private-stories.md", "key sk-abcdefghijklmnop1234", "AKIA" + "ABCDEFGHIJKLMNOP", "$5 · unverified",
    "I led a team of 20", "C:\\Users\\someone\\file", "write to a.person@company.com"])
def test_hygiene_scan_blocks_and_writes_nothing(monkeypatch, tmp_path, bad):
    monkeypatch.setenv("MERIDIAN_OUT", str(tmp_path))
    monkeypatch.setattr(snapshot, "build", lambda _=None: {"index.html": f"synthetic data {bad}"})
    assert snapshot.write() and not (tmp_path / "dist").exists()


def test_csv_cannot_start_a_formula():
    assert "'=1+1" in snapshot._csv([{"a": "=1+1"}], ["a"])


def test_reset_command_removes_only_synthetic_files(tmp_path, monkeypatch, capsys):
    mine = tmp_path / "real.db"
    c = sqlite3.connect(mine)
    c.execute("CREATE TABLE customers (x)")
    c.commit()
    c.close()
    monkeypatch.setenv("MERIDIAN_DB", str(mine))
    assert cli.main(["reset"]) == 1 and mine.exists() and "Refused" in capsys.readouterr().out
    monkeypatch.setenv("MERIDIAN_DB", str(tmp_path / "ours.db"))
    assert cli.main(["setup"]) == 0 and cli.main(["reset"]) == 0
    assert not (tmp_path / "ours.db").exists()


def test_hygiene_report_matches_the_snapshot(built):
    saved = json.loads((paths.ROOT / "reports" / "stage-23" / "hygiene_scan.json").read_text(encoding="utf-8"))
    assert saved["files_scanned"] == len(built) and saved["problems"] == []
