from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from lifecycle import EventLog, LEDGER, PROCUREMENT, Rejected


class LifecycleTest(unittest.TestCase):
    def setUp(self):
        folder = self.enterContext(TemporaryDirectory())
        self.path = Path(folder) / "lifecycle.db"
        self.log = EventLog(self.path)

    def apply(self, source, kind, record, **fields):
        revision = fields.pop("revision", 1)
        return self.log.append(source, f"{record}:{revision}", kind,
                               {"record_id": record, "revision": revision, **fields})

    def discover_and_promise(self):
        held = self.apply(LEDGER, "invoice", "inv1", invoice_id="inv1", currency="USD",
                          period="2026-12", unit_minor=12700, quantity=1000)
        self.assertEqual((held["status"], held["blocking_reasons"]), ("hold", ["MISSING_APPLICABLE_TERMS"]))
        self.assertIsNone(held["mode_payload"]["exposure_minor"])
        opened = self.apply(PROCUREMENT, "terms", "contract", period="2026-12", unit_minor=12500)
        self.assertEqual(opened["mode_payload"]["exposure_minor"], 200000)
        pending = self.apply(PROCUREMENT, "promise", "email", invoice_id="inv1")
        self.assertEqual(pending["status"], "pending_validation")
        self.assertEqual(pending["mode_payload"]["recovered_minor"], 0)
        self.assertEqual(held["item_id"], pending["item_id"])
        return pending

    def credit(self, source=LEDGER, record="credit", **overrides):
        data = dict(invoice_id="inv1", credit_id="cr1", currency="USD",
                    amount_minor=200000, status="POSTED")
        return self.apply(source, "posted_credit", record, **(data | overrides))

    def test_authority_replay_and_restart(self):
        pending = self.discover_and_promise()
        with self.assertRaisesRegex(Rejected, "^UNAUTHORIZED_SOURCE$"):
            self.credit(PROCUREMENT)
        with self.assertRaisesRegex(Rejected, "^CREDIT_MISMATCH$"):
            self.credit(invoice_id="other")
        self.assertEqual(self.log.read(), pending)
        closed = self.credit()
        self.assertEqual(closed["status"], "closed_verified")
        self.assertEqual(closed["mode_payload"]["recovered_minor"], 200000)
        self.log = EventLog(self.path)
        self.assertEqual(self.log.read(), closed)
        self.assertEqual(self.credit(), closed)
        with self.assertRaisesRegex(Rejected, "^CONFLICTING_REPLAY$"):
            self.credit(amount_minor=100)
        with self.assertRaisesRegex(Rejected, "^RECOVERY_ALREADY_RECORDED$"):
            self.credit(record="another-delivery")
        self.assertEqual(self.log.read(), closed)

    def test_later_terms_and_authoritative_reversal(self):
        self.discover_and_promise()
        self.credit()
        reviewed = self.apply(PROCUREMENT, "terms", "contract",
                              period="2026-12", unit_minor=12600, revision=2)
        self.assertEqual(reviewed["blocking_reasons"], ["TERMS_REVIEW_REQUIRED"])
        self.assertEqual(reviewed["mode_payload"]["verified_terms_revision"], 1)
        self.assertEqual(reviewed["mode_payload"]["recovered_minor"], 200000)
        reversed_item = self.apply(LEDGER, "reversal", "reversal", credit_id="cr1")
        self.assertEqual(reversed_item["status"], "reopened")
        self.assertEqual(reversed_item["mode_payload"]["recovered_minor"], 0)
        self.assertIn("CREDIT_REVERSED", reversed_item["blocking_reasons"])
        self.assertEqual(EventLog(self.path).read(), reversed_item)
