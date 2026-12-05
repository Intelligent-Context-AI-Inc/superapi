"""Offline lifecycle reference with synthetic, trusted fixture events."""

import json
from copy import deepcopy


def project(tenant, item_id, obligation, events):
    result = {"tenant": tenant, "item_id": item_id, "owner": None,
              "status": "discovered", "recovered_minor": 0, "evidence": []}
    seen = {}
    for event in events:
        if (event["tenant"], event["item_id"]) != (tenant, item_id):
            raise ValueError("work item scope mismatch")
        event_id = event["id"]
        if event_id in seen:
            if seen[event_id] != event:
                raise ValueError("conflicting event replay")
            continue
        role, kind = event["role"], event["kind"]
        if (role, kind, result["status"]) == ("procurement", "assign", "discovered"):
            result.update(owner=event["owner"], status="assigned")
        elif (role, kind, result["status"]) == ("procurement", "credit_promised", "assigned"):
            result["status"] = "recovery_pending"
        elif (role, kind, result["status"]) == ("finance", "credit_posted", "recovery_pending"):
            credit = event["credit"]
            amount = credit["amount_minor"]
            if (credit["obligation"], credit["currency"]) != (
                obligation["id"], obligation["currency"]
            ) or type(amount) is not int or not 0 < amount <= obligation["exposure_minor"]:
                raise ValueError("posted credit does not match the obligation")
            result.update(status="closed_verified", recovered_minor=amount)
        elif role == "procurement" and kind == "close_without_recovery" and result["status"] in {
            "assigned", "recovery_pending"
        } and event.get("reason"):
            result["status"] = "closed_without_recovery"
        else:
            raise ValueError("unsupported event author or transition")
        source = event["evidence"]
        if not all(source.get(key) for key in ("system", "record_id", "revision")):
            raise ValueError("missing source provenance")
        result["evidence"].append(deepcopy(source))
        seen[event_id] = event
    return result


def fixture(procurement, finance):
    tenant = "demo"
    item_id = f"finding-{finance}"
    obligation = {"id": item_id, "currency": "USD", "exposure_minor": 200_000}
    events = []
    for number, role, kind, system in (
        (1, "procurement", "assign", procurement),
        (2, "procurement", "credit_promised", procurement),
        (3, "finance", "credit_posted", finance),
    ):
        events.append({
            "tenant": tenant, "item_id": item_id, "id": f"event-{number}",
            "role": role, "kind": kind,
            "evidence": {"system": system, "record_id": f"record-{number}", "revision": "1"},
        })
    events[0]["owner"] = "demo-buyer"
    events[2]["credit"] = {"obligation": item_id, "currency": "USD", "amount_minor": 200_000}
    return tenant, item_id, obligation, events


if __name__ == "__main__":
    for combination in (("procurement-saas", "on-prem-erp"), ("contract-api", "cloud-erp")):
        tenant, item_id, obligation, events = fixture(*combination)
        for step in (events[:2], events, events + [events[-1]]):
            print(json.dumps(project(tenant, item_id, obligation, step)))
