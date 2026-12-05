# Super API lifecycle contract

**Status: working draft.** The key words MUST and SHOULD below describe proposed requirements for a conforming implementation.

## Work item

An item MUST have a stable identity scoped to its tenant and linked to its Mode. An item MAY be unassigned at discovery. After assignment the accountable owner MUST be recorded. The shared lifecycle MUST carry the item's current status and evidence references across handoffs. Mode-specific measures, such as exposure and recovered amount, belong in the Mode payload.

## Evidence and decisions

Each evidence reference MUST identify its source, record, and revision. A system accepting evidence MUST distinguish who submitted it from which source is authoritative for the decision. An evidence reference alone does not establish authority or currentness. If required evidence is missing or cannot be verified, the item MUST expose the reason and withhold the affected outcome.

Only authorized actors or services may perform lifecycle transitions. The applicable Mode defines which evidence is sufficient for verified closure. The host MUST derive effective authority from authenticated context and policy. For PayGuardrail, a supplier promise leaves recovery pending. A matching posted credit from an authoritative source can qualify as verified recovery.

## History and replay

Accepted state changes MUST preserve traceable history. Re-delivery of the same event in its source scope MUST leave the item and its accepted history unchanged. Reuse of that event identity with different content MUST be rejected. A later correction or reversal MUST preserve the original decision and record the new disposition.

## Publication

This draft is subject to change. The offline reference and MCP adapter exercise selected behavior. Intelligent Context AI identifies official specification versions through versioned releases.
