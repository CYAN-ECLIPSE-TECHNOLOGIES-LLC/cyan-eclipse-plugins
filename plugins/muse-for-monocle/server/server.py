#!/usr/bin/env python3
"""Eclipse Monocle MCP server (custom.monocle) — v0.1.0, INTERNAL ONLY.

A thin, local, single-user MCP server (stdio, Python stdlib only, no
credentials, NO network code) that reads Monocle Receipt Journal export
files and verifies receipt chains. Design of record:
~/workspace/cyan-eclipse/monocle-connector-20261108/DESIGN.md

Posture (DESIGN §3/§4/§5):
  - Every tool is T0 read-only. The dangerous operations (mandate
    granting/revocation, wall resume, browsing actuation, journal
    writes, vault access) are EXCLUDED, not gated, and denylisted by
    name at the JSON-RPC layer (FORBIDDEN_TOOL_NAMES).
  - Transport is the FILE BRIDGE over journal exports in exactly the
    MonocleCore exportData() JSONL format (DESIGN §2). Providers:
    fixture (default, synthetic), files (bridge dir), live (fail-closed
    stub: LIVE_JOURNAL_UNAVAILABLE).
  - Receipt verification reproduces MonocleCore bit-for-bit (DESIGN
    §3.6): canonical JSON (keys sorted, no whitespace, escaping limited
    to backslash / quote / LF / CR / TAB), SHA-256 seal over the flat
    canonical body, chain rules post-BH-5 (sequences exactly 0..n-1).
  - Mandate state is DERIVED from journal lifecycle receipts (DESIGN
    §3.4) and labelled derived/snapshot in every answer. dataClasses
    are not journalled and are reported "not-evidenced-in-journal".
  - F8 (vault dev cipher) is untouched; this server never reaches
    toward vault contents.

§8 settlements applied at build (owner directive 2026-11-09 20:47 PT):
  Q1 names as in DESIGN §8/§6 · Q2 internal-only v1 · Q3 option (a)
  for v1 per DESIGN §2/§3.3 · Q4 caller-supplied anchors (§3.2) ·
  Q5 not-evidenced-in-journal (§3.4) · Q6 design against HEAD
  behaviour, DRAFT-requirement dependency noted (§8).
"""

import hashlib
import json
import os
from pathlib import Path
import re
import sys

SERVER_NAME = "eclipse-monocle"
SERVER_VERSION = "0.1.0"
GENESIS = "0" * 64

OPERATION_CLASSES = [
    "fetch", "summary", "question", "extraction", "action",
    "mandateGrant", "mandateRevoke", "mandateExpire",
    "egress", "refusal",
    "wallFreeze", "wallComplete", "wallResume",
    "vaultUse", "pageWitness", "formFill", "consentExecution",
    "chainVerification",
]
JOURNAL_CLASS = {}
for _op in ("mandateGrant", "mandateRevoke", "mandateExpire"):
    JOURNAL_CLASS[_op] = "mandates"
for _op in ("fetch", "summary", "question", "extraction", "action",
            "refusal", "egress", "chainVerification"):
    JOURNAL_CLASS[_op] = "aiOperations"
for _op in ("wallFreeze", "wallComplete", "wallResume"):
    JOURNAL_CLASS[_op] = "wallEvents"
JOURNAL_CLASS["vaultUse"] = "vaultUse"
JOURNAL_CLASS["pageWitness"] = "pageWitnesses"
JOURNAL_CLASS["formFill"] = "formFills"
JOURNAL_CLASS["consentExecution"] = "consentExecutions"
JOURNAL_CLASSES = sorted(set(JOURNAL_CLASS.values()))

# DESIGN §5 denylist — refused at the JSON-RPC layer.
FORBIDDEN_TOOL_NAMES = {
    "mandate_grant", "mandate_revoke", "mandate_expire",
    "wall_resume", "wall_complete", "wall_unfreeze", "wall_freeze",
    "navigate", "fetch", "page_fetch", "summarize", "answer",
    "extract", "action_perform", "form_fill", "form_submit",
    "vault_release", "vault_read", "egress_request", "egress_record",
    "consent_execute", "page_witness_record", "journal_append",
    "journal_import", "journal_delete", "receipt_delete",
    "live_call", "app_state_read",
}

MAX_MANDATE_LIFETIME_S = 24 * 3600 + 2  # BH-3: 24 h + 2 s slack


class ToolError(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code
        self.message = message


# ---------------------------------------------------------------- §3.6

def canonical_escape(s):
    return (s.replace("\\", "\\\\").replace('"', '\\"')
             .replace("\n", "\\n").replace("\r", "\\r")
             .replace("\t", "\\t"))


def canonical_json(flat):
    parts = ['"%s":"%s"' % (canonical_escape(k), canonical_escape(flat[k]))
             for k in sorted(flat)]
    return "{" + ",".join(parts) + "}"


def compute_seal(receipt):
    flat = {
        "sequence": str(receipt["sequence"]),
        "pageURL": receipt["pageURL"],
        "bytesHash": receipt["bytesHash"],
        "fetchTime": receipt["fetchTime"],
        "operationClass": receipt["operationClass"],
        "previousHash": receipt["previousHash"],
    }
    if receipt.get("mandateID") is not None:
        flat["mandateID"] = receipt["mandateID"]
    for k, v in (receipt.get("detail") or {}).items():
        flat["detail." + k] = v
    return hashlib.sha256(canonical_json(flat).encode("utf-8")).hexdigest()


def verify_chain(receipts):
    """DESIGN §3.6 rule 5. Returns (ok, first_mismatch_sequence, head)."""
    prev = GENESIS
    for i, r in enumerate(receipts):
        if (r["sequence"] != i or r["previousHash"] != prev
                or compute_seal(r) != r["seal"]):
            return False, r["sequence"], receipts[-1]["seal"] if receipts else GENESIS
        prev = r["seal"]
    head = receipts[-1]["seal"] if receipts else GENESIS
    return True, None, head


# ---------------------------------------------------------------- Origin

_SPECIAL = {"http", "https", "ws", "wss", "ftp", "file"}
_DEFAULT_PORTS = {"http": 80, "ws": 80, "https": 443, "wss": 443, "ftp": 21}


def whatwg_normalized(s):
    s = s.replace("\t", "").replace("\n", "").replace("\r", "")
    colon = s.find(":")
    if colon > 0 and s[:colon].lower() in _SPECIAL:
        s = s.replace("\\", "/")
    return s


_URL_RE = re.compile(
    r"^([A-Za-z][A-Za-z0-9+.\-]*)://([^/?#]*)(?:[/?#]|$)")


def _parse_url(url):
    """Minimal authority parser (scheme, host, port) — stdlib re only.

    Deliberately NOT urllib: DESIGN §7 requires the server source to be
    grep-auditable for zero network-client imports (no urllib, socket,
    or http import anywhere in the file).
    """
    m = _URL_RE.match(url)
    if not m:
        return None, None, None
    scheme = m.group(1).lower()
    authority = m.group(2)
    if "@" in authority:
        authority = authority.rsplit("@", 1)[1]
    host, port = authority, None
    if authority.startswith("["):
        end = authority.find("]")
        if end >= 0:
            host = authority[1:end]
            rest = authority[end + 1:]
            if rest.startswith(":") and rest[1:].isdigit():
                port = int(rest[1:])
    elif ":" in authority:
        h, _, p = authority.rpartition(":")
        if p.isdigit():
            host, port = h, int(p)
    return scheme, host.lower() if host else None, port


def origin_of(url):
    """Port of MonocleCore Origin.of (BH-1/BH-2 rules)."""
    scheme, host, port = _parse_url(whatwg_normalized(url))
    if not host:
        return url.lower()
    scheme = scheme or "https"
    if port is not None and port != _DEFAULT_PORTS.get(scheme):
        return "%s://%s:%d" % (scheme, host, port)
    return "%s://%s" % (scheme, host)


def is_grantable_scope(url):
    scheme, host, _port = _parse_url(whatwg_normalized(url))
    return scheme in ("http", "https") and bool(host)


# ---------------------------------------------------------------- journal

def parse_journal_text(text, source_name):
    receipts = []
    for lineno, line in enumerate(text.splitlines(), 1):
        line = line.strip()
        if not line:
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError as e:
            raise ToolError("JOURNAL_PARSE_ERROR",
                            "%s line %d: %s" % (source_name, lineno, e))
        for field in ("sequence", "pageURL", "bytesHash", "fetchTime",
                      "operationClass", "previousHash", "seal"):
            if field not in row:
                raise ToolError("JOURNAL_PARSE_ERROR",
                                "%s line %d: missing field %s"
                                % (source_name, lineno, field))
        row.setdefault("detail", {})
        row.setdefault("mandateID", None)
        receipts.append(row)
    return receipts


def make_receipt(sequence, page_url, bytes_hash, fetch_time, mandate_id,
                 operation_class, detail, previous_hash):
    r = {"sequence": sequence, "pageURL": page_url,
         "bytesHash": bytes_hash, "fetchTime": fetch_time,
         "mandateID": mandate_id, "operationClass": operation_class,
         "detail": detail, "previousHash": previous_hash, "seal": ""}
    r["seal"] = compute_seal(r)
    return r


def build_fixture_journal():
    """Synthetic journal in exact exportData() format (DESIGN §3.3).

    Lifecycle exercised: grant -> fetch/summary -> wall freeze ->
    origin-mismatched resume refusal -> complete+resume -> revoke ->
    second grant -> expiry. URLs are stored ALREADY REDACTED
    (origin+path, NC-2), exactly as the core's append funnel stores
    them; the token-bearing original appears only as a pageURLHash /
    frozenPageURLHash commitment. Planted token strings live in this
    builder's local variables only as the *originals* that were
    redacted — they never enter a stored receipt.
    """
    rows = []
    prev = GENESIS

    def add(page_url, op, t, mandate_id=None, detail=None, bytes_hash=""):
        nonlocal prev
        r = make_receipt(len(rows), page_url, bytes_hash, t, mandate_id,
                         op, detail or {}, prev)
        rows.append(r)
        prev = r["seal"]
        return r

    m1 = "MND-1-11111111-2222-3333-4444-555555555555"
    m2 = "MND-2-66666666-7777-8888-9999-000000000000"
    add("https://example.com", "mandateGrant", "2026-11-08T10:00:00Z",
        m1, {"grants": "extract,read,summarize",
             "expiresAt": "2026-11-08T18:00:00Z"})
    add("https://example.com/article", "fetch", "2026-11-08T10:01:00Z",
        m1, {}, hashlib.sha256(b"fixture-bytes-1").hexdigest())
    add("https://example.com/article", "summary", "2026-11-08T10:02:00Z", m1)
    # Wall: frozen page's stored URL is redacted; hash commitment present.
    frozen_original = "https://bank.example.com/login?token=FIXTURE-TOKEN-123#session=abc"
    frozen_hash = hashlib.sha256(frozen_original.encode()).hexdigest()[:16]
    add("https://bank.example.com", "wallFreeze", "2026-11-08T10:03:00Z")
    add("https://bank.example.com/login", "refusal", "2026-11-08T10:04:00Z",
        None, {"reason": "wall-resume-page-mismatch",
               "frozenPageURL": "https://bank.example.com/login",
               "frozenPageURLHash": frozen_hash})
    add("https://bank.example.com/login", "wallComplete",
        "2026-11-08T10:05:00Z", None,
        {"frozenPageURL": "https://bank.example.com/login",
         "frozenPageURLHash": frozen_hash})
    add("https://bank.example.com/login", "wallResume",
        "2026-11-08T10:05:30Z")
    add("https://example.com/article", "mandateRevoke",
        "2026-11-08T11:00:00Z", m1, {"pendingHalted": "0"})
    add("https://data.example.org", "mandateGrant", "2026-11-08T12:00:00Z",
        m2, {"grants": "read", "expiresAt": "2026-11-08T13:00:00Z"})
    add("https://data.example.org/feed", "fetch", "2026-11-08T12:30:00Z",
        m2, {}, hashlib.sha256(b"fixture-bytes-2").hexdigest())
    add("https://data.example.org", "mandateExpire",
        "2026-11-08T13:00:00Z", m2,
        {"expiresAt": "2026-11-08T13:00:00Z"})
    add("", "chainVerification", "2026-11-08T13:05:00Z", None,
        {"checkedCount": str(len(rows))})
    return rows


# ---------------------------------------------------------------- providers

def default_bridge_dir(env=None):
    env = os.environ if env is None else env
    override = env.get("ECLIPSE_MONOCLE_BRIDGE_DIR", "").strip()
    if override:
        return Path(override).expanduser()
    if sys.platform.startswith("win"):
        base = env.get("LOCALAPPDATA")
        root = Path(base) if base else Path.home() / "AppData" / "Local"
        return root / "EclipseMonocle" / "bridge"
    if sys.platform == "darwin":
        return (Path.home() / "Library" / "Application Support"
                / "EclipseMonocle" / "bridge")
    base = env.get("XDG_DATA_HOME")
    root = Path(base) if base else Path.home() / ".local" / "share"
    return root / "eclipse-monocle" / "bridge"


class JournalSource:
    def __init__(self, name, receipts):
        self.name = name
        self.receipts = receipts

    @property
    def head(self):
        return self.receipts[-1]["seal"] if self.receipts else GENESIS


class Server:
    def __init__(self, env=None):
        self.env = os.environ if env is None else env
        self.provider = (self.env.get("ECLIPSE_MONOCLE_PROVIDER", "")
                         .strip().lower() or "fixture")
        if self.provider not in ("fixture", "files", "live"):
            raise ToolError("UNKNOWN_PROVIDER",
                            "ECLIPSE_MONOCLE_PROVIDER=%r is not one of "
                            "fixture|files|live" % self.provider)
        self.bridge_dir = default_bridge_dir(self.env)
        self._fixture = None

    # -- source resolution
    def load_source(self, source=None):
        if self.provider == "live":
            raise ToolError(
                "LIVE_JOURNAL_UNAVAILABLE",
                "the live provider is a fail-closed stub in v1: Monocle "
                "exposes no local store, IPC, or network journal surface "
                "(DESIGN §2); use the fixture or files provider")
        if self.provider == "fixture":
            if source not in (None, "", "fixture"):
                raise ToolError("SOURCE_NOT_FOUND",
                                "fixture provider has a single source "
                                "named 'fixture'")
            if self._fixture is None:
                self._fixture = JournalSource("fixture",
                                              build_fixture_journal())
            return self._fixture
        # files provider
        files = sorted(self.bridge_dir.glob("*.jsonl")) \
            if self.bridge_dir.is_dir() else []
        if source:
            path = self.bridge_dir / source
            if path not in files:
                raise ToolError("SOURCE_NOT_FOUND",
                                "no journal export named %r in bridge dir "
                                "%s" % (source, self.bridge_dir))
        else:
            if not files:
                raise ToolError("NO_JOURNAL_IN_BRIDGE",
                                "bridge dir %s holds no *.jsonl journal "
                                "exports" % self.bridge_dir)
            path = files[0]
        text = path.read_text(encoding="utf-8")  # read-only open
        return JournalSource(path.name, parse_journal_text(text, path.name))

    def labels(self, src):
        return {
            "mandate_state": "derived-from-journal-export",
            "snapshot_not_live_state": True,
            "source_file": src.name,
            "head": src.head,
            "receipt_count": len(src.receipts),
            "f8_gate": "untouched — standing release gate, not claimed",
        }

    # -- tools
    def tool_policy_show(self, args):
        src = None
        if self.provider != "live":
            try:
                src = self.load_source()
            except ToolError:
                src = None
        out = {
            "server": SERVER_NAME, "version": SERVER_VERSION,
            "distribution": "community plugin release — Muse for "
                            "Monocle (owner exception 2026-12-06: "
                            "plugins-marketplace repo only; supersedes "
                            "DESIGN §8 Q2 internal-only for this package)",
            "provider": self.provider,
            "bridge_dir": str(self.bridge_dir),
            "tier": "T0-only — every tool read-only; no T1/T2 in v1",
            "denylist": sorted(FORBIDDEN_TOOL_NAMES),
            "auth": "none — local stdio, no credential exists (DESIGN §3.7)",
            "network": "none — this server contains no network code",
        }
        if src is not None:
            out["journal"] = self.labels(src)
        out["labels"] = {
            "mandate_state": "derived-from-journal-export",
            "snapshot_not_live_state": True,
            "f8_gate": "untouched — standing release gate, not claimed",
        }
        return out

    def tool_journal_info(self, args):
        src = self.load_source(args.get("source"))
        per_class, per_op = {}, {}
        for r in src.receipts:
            per_op[r["operationClass"]] = per_op.get(r["operationClass"], 0) + 1
            jc = JOURNAL_CLASS.get(r["operationClass"], "unknown")
            per_class[jc] = per_class.get(jc, 0) + 1
        ok, mismatch, _ = verify_chain(src.receipts)
        return {
            "source_file": src.name, "receipt_count": len(src.receipts),
            "head": src.head, "genesis_hash": GENESIS,
            "first_fetch_time": src.receipts[0]["fetchTime"] if src.receipts else None,
            "last_fetch_time": src.receipts[-1]["fetchTime"] if src.receipts else None,
            "counts_per_journal_class": per_class,
            "counts_per_operation_class": per_op,
            "chain_verifies_on_load": ok,
            "first_mismatch_sequence": mismatch,
            "labels": self.labels(src),
        }

    def tool_journal_list(self, args):
        src = self.load_source(args.get("source"))
        origin = args.get("origin")
        op = args.get("operation_class")
        jc = args.get("journal_class")
        mid = args.get("mandate_id")
        since = args.get("since_sequence")
        limit = args.get("limit")
        if op is not None and op not in OPERATION_CLASSES:
            raise ToolError("UNKNOWN_OPERATION_CLASS",
                            "%r is not one of the %d operation classes"
                            % (op, len(OPERATION_CLASSES)))
        if jc is not None and jc not in JOURNAL_CLASSES:
            raise ToolError("UNKNOWN_JOURNAL_CLASS",
                            "%r is not one of %s" % (jc, JOURNAL_CLASSES))
        out = []
        for r in src.receipts:
            if origin is not None and origin_of(r["pageURL"]) != origin_of(origin):
                continue
            if op is not None and r["operationClass"] != op:
                continue
            if jc is not None and JOURNAL_CLASS.get(r["operationClass"]) != jc:
                continue
            if mid is not None and r.get("mandateID") != mid:
                continue
            if since is not None and r["sequence"] < since:
                continue
            out.append(r)
        if limit is not None:
            out = out[:int(limit)]
        return {"receipts": out, "count": len(out),
                "labels": self.labels(src)}

    def tool_receipt_get(self, args):
        src = self.load_source(args.get("source"))
        seq = args.get("sequence")
        if not isinstance(seq, int):
            raise ToolError("BAD_ARGUMENT", "sequence (int) is required")
        for r in src.receipts:
            if r["sequence"] == seq:
                return {"receipt": r,
                        "is_head": r["seal"] == src.head,
                        "labels": self.labels(src)}
        raise ToolError("SEQUENCE_NOT_FOUND",
                        "no receipt with sequence %d in %s"
                        % (seq, src.name))

    def _verify_payload(self, src, expected_head=None):
        ok, mismatch, head = verify_chain(src.receipts)
        out = {"ok": ok, "checked_count": len(src.receipts),
               "first_mismatch_sequence": mismatch, "head": head,
               "source_file": src.name}
        if not ok:
            out["error"] = "chainMismatch(sequence: %s)" % mismatch
        if expected_head is not None:
            if ok and head != expected_head:
                out["ok"] = False
                out["error"] = ("headMismatch(expected: %s, actual: %s)"
                                % (expected_head, head))
            elif ok:
                out["expected_head_matched"] = True
        if ok and expected_head is None:
            out["prefix_note"] = ("a verified export is a valid chain as "
                                   "far as it goes; without an expected "
                                   "head it may be a truncated prefix "
                                   "(DESIGN §7 F10 lesson)")
        out["labels"] = self.labels(src)
        return out

    def tool_chain_verify(self, args):
        src = self.load_source(args.get("source"))
        return self._verify_payload(src, args.get("expected_head"))

    def tool_chain_verify_anchored(self, args):
        src = self.load_source(args.get("source"))
        anchor = args.get("external_head")
        if not anchor or len(anchor) != 64:
            raise ToolError("BAD_ARGUMENT",
                            "external_head (64-hex seal or genesis) is "
                            "required — anchors are caller-supplied in v1 "
                            "(DESIGN §8 Q4); the server holds no anchor store")
        ok, mismatch, head = verify_chain(src.receipts)
        out = {"anchored": False, "ok": ok, "head": head,
               "source_file": src.name, "matched_sequence": None,
               "labels": self.labels(src)}
        if not ok:
            out["error"] = "chainMismatch(sequence: %s)" % mismatch
            return out
        if anchor == GENESIS:
            out["anchored"] = len(src.receipts) == 0
            return out
        for r in src.receipts:
            if r["seal"] == anchor:
                out["anchored"] = True
                out["matched_sequence"] = r["sequence"]
                return out
        return out

    # -- mandate derivation (DESIGN §3.4)
    def _parse_time(self, s):
        from datetime import datetime, timezone
        try:
            return datetime.strptime(
                s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
        except (ValueError, TypeError):
            return None

    def derive_mandates(self, src):
        mandates = {}
        order = []
        for r in src.receipts:
            op = r["operationClass"]
            mid = r.get("mandateID")
            if op == "mandateGrant" and mid:
                expires = (r.get("detail") or {}).get("expiresAt")
                granted = r["fetchTime"]
                span_ok = True
                g, e = self._parse_time(granted), self._parse_time(expires or "")
                if g is None or e is None or e <= g \
                        or (e - g).total_seconds() > MAX_MANDATE_LIFETIME_S:
                    span_ok = False
                scope_ok = is_grantable_scope(r["pageURL"])
                mandates[mid] = {
                    "mandate_id": mid,
                    "origin_scope": origin_of(r["pageURL"]),
                    "grants": ((r.get("detail") or {}).get("grants", "")
                               .split(",") if (r.get("detail") or {})
                               .get("grants") else []),
                    "data_classes": "not-evidenced-in-journal",
                    "granted_at": granted, "expires_at": expires,
                    "grant_sequence": r["sequence"],
                    "revoke_sequence": None, "expire_sequence": None,
                    "span_valid": span_ok, "scope_valid": scope_ok,
                    "_state": None,
                }
                order.append(mid)
            elif op in ("mandateRevoke", "mandateExpire") and mid in mandates:
                key = "revoke_sequence" if op == "mandateRevoke" \
                    else "expire_sequence"
                if mandates[mid][key] is None:
                    mandates[mid][key] = r["sequence"]
        last_time = src.receipts[-1]["fetchTime"] if src.receipts else None
        for mid in order:
            m = mandates[mid]
            if not (m["span_valid"] and m["scope_valid"]):
                m["_state"] = "invalid-record"
            elif m["revoke_sequence"] is not None:
                m["_state"] = "revoked"
            elif m["expire_sequence"] is not None:
                m["_state"] = "expired"
            else:
                e = self._parse_time(m["expires_at"] or "")
                lt = self._parse_time(last_time or "")
                if e is not None and lt is not None and lt >= e:
                    m["_state"] = "expired"
                else:
                    m["_state"] = "in-force"
            m["state"] = m.pop("_state")
            m["state_as_of"] = last_time
        return [mandates[mid] for mid in order]

    def tool_mandate_list(self, args):
        src = self.load_source(args.get("source"))
        out = self.derive_mandates(src)
        if args.get("origin"):
            want = origin_of(args["origin"])
            out = [m for m in out if m["origin_scope"] == want]
        if args.get("state"):
            out = [m for m in out if m["state"] == args["state"]]
        return {"mandates": out, "count": len(out),
                "data_classes_note": "dataClasses are not journalled on "
                                     "the grant receipt; reported as "
                                     "not-evidenced-in-journal, never "
                                     "invented (DESIGN §3.4)",
                "labels": self.labels(src)}

    def tool_mandate_status(self, args):
        src = self.load_source(args.get("source"))
        derived = self.derive_mandates(src)
        mid = args.get("mandate_id")
        origin = args.get("origin")
        hits = [m for m in derived
                if (mid and m["mandate_id"] == mid)
                or (origin and m["origin_scope"] == origin_of(origin))]
        if not hits:
            raise ToolError("MANDATE_NOT_EVIDENCED",
                            "no mandate lifecycle evidence in %s for %s"
                            % (src.name, mid or origin))
        as_of = args.get("as_of") or (
            src.receipts[-1]["fetchTime"] if src.receipts else None)
        return {"mandates": hits, "as_of": as_of,
                "as_of_source": "caller-supplied" if args.get("as_of")
                                else "journal last fetchTime",
                "labels": self.labels(src)}

    def tool_wall_events(self, args):
        src = self.load_source(args.get("source"))
        events = []
        for r in src.receipts:
            if JOURNAL_CLASS.get(r["operationClass"]) == "wallEvents":
                events.append(r)
            elif r["operationClass"] == "refusal" and \
                    (r.get("detail") or {}).get("reason") == \
                    "wall-resume-page-mismatch":
                events.append(r)
        if args.get("origin"):
            want = origin_of(args["origin"])
            events = [r for r in events
                      if origin_of(r["pageURL"]) == want]
        if args.get("limit") is not None:
            events = events[-int(args["limit"]):]
        # Derived current wall state at snapshot end.
        frozen = None
        for r in src.receipts:
            if r["operationClass"] == "wallFreeze":
                frozen = {"origin": origin_of(r["pageURL"]),
                          "since_sequence": r["sequence"]}
            elif r["operationClass"] == "wallResume":
                frozen = None
        state = ({"frozen": True, **frozen} if frozen
                 else {"frozen": False})
        return {"events": events, "count": len(events),
                "derived_wall_state_at_snapshot_end": state,
                "labels": self.labels(src)}

    # -- dispatch
    def call_tool(self, name, args):
        if name in FORBIDDEN_TOOL_NAMES:
            raise ToolError("FORBIDDEN_TOOL",
                            "%s is denylisted: excluded by scope of "
                            "record, not gated (DESIGN §4/§5)" % name)
        handler = getattr(self, "tool_" + name, None)
        if handler is None:
            raise ToolError("UNKNOWN_TOOL", "no tool named %s" % name)
        return handler(args or {})


TOOLS = [
    ("policy_show", "Provider, bridge, scope and standing labels in force."),
    ("journal_info", "Journal source, counts, head, chain status on load."),
    ("journal_list", "Receipts verbatim as stored (already redacted), filtered."),
    ("receipt_get", "One receipt by sequence, with chain position."),
    ("chain_verify", "Full seal/link recomputation per DESIGN §3.6."),
    ("chain_verify_anchored", "verifyAnchored port: chain + caller-supplied anchor."),
    ("mandate_list", "Mandates derived from journal lifecycle receipts (§3.4)."),
    ("mandate_status", "Derived mandate state + evidence trail for id/origin."),
    ("wall_events", "Wall receipts + wall refusals + derived wall state."),
]


def tool_schemas():
    return [{"name": name, "description": desc,
             "inputSchema": {"type": "object",
                             "additionalProperties": True}}
            for name, desc in TOOLS]


def main():
    server = Server()
    out = sys.stdout

    def send(obj):
        out.write(json.dumps(obj) + "\n")
        out.flush()

    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(msg, dict):
            continue
        method = msg.get("method")
        mid = msg.get("id")
        if method == "initialize":
            send({"jsonrpc": "2.0", "id": mid, "result": {
                "protocolVersion": "2025-03-26",
                "capabilities": {"tools": {}},
                "serverInfo": {"name": SERVER_NAME,
                               "version": SERVER_VERSION}}})
        elif method == "notifications/initialized":
            continue
        elif method == "tools/list":
            send({"jsonrpc": "2.0", "id": mid,
                  "result": {"tools": tool_schemas()}})
        elif method == "tools/call":
            try:
                params = msg.get("params") or {}
                name = params.get("name", "")
                args = params.get("arguments") or {}
                result = server.call_tool(name, args)
                send({"jsonrpc": "2.0", "id": mid, "result": {
                    "content": [{"type": "text",
                                 "text": json.dumps(result)}],
                    "isError": False}})
            except ToolError as e:
                send({"jsonrpc": "2.0", "id": mid, "result": {
                    "content": [{"type": "text", "text": json.dumps(
                        {"error": e.code, "message": e.message})}],
                    "isError": True}})
            except Exception:
                # K4 house guard (ETO-54): a handler fault is a named
                # refusal, never a crash; no exception text surfaces.
                send({"jsonrpc": "2.0", "id": mid, "result": {
                    "content": [{"type": "text", "text": json.dumps(
                        {"error": "MALFORMED_CONTAINER",
                         "message": "MALFORMED_CONTAINER: argument "
                                    "'tools/call'"})}],
                    "isError": True}})
        elif method == "ping":
            send({"jsonrpc": "2.0", "id": mid, "result": {}})
        elif mid is not None:
            send({"jsonrpc": "2.0", "id": mid, "error": {
                "code": -32601, "message": "method not found: %s" % method}})


if __name__ == "__main__":
    main()
