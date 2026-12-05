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

## Read-only MCP example

The Super API defines the workflow contract. MCP gives an agent a way to read it. This example runs over local stdio and exposes one tool that reads two fixed snapshots of the same synthetic finding. The snapshot argument selects fixture data. It cannot change the underlying finding.

With Python 3.10 or later, install the pinned [MCP Python SDK v1](https://py.sdk.modelcontextprotocol.io/v1/) in a virtual environment and run the smoke check:

    python3 -m venv .venv
    .venv/bin/python -m pip install -r requirements-mcp.txt
    .venv/bin/python mcp_smoke.py

To connect a local MCP client, configure the stdio command as the absolute path to `.venv/bin/python` and its sole argument as the absolute path to `mcp_server.py`. Use the equivalent virtual-environment Python path on Windows.

| Tool call | What it returns |
| --- | --- |
| `get_finding({"snapshot":"promise_recorded"})` | Finding and owner, pending recovery, zero realized recovery |
| `get_finding({"snapshot":"credit_verified"})` | Same finding and owner, verified closure, USD 2,000 in synthetic recovery, ERP evidence reference |

The server has no write tools, remote listener, or live connectors. The fixture actor roles illustrate the workflow. A live adapter would require server-enforced identity, authorization, and evidence validation. The SDK dependency is optional for the original offline example.

## Stateful synthetic lifecycle test

Run `python3 -m unittest -v test_lifecycle` without additional dependencies. The test uses a temporary SQLite database and synthetic procurement and ledger inputs. It covers missing terms, qualified exposure, a supplier promise, denied or mismatched closure, posted credit, restart and replay, a later terms revision, and credit reversal. The item and owner stay stable, and financial fields are scoped to the PayGuardrail payload.

This experiment isolates the business logic for one synthetic item and one currency. The source names are fixture labels. It does not establish authenticated source identity, cloud latency, or real vendor integration. The existing MCP snapshot demo remains separate.

## Specification and governance

Intelligent Context AI maintains the official Super API specification. Anyone can propose a change. The [lifecycle contract](spec/lifecycle.md) is a working draft. The Python, SQLite, and MCP previews are reference experiments. An official specification version is published through a versioned release approved by the maintainers.

See [Contributing](CONTRIBUTING.md) for workflow feedback, proposed spec changes, and how decisions are recorded.

## Early adopters

Open a GitHub issue with a workflow, its participating applications, the handoff that loses context, and the evidence that should close the work. Use synthetic examples. Two questions we want to test:

1. Can your applications keep referring to one work item when ownership changes?
2. What would a second Mode, such as incident resolution, need that this contract leaves out?
