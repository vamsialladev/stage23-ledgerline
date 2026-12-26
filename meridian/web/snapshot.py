"""The public, read-only snapshot, and the hygiene scan it must pass before anything is written to its folder."""

from __future__ import annotations

import csv
import io
import json
import re
from pathlib import Path
from typing import Any

from meridian import paths
from meridian.core import decisions
from meridian.core.approvals import Identity
from meridian.stages import s23_export, s23_pipeline
from meridian.stages.s23_cases import Cases
from meridian.web.pages import Site

STATIC = Path(__file__).parent / "static"
PATTERNS = {
    "a private file name": r"\bprivate-[a-z]+|\bHANDOFF\.md",
    "a credential": r"\bsk-[A-Za-z0-9_-]{16,}|\bAKIA[0-9A-Z]{16}\b|\bgh[pousr]_[A-Za-z0-9]{20,}"
                    r"|-----BEGIN [A-Z ]*PRIVATE KEY|\bxox[abp]-[0-9A-Za-z-]{10,}",
    "an unverified figure": r"·\s*unverified|\"status\":\s*\"unverified\"",
    "an unsupported experience claim": r"\b(?:I|we) (?:managed|led|grew|saved|increased revenue)\b"
                                       r"|\bour (?:real )?customers (?:saw|saved)\b|\bin production at\b",
    "a personal path or address": r"[A-Z]:\\\\?Users\\|/home/\w+/|[\w.+-]+@(?!example\.)[\w-]+\.(?:com|org|net|io)\b",
}


def scan(files: dict[str, str]) -> list[str]:
    problems = []
    for name, text in files.items():
        for what, pattern in PATTERNS.items():
            hit = re.search(pattern, text, re.IGNORECASE if "claim" in what else 0)
            if hit:
                problems.append(f"{name} contains {what}: {hit.group(0)[:40]!r}")
        if name.endswith(".html"):
            if "synthetic data" not in text and "invent" not in text and "made-up" not in text:
                problems.append(f"{name} does not say its data is synthetic")
            if "<form" in text:
                problems.append(f"{name} contains a form; the snapshot is read-only")
    return problems


def _csv(rows: list[dict[str, Any]], fields: list[str]) -> str:
    buf = io.StringIO()
    w = csv.DictWriter(buf, fields, extrasaction="ignore", lineterminator="\n")
    w.writeheader()
    for r in rows:
        # A leading formula sign would run in a spreadsheet, so text cells never start with one.
        w.writerow({k: f"'{v}" if isinstance(v, str) and v[:1] in "=+-@" else v for k, v in r.items()})
    return buf.getvalue()


def build(db_path: Path | None = None) -> dict[str, str]:
    site = Site(static=True)
    db = s23_pipeline.open_store(db_path)
    try:
        cases = Cases(db)
        who = Identity("svc-snapshot", "Snapshot", "service", cases.tenant)
        rows = cases.list(who)
        if not rows:
            raise FileNotFoundError("run `python -m meridian demo` first")
        r = {k: json.loads((paths.reports() / f"{f}.json").read_text(encoding="utf-8"))
             for k, f in s23_pipeline.REPORT_FILES.items()}
        plain = [x["case_id"] for x in rows if x["state"] == "matched"][:10]
        chosen = [x for x in rows if x["state"] != "matched" or x["route"] != "auto_matched" or x["case_id"] in plain]
        base = {"scenario_id": r["comparison"]["scenario_id"], "parent_id": None}
        files = {"index.html": site.home(r, decisions.all_latest(db)),
                 "compare.html": site.compare(r["comparison"]["assumptions"], r["comparison"], base, r["sensitivity"],
                                              r["matching"], r["ledger_spread"], r["lookalikes"]),
                 "pricing.html": site.pricing(r), "business-case.html": site.business_case(r),
                 "inbox.html": site.inbox(chosen, r["outcome"], total=len(rows))}
        for x in chosen:
            files[f"case-{x['case_id']}.html"] = site.case(cases.view(who, x["case_id"]))
        example = next(x["case_id"] for x in rows if x["state"] == "corrected")
        for lang in ("en", "es"):
            files[f"customer-{lang}.html"] = site.customer_case(cases.view(who, example), lang)
    finally:
        db.close()
    for name in ("app.css", "app.js"):
        files[name] = (STATIC / name).read_text(encoding="utf-8")
    for name in (*(f"{x}.json" for x in s23_export.RECORDS), "manifest.json"):
        files[f"data/{name}"] = (paths.exports() / name).read_text(encoding="utf-8")
    files["data/cases.csv"] = _csv(chosen, ["case_id", "customer_id", "value_minor", "currency", "route", "reason",
                                            "state", "updated_at"])
    files["data/comparison.csv"] = Site.comparison_csv(r["comparison"]["assumptions"], r["comparison"],
                                                       base["scenario_id"])
    files["data/plans.csv"] = _csv([*r["book"]["plans"], r["premium"]["proposed"]],
                                   ["plan_id", "name", "customers", "monthly_cases", "revenue_minor",
                                    "contribution_minor", "support_minor", "contribution_after_support_minor",
                                    "payback_months", "label"])
    return files


def write(db_path: Path | None = None) -> list[str]:
    """Scan first, then write. If anything is found, no file is written."""
    try:
        files = build(db_path)
    except FileNotFoundError as exc:
        return [str(exc)]
    problems = scan(files)
    if problems:
        return problems
    out = paths.snapshot()
    for old in (p for p in out.rglob("*") if p.is_file()):
        old.unlink()
    for name, text in files.items():
        p = out / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8", newline="\n")
    s23_pipeline.write_json(paths.reports() / "hygiene_scan.json",
                            {"files_scanned": len(files), "patterns": sorted(PATTERNS), "problems": problems,
                             "command": "python -m meridian export"})
    return []
