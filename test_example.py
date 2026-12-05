import unittest
from copy import deepcopy

from example import fixture, project


class LifecycleTests(unittest.TestCase):
    def test_two_source_combinations_and_idempotent_recovery(self):
        for sources in (("saas", "erp"), ("api", "cloud")):
            with self.subTest(sources=sources):
                tenant, item, obligation, events = fixture(*sources)
                pending = project(tenant, item, obligation, events[:2])
                self.assertEqual((pending["status"], pending["recovered_minor"]), ("recovery_pending", 0))
                closed = project(tenant, item, obligation, events)
                self.assertEqual((closed["status"], closed["recovered_minor"]), ("closed_verified", 200_000))
                self.assertEqual(closed["item_id"], pending["item_id"])
                self.assertEqual(closed["owner"], pending["owner"])
                self.assertEqual(closed["evidence"][-1]["system"], sources[-1])
                self.assertEqual(closed, project(tenant, item, obligation, events + [events[-1]]))

    def test_conflicting_replay(self):
        tenant, item, obligation, events = fixture("saas", "erp")
        conflict = deepcopy(events[-1])
        conflict["credit"]["amount_minor"] = 100
        with self.assertRaisesRegex(ValueError, "conflicting"):
            project(tenant, item, obligation, events + [conflict])

    def test_invalid_closure(self):
        for key, value in (("role", "procurement"), ("tenant", "other"), ("evidence", {})):
            with self.subTest(key=key):
                tenant, item, obligation, events = fixture("saas", "erp")
                events[-1][key] = value
                with self.assertRaises(ValueError):
                    project(tenant, item, obligation, events)

    def test_mismatched_credit(self):
        tenant, item, obligation, events = fixture("saas", "erp")
        events[-1]["credit"]["obligation"] = "different-invoice"
        with self.assertRaisesRegex(ValueError, "does not match"):
            project(tenant, item, obligation, events)

    def test_close_without_recovery(self):
        tenant, item, obligation, events = fixture("saas", "erp")
        events[-1].update(kind="close_without_recovery", role="procurement", reason="Supplier dispute resolved")
        closed = project(tenant, item, obligation, events)
        self.assertEqual((closed["status"], closed["recovered_minor"]), ("closed_without_recovery", 0))
