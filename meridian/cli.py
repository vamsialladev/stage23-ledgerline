"""Commands: setup, seed, demo, scenarios, test, export, reset, serve and bench. All run offline."""

from __future__ import annotations

import argparse
import json
import subprocess  # noqa: S404
import sys

from meridian import __version__, paths
from meridian.core.db import NotSynthetic, reset
from meridian.core.money import fmt


def cmd_setup(_: argparse.Namespace) -> int:
    from meridian.stages import s23_pipeline
    if sys.version_info < (3, 11):  # noqa: UP036
        print("Python 3.11 or newer is needed.")
        return 1
    s23_pipeline.open_store().close()
    print(f"Ready. Meridian AI Office {__version__}, database at {paths.db_path()}")
    return 0


def cmd_seed(_: argparse.Namespace) -> int:
    from meridian.stages import s23_pipeline
    print(f"Feeds written to {s23_pipeline.seed()}")
    return 0


def cmd_demo(_: argparse.Namespace) -> int:
    from meridian.stages import s23_pipeline
    out = s23_pipeline.demo()
    r = out["results"]
    c, m = r["comparison"], r["matching"]
    print("Stage 23, Ledgerline (fictional product, synthetic data)")
    print(f"  At $0.65 an attempt: baseline {fmt(c['baseline']['contribution_minor'])}, candidate "
          f"{fmt(c['candidate']['contribution_minor'])}. {c['recommendation']}.")
    print(f"  At $0.20 an attempt: candidate {fmt(r['cheaper']['candidate']['contribution_minor'])}. "
          f"{r['cheaper']['recommendation']}.")
    for arm in ("baseline", "candidate"):
        print(f"  Ledger, {arm}: {m[arm]['resolved']} of {m[arm]['cases']} settled alone, "
              f"{m[arm]['false_matches']} wrong matches")
    print(f"  Exports: {sum(f['count'] for f in out['manifest']['files'])} records in {paths.exports()}")
    return 0


def cmd_scenarios(_: argparse.Namespace) -> int:
    from meridian.stages import s23_pipeline, s23_scenarios
    out = s23_scenarios.run_all()
    s23_pipeline.write_json(paths.reports() / "scenarios_observed.json", out)
    for r in out["results"]:
        print(f"  {r['scenario']} {r['name']}: {'passed' if r['passed'] else 'FAILED ' + json.dumps(r['differences'])}")
    print(f"{out['passed']} of {out['total']} passed")
    return 0 if out["passed"] == out["total"] else 1


def cmd_test(args: argparse.Namespace) -> int:
    return subprocess.call([sys.executable, "-m", "pytest", *args.rest])  # noqa: S603


def cmd_export(_: argparse.Namespace) -> int:
    from meridian.stages import s23_export
    from meridian.web import snapshot
    problems = s23_export.verify() if (paths.exports() / "manifest.json").exists() else ["run `demo` first"]
    if not problems:
        problems = snapshot.write()
    for p in problems:
        print(f"  PROBLEM {p}")
    print("Export blocked." if problems else f"Snapshot written to {paths.snapshot()}. Hygiene scan clean.")
    return 1 if problems else 0


def cmd_reset(_: argparse.Namespace) -> int:
    try:
        print("Synthetic database removed." if reset(paths.db_path()) else "Nothing to reset.")
    except NotSynthetic as exc:
        print(f"Refused: {exc}")
        return 1
    return 0


def cmd_serve(args: argparse.Namespace) -> int:
    from meridian.web import server
    return server.run(args.port)


def cmd_bench(_: argparse.Namespace) -> int:
    from meridian.stages import s23_bench
    return s23_bench.main()


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(prog="python -m meridian", description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    for name, fn, text in (
            ("setup", cmd_setup, "check Python and create the local database"),
            ("seed", cmd_seed, "write the two synthetic feeds from the fixed seed"),
            ("demo", cmd_demo, "rebuild everything from the seed and write reports and exports"),
            ("scenarios", cmd_scenarios, "run scenario fixtures 07, 08 and 09"),
            ("export", cmd_export, "write the read-only public snapshot after a hygiene scan"),
            ("reset", cmd_reset, "delete the synthetic database (refuses any other file)"),
            ("bench", cmd_bench, "measure matching and API speed on this machine")):
        sub.add_parser(name, help=text).set_defaults(fn=fn)
    t = sub.add_parser("test", help="run pytest; extra arguments are passed on")
    t.add_argument("rest", nargs=argparse.REMAINDER)
    t.set_defaults(fn=cmd_test)
    s = sub.add_parser("serve", help="start the local app on localhost")
    s.add_argument("--port", type=int, default=8023)
    s.set_defaults(fn=cmd_serve)
    args = p.parse_args(argv)
    return args.fn(args)
