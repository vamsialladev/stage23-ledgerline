"""Speed on this machine. It has its own report, because timings are never the same twice."""

from __future__ import annotations

import http.client
import json
import os
import platform
import statistics
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

from meridian import paths
from meridian.stages import s23_matching, s23_pipeline
from meridian.stages.s23_cases import Cases
from meridian.stages.s23_config import config, identify

TS = "2027-01-04T09:00:00Z"
Job = tuple[str, str, str, str | None]


def _ms(samples: list[float]) -> dict[str, float]:
    q = statistics.quantiles(samples, n=100)
    return {"p50_ms": round(q[49] * 1000, 2), "p95_ms": round(q[94] * 1000, 2), "n": len(samples)}


def _matching(folder: Path) -> dict[str, Any]:
    db = s23_pipeline.open_store(folder / "match.db")
    s23_pipeline.load_feeds(db, paths.FEEDS, TS)
    cases = Cases(db)
    a, b = cases._feed("A"), cases._feed("B")
    db.close()
    out: dict[str, Any] = {"payments": len(a)}
    for arm in ("baseline", "candidate"):
        times = []
        for _ in range(20):
            t = time.perf_counter()
            s23_matching.match_all(a, b, arm, config()["matching"])
            times.append(time.perf_counter() - t)
        out[arm] = _ms(times) | {"payments_per_second_at_p50": round(len(a) / statistics.median(times))}
    return out


def _api(folder: Path, workers: int, total: int) -> dict[str, Any]:
    from meridian.web import server
    path = folder / "api.db"
    db = s23_pipeline.open_store(path)
    s23_pipeline.load_feeds(db, paths.FEEDS, TS)
    cases = Cases(db)
    cases.run_matching()
    targets = [r for r in cases.list(identify("u-product-1")) if r["state"] == "matched"][:total]
    db.close()
    srv = server.make_server(path)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    port = srv.server_address[1]

    def one(job: Job) -> tuple[float, int]:
        method, url, user, body = job
        con = http.client.HTTPConnection("127.0.0.1", port, timeout=30)
        t = time.perf_counter()
        con.request(method, url, body, {"X-Meridian-User": user, "Content-Type": "application/json"})
        r = con.getresponse()
        r.read()
        con.close()
        return time.perf_counter() - t, r.status

    base = "/api/v1/stage23/cases/"
    reads: list[Job] = [("GET", base + r["case_id"], "u-product-1", None) for r in targets]
    writes: list[Job] = [("POST", f"{base}{r['case_id']}/challenge", f"u-cust-{int(r['customer_id'][-2:])}",
                          json.dumps({"action_key": f"bench:{r['case_id']}", "reason": "other"})) for r in targets]
    out: dict[str, Any] = {"concurrent_clients": workers}
    for name, jobs in (("read_case", reads), ("challenge", writes)):
        t = time.perf_counter()
        with ThreadPoolExecutor(workers) as pool:
            got = list(pool.map(one, jobs))
        took = time.perf_counter() - t
        out[name] = _ms([g[0] for g in got]) | {"errors": sum(g[1] >= 400 for g in got),
                                                "requests_per_second": round(len(jobs) / took)}
    srv.shutdown()
    srv.server_close()
    srv.RequestHandlerClass.app.db.close()
    return out


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        body = {"label": "synthetic · measured",
                "machine": {"system": platform.system(), "python": platform.python_version(), "cpus": os.cpu_count()},
                "matching": _matching(Path(tmp)), "api": _api(Path(tmp), 20, 300),
                "limits": "One laptop, one process, SQLite, 424 payments. It says nothing about a hosted service.",
                "command": "python -m meridian bench"}
    s23_pipeline.write_json(paths.reports() / "bench.json", body)
    print(json.dumps(body, indent=2))
    return 0
