"""The Results Explorer's figures come from the saved reports, and its data is the snapshot's. Synthetic data only."""

from __future__ import annotations

import dataclasses
import re

import pytest

from explorer import figures as fx

GOOD = next(f for f in fx.load() if f.id == "heldout-new")


def test_every_figure_reads_what_is_published():
    assert fx.problems() == []


def test_the_exports_it_reads_are_the_ones_in_the_manifest():
    assert fx.changed_exports() == []


@pytest.mark.parametrize(
    ("change", "says"),
    [
        ({"expect": "0 of 180"}, "expects '0 of 180'"),
        ({"fields": ["holdout.nothing", "holdout.cases"]}, "cannot read"),
        ({"file": "reports/stage-23/nothing.json"}, "cannot read"),
        ({"group": "other"}, "unknown group"),
        ({"result": "GREAT"}, "unknown result"),
    ],
)
def test_a_wrong_figure_is_caught(change, says):
    assert any(says in p for p in fx.problems([dataclasses.replace(GOOD, **change)]))


def test_a_repeated_id_is_caught():
    assert any("duplicate id" in p for p in fx.problems([GOOD, GOOD]))


def test_values_are_written_the_way_people_read_them():
    assert [fx.render(-1892000, "usd"), fx.render(65, "cents"), fx.render(8500, "bp")] == ["-$18,920", "$0.65", "85%"]
    assert [fx.render(None, "months"), fx.render(0.6, "months"), fx.render(84636, "plain")] == [
        "never",
        "0.6 months",
        "84,636",
    ]


def test_search_filters_by_text_and_part():
    figures = fx.load()
    assert fx.search(figures, "", []) == figures
    assert {f.id for f in fx.search(figures, "84 of 180", [])} == {"heldout-new"}
    assert all(f.group == "business" for f in fx.search(figures, "", ["business"]))


def test_the_explorer_only_reads():
    """No network, no database, no writing, no key, and no import of the app that could change a record."""
    for name in ("streamlit_app.py", "figures.py", "real.py"):
        code = (fx.ROOT / "explorer" / name).read_text(encoding="utf-8")
        assert not re.search(
            r"write_|open\(|requests|urllib|sqlite|environ|secrets|subprocess|\bmeridian\b(?!-ai-office)", code
        ), name
