# Super API

**v0.1.0-alpha.1 · Public preview**

A proposed contract for carrying one work item across applications, from discovery through assignment, decision, and verified closure. Each application can retain its own records while referring to the same work item and preserving evidence provenance.

## Try it

Run with Python 3.10 or later. No packages, accounts, or network access required.

    python3 example.py
    python3 -m unittest -v

The example runs two synthetic procurement and finance source combinations. Both use the same lifecycle. Each has its own work-item ID and evidence references. A supplier promise leaves recovery pending. A matching posted credit records recovery, and replaying it leaves the amount unchanged.

## Proposed contract

- **Identity:** Tenant and work-item ID stay stable across handoffs.
- **Ownership:** An assignment identifies the accountable owner. An event identifies the actor who supplied it.
- **Evidence:** References carry the source system, record ID, and revision. Applications keep their underlying records.
- **Outcome:** An item can close with a verified result or without recovery. A Mode determines which proof is sufficient.
- **Replay:** Producers supply stable event IDs. Identical delivery is safe to repeat. Conflicting delivery is rejected.

The local reference uses trusted fixture actors and in-memory state. Authentication, authorization, durable storage, concurrency, and HTTP transport are future design work. The posted-credit checks illustrate PayGuardrail business rules.

## Early adopters

Open a GitHub issue with a workflow, its participating applications, the handoff that loses context, and the evidence that should close the work. Use synthetic examples. Two questions we want to test:

1. Can your applications keep referring to one work item when ownership changes?
2. What would a second Mode, such as incident resolution, need that this contract leaves out?
