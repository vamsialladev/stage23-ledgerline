"""The local app: versioned JSON API and pages, on localhost only. Every rule that matters is checked here."""

from __future__ import annotations

import json
import re
import threading
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlsplit

from meridian import __version__, paths
from meridian.core import decisions, evidence, scenario
from meridian.core.approvals import AccessError, Identity, UnknownIdentity, require_role, require_tenant
from meridian.core.db import Database
from meridian.core.events import ActionKeyConflict
from meridian.stages import s23_economics as econ
from meridian.stages import s23_pipeline
from meridian.stages.s23_cases import Cases, InvalidRequest, InvalidState, NotFound
from meridian.stages.s23_config import identify
from meridian.stages.s23_i18n import LANGS, MESSAGES
from meridian.web.pages import Site

STATIC = Path(__file__).parent / "static"
TYPES = {"app.css": "text/css; charset=utf-8", "app.js": "text/javascript; charset=utf-8"}
MAX_BODY = 32_768
STAFF = ("analyst", "reviewer", "product")
CSP = ("default-src 'none'; style-src 'self'; script-src 'self'; img-src 'self' data:; connect-src 'self'; "
       "form-action 'self'; base-uri 'none'; frame-ancestors 'none'")
CASE = r"(CASE-\d{6})"


class App:
    """Everything the handler needs. One per server, shared by its threads."""

    def __init__(self, db: Database):
        self.db = db
        self.cases = Cases(db)
        self.site = Site()
        self.write_lock = threading.Lock()

    def report(self, name: str) -> dict[str, Any]:
        path = paths.reports() / f"{name}.json"
        if not path.exists():
            raise NotFound("The reports are missing. Run `python -m meridian demo` first.")
        return json.loads(path.read_text(encoding="utf-8"))

    def reports(self) -> dict[str, Any]:
        return {k: self.report(f) for k, f in s23_pipeline.REPORT_FILES.items()}

    def stale_evidence(self) -> frozenset[str]:
        now = self.cases.clock.now()
        return frozenset(e["evidence_id"] for e in evidence.all_records(self.db) if not evidence.is_current(e, now))


def product_staff(app: App, who: Identity) -> None:
    """Money, plans and decisions are for this product's own staff: not customers, not other divisions."""
    require_role(who, *STAFF)
    require_tenant(who, app.cases.tenant)


def economics(app: App, scenario_id: str) -> dict[str, Any]:
    s = scenario.get(app.db, scenario_id)
    return {"scenario_id": s["scenario_id"], "parent_id": s["parent_id"], "assumptions": s["assumptions"],
            **econ.compare(s["assumptions"]), "book": econ.book(s["assumptions"]),
            "premium": econ.premium_case(s["assumptions"])}


def body_fields(body: dict[str, Any], required: tuple[str, ...], optional: tuple[str, ...] = ()) -> dict[str, Any]:
    missing = [k for k in required if k not in body]
    unknown = sorted(set(body) - set(required) - set(optional))
    if missing or unknown:
        raise InvalidRequest("; ".join([f"missing {k}" for k in missing] + [f"unknown field {k}" for k in unknown]))
    return body


def api(app: App, method: str, path: str, query: dict[str, str], body: dict[str, Any], who: Identity) \
        -> tuple[int, dict[str, Any]]:
    c = app.cases
    if method == "GET":
        if path == "/cases":
            rows = c.list(who, query.get("route"), query.get("state"))
            return 200, {"cases": rows, "count": len(rows)}
        if m := re.fullmatch(f"/cases/{CASE}", path):
            return 200, c.view(who, m[1])
        if path == "/messages":
            lang = query.get("lang", "en")
            if lang not in LANGS:
                raise InvalidRequest("lang must be en or es")
            return 200, {"lang": lang, "messages": MESSAGES[lang]}
        product_staff(app, who)
        if path == "/economics":
            return 200, economics(app, query.get("scenario", scenario.BASELINE_ID))
        if path in ("/cohorts", "/experiment"):
            return 200, app.report(path[1:])
        if path == "/business-case":
            return 200, app.report("business_case")
        if path == "/decisions":
            return 200, {"decisions": decisions.all_latest(app.db)}
        if path == "/outcomes":
            return 200, c.outcome_counts()
    if method == "POST":
        with app.write_lock:
            if m := re.fullmatch(f"/cases/{CASE}/(challenge|review|correct|escalate|answer)", path):
                need, extra = {"challenge": (("action_key", "reason"), ("note", "lang")),
                               "review": (("action_key", "outcome", "reason"), ("b_ids",)),
                               "correct": (("action_key",), ()), "answer": (("action_key", "message"), ()),
                               "escalate": (("action_key",), ("lang",))}[m[2]]
                out = getattr(c, m[2])(who, m[1], **body_fields(body, need, extra))
                return 200 if out["replayed"] else 201, out
            if path == "/scenarios":
                product_staff(app, who)
                body_fields(body, ("changes",), ("parent_id",))
                if not isinstance(body["changes"], dict):
                    raise InvalidRequest("changes must be an object")
                if not isinstance(body.get("parent_id", ""), str):
                    raise InvalidRequest("parent_id must be text")
                parent = scenario.get(app.db, body.get("parent_id", scenario.BASELINE_ID))
                changes = {k: int(v) if isinstance(v, float) and v.is_integer() else v
                           for k, v in body["changes"].items()}
                changes = {k: v for k, v in changes.items() if parent["assumptions"].get(k) != v}
                econ.check({k: v for k, v in changes.items() if k in econ.LIMITS})
                if not changes:
                    return 200, economics(app, parent["scenario_id"])
                s = scenario.variant(app.db, parent["scenario_id"], changes, c.clock.now())
                return 201, economics(app, s["scenario_id"])
    raise NotFound("no such address")


STATUS = ((UnknownIdentity, 401, "unknown_identity"), (AccessError, 403, "not_allowed"), (NotFound, 404, "not_found"),
          (ActionKeyConflict, 409, "action_key_conflict"), (InvalidState, 409, "invalid_state"),
          (scenario.ScenarioError, 400, "invalid_scenario"), (ValueError, 400, "invalid_request"))


def explain(exc: Exception) -> tuple[int, str, str]:
    for kind, status, code in STATUS:
        if isinstance(exc, kind):
            return status, code, str(exc.args[0]) if exc.args else code
    return 500, "server_error", "Something went wrong here. Nothing was saved. Try again."


class Handler(BaseHTTPRequestHandler):
    server_version = "Meridian"
    sys_version = ""
    protocol_version = "HTTP/1.1"
    timeout = 30
    app: App

    def log_message(self, *args: Any) -> None:
        """Quiet by default: request lines can carry case IDs."""

    def _send(self, status: int, content: bytes, ctype: str, headers: dict[str, str] | None = None) -> None:
        self.send_response(status)
        for k, v in {"Content-Type": ctype, "Content-Length": str(len(content)), "Content-Security-Policy": CSP,
                     "X-Content-Type-Options": "nosniff", "Referrer-Policy": "same-origin",
                     "Cache-Control": "no-store", **(headers or {})}.items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(content)

    def _json(self, status: int, body: dict[str, Any]) -> None:
        self._send(status, json.dumps(body, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

    def _html(self, status: int, text: str, who: Identity | None = None) -> None:
        """The page says who you are viewing as, so its cookie must say the same, or the first form would fail."""
        cookie = {"Set-Cookie": f"persona={who.user_id}; Path=/; HttpOnly; SameSite=Strict"} if who else None
        self._send(status, text.encode("utf-8"), "text/html; charset=utf-8", cookie)

    def _cookie_user(self) -> str | None:
        try:
            jar = SimpleCookie(self.headers.get("Cookie", ""))
        except Exception:  # noqa: BLE001  a malformed cookie is the same as none
            return None
        return jar["persona"].value if "persona" in jar else None

    def _local(self) -> bool:
        """Only this computer, and only by name: stops another site from reaching the app through DNS tricks."""
        port = self.server.server_address[1]
        hosts = {f"{h}:{port}" for h in ("localhost", "127.0.0.1")}
        origin = self.headers.get("Origin")
        return self.headers.get("Host") in hosts and (origin is None or origin in {f"http://{h}" for h in hosts})

    def _body(self) -> bytes:
        try:
            size = int(self.headers.get("Content-Length", "0"))
        except ValueError as exc:
            raise InvalidRequest("bad Content-Length") from exc
        if not 0 <= size <= MAX_BODY:
            self.close_connection = True
            raise InvalidRequest("the request is too large")
        return self.rfile.read(size)

    def do_GET(self) -> None:
        self._handle("GET")

    def do_POST(self) -> None:
        self._handle("POST")

    def _handle(self, method: str) -> None:
        url = urlsplit(self.path)
        is_api = url.path.startswith("/api/")
        who = None
        try:
            if not self._local():
                self.close_connection = True
                self._json(403, {"error": {"code": "not_local", "message": "this app answers only on localhost"}})
                return
            raw = self._body() if method == "POST" else b""
            query = {k: v[-1] for k, v in parse_qs(url.query).items()}
            if url.path == "/api/v1/health":
                self._json(200, {"status": "ok", "version": __version__, "cases": self.app.db.count("cases")})
            elif is_api and url.path.startswith("/api/v1/stage23/"):
                who = identify(self.headers.get("X-Meridian-User") or self._cookie_user())
                body = {}
                if method == "POST":
                    if not (self.headers.get("Content-Type") or "").startswith("application/json"):
                        raise InvalidRequest("send JSON")
                    try:
                        body = json.loads(raw or b"{}")
                    except RecursionError as exc:
                        raise InvalidRequest("the JSON is nested too deeply") from exc
                    if not isinstance(body, dict):
                        raise InvalidRequest("send a JSON object")
                self._json(*api(self.app, method, url.path.removeprefix("/api/v1/stage23"), query, body, who))
            elif is_api:
                raise NotFound("no such address")
            elif method == "POST" and url.path == "/session":
                user = parse_qs(raw.decode("utf-8")).get("user_id", [""])[0]
                who = identify(user)
                target = "/customer/en" if who.role == "customer" else "/"
                self._send(303, b"", "text/plain", {"Location": target,
                                                    "Set-Cookie": f"persona={user}; Path=/; HttpOnly; SameSite=Strict"})
            elif method == "GET" and url.path.removeprefix("/static/") in TYPES and url.path.startswith("/static/"):
                name = url.path.removeprefix("/static/")
                self._send(200, (STATIC / name).read_bytes(), TYPES[name])
            elif method == "GET":
                who = identify(self._cookie_user() or "u-product-1")
                if url.path == "/compare.csv":
                    product_staff(self.app, who)
                    x = scenario.get(self.app.db, query.get("scenario", scenario.BASELINE_ID))
                    text = Site.comparison_csv(x["assumptions"], econ.compare(x["assumptions"]), x["scenario_id"])
                    self._send(200, text.encode("utf-8"), "text/csv; charset=utf-8",
                               {"Content-Disposition": f'attachment; filename="{x["scenario_id"]}.csv"'})
                    return
                self._html(200, self._page(url.path, query, who), who)
            else:
                raise NotFound("no such address")
        except (BrokenPipeError, ConnectionError, TimeoutError):
            self.close_connection = True
        except Exception as exc:  # noqa: BLE001  every failure becomes a clear answer, and never a stack trace
            status, code, message = explain(exc)
            if is_api or method == "POST":
                self._json(status, {"error": {"code": code, "message": message}})
            else:
                self._html(status, self.app.site.error(status, message, who, url.path))

    def _page(self, path: str, query: dict[str, str], who: Identity) -> str:
        app, site = self.app, self.app.site
        if m := re.fullmatch(f"/customer/(en|es)(?:/{CASE})?", path):
            require_role(who, "customer")
            return (site.customer_case(app.cases.view(who, m[2]), m[1]) if m[2]
                    else site.customer_list(app.cases.list(who), who, m[1]))
        if path == "/inbox" or re.fullmatch(f"/case/{CASE}", path):
            require_role(who, *STAFF)
            if path == "/inbox":
                return site.inbox(app.cases.list(who), app.cases.outcome_counts(), who)
            return site.case(app.cases.view(who, path.rsplit("/", 1)[1]), who)
        pages = ("/", "/compare", "/pricing", "/business-case")
        if path not in pages:
            raise NotFound("There is no page at this address.")
        product_staff(app, who)
        r = app.reports()
        if path == "/compare":
            s = scenario.get(app.db, query.get("scenario", scenario.BASELINE_ID))
            result = econ.compare(s["assumptions"])
            return site.compare(s["assumptions"], result, s, econ.sensitivity(s["assumptions"]),
                                r["matching"], r["ledger_spread"], r["lookalikes"], who)
        if path == "/pricing":
            return site.pricing(r, who)
        if path == "/business-case":
            return site.business_case(r, who)
        return site.home(r, decisions.all_latest(app.db), who, app.stale_evidence())


class Server(ThreadingHTTPServer):
    request_queue_size = 128
    daemon_threads = True


def make_server(db_path: Path | None = None, port: int = 0) -> Server:
    app = App(s23_pipeline.open_store(db_path))
    return Server(("127.0.0.1", port), type("BoundHandler", (Handler,), {"app": app}))


def run(port: int) -> int:
    path = paths.db_path()
    server = make_server(path, port)
    if not server.RequestHandlerClass.app.db.count("cases"):
        print("No data yet. Run `python -m meridian demo` first.")
        server.server_close()
        return 1
    print(f"Ledgerline is running at http://localhost:{port}  (press Ctrl+C to stop)", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("Stopped.")
    finally:
        server.server_close()
        server.RequestHandlerClass.app.db.close()
    return 0
