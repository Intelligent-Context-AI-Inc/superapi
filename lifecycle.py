"""Synthetic local event runner. Source labels are fixture bindings, not credentials."""

import json
import sqlite3
from contextlib import closing

PROCUREMENT = "procurement-fixture"
LEDGER = "ledger-fixture"
EVENT_SOURCES = {
    "invoice": LEDGER,
    "terms": PROCUREMENT,
    "promise": PROCUREMENT,
    "posted_credit": LEDGER,
    "reversal": LEDGER,
}


class Rejected(ValueError):
    def __init__(self, code):
        self.code = code
        super().__init__(code)


def project(events):
    invoice = terms = credit = None
    promised = reversed_credit = False
    for source, kind, data in events:
        if EVENT_SOURCES.get(kind) != source:
            raise Rejected("UNAUTHORIZED_SOURCE")
        if kind == "invoice":
            if invoice:
                raise Rejected("INVOICE_ALREADY_BOUND")
            invoice = data
        elif kind == "terms":
            if terms and data["revision"] <= terms["revision"]:
                raise Rejected("STALE_TERMS_REVISION")
            terms = data
        elif kind == "promise":
            if not invoice or data["invoice_id"] != invoice["invoice_id"]:
                raise Rejected("INVOICE_MISMATCH")
            promised = True
        elif kind == "posted_credit":
            if credit:
                raise Rejected("RECOVERY_ALREADY_RECORDED")
            if not invoice or not terms or terms["period"] != invoice["period"]:
                raise Rejected("MISSING_APPLICABLE_TERMS")
            expected = (invoice["invoice_id"], invoice["currency"], exposure(invoice, terms))
            received = (data["invoice_id"], data["currency"], data["amount_minor"])
            if data["status"] != "POSTED" or received != expected or not expected[2]:
                raise Rejected("CREDIT_MISMATCH")
            credit = {**data, "terms_revision": terms["revision"]}
        elif kind == "reversal":
            if not credit or reversed_credit or data["credit_id"] != credit["credit_id"]:
                raise Rejected("REVERSAL_MISMATCH")
            reversed_credit = True

    blockers = []
    if invoice is None:
        blockers.append("MISSING_INVOICE")
    if terms is None or (invoice and terms["period"] != invoice["period"]):
        blockers.append("MISSING_APPLICABLE_TERMS")
    if credit:
        status = "reopened" if reversed_credit else "closed_verified"
        if reversed_credit:
            blockers.append("CREDIT_REVERSED")
        if terms["revision"] != credit["terms_revision"] and terms["period"] == invoice["period"]:
            blockers.append("TERMS_REVIEW_REQUIRED")
    elif blockers:
        status = "hold"
    elif promised:
        status = "pending_validation"
        blockers.append("MISSING_POSTED_CREDIT")
    else:
        status = "open"

    return {
        "tenant": "synthetic-demo",
        "item_id": "finding-001",
        "mode_id": "payguardrail",
        "owner": "demo-buyer",
        "status": status,
        "blocking_reasons": blockers,
        "evidence": [
            {"source": source, "kind": kind, "record_id": data["record_id"], "revision": data["revision"]}
            for source, kind, data in events
        ],
        "mode_payload": {
            "currency": invoice["currency"] if invoice else None,
            "exposure_minor": exposure(invoice, terms) if invoice and not (
                terms is None or terms["period"] != invoice["period"]
            ) else None,
            "recovered_minor": credit["amount_minor"] if credit and not reversed_credit else 0,
            "verified_terms_revision": credit["terms_revision"] if credit else None,
        },
    }


def exposure(invoice, terms):
    return max(0, invoice["unit_minor"] - terms["unit_minor"]) * invoice["quantity"]


class EventLog:
    def __init__(self, path):
        self.path = path
        with closing(sqlite3.connect(path)) as db, db:
            db.execute(
                "CREATE TABLE IF NOT EXISTS events ("
                "seq INTEGER PRIMARY KEY, source TEXT NOT NULL, event_id TEXT NOT NULL, "
                "kind TEXT NOT NULL, payload TEXT NOT NULL, UNIQUE(source, event_id))"
            )

    def _events(self, db):
        return [
            (source, kind, json.loads(payload))
            for source, kind, payload in db.execute(
                "SELECT source, kind, payload FROM events ORDER BY seq"
            )
        ]

    def read(self):
        with closing(sqlite3.connect(self.path)) as db:
            return project(self._events(db))

    def append(self, source, event_id, kind, data):
        """Append fixture events only. Invalid transitions leave the history intact."""
        if EVENT_SOURCES.get(kind) != source:
            raise Rejected("UNAUTHORIZED_SOURCE")
        payload = json.dumps(data, sort_keys=True, allow_nan=False)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            previous = db.execute(
                "SELECT kind, payload FROM events WHERE source = ? AND event_id = ?",
                (source, event_id),
            ).fetchone()
            events = self._events(db)
            if previous:
                if previous != (kind, payload):
                    raise Rejected("CONFLICTING_REPLAY")
                return project(events)
            result = project(events + [(source, kind, json.loads(payload))])
            db.execute(
                "INSERT INTO events(source, event_id, kind, payload) VALUES (?, ?, ?, ?)",
                (source, event_id, kind, payload),
            )
            return result
