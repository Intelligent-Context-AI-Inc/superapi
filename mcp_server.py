"""Local read-only MCP adapter for a synthetic Super API finding."""

from typing import Literal

from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations

from example import fixture, project

mcp = FastMCP("Super API Preview")


@mcp.tool(annotations=ToolAnnotations(readOnlyHint=True, openWorldHint=False))
def get_finding(
    snapshot: Literal["promise_recorded", "credit_verified"],
) -> dict[str, object]:
    """Read one of two fixed snapshots of the same synthetic PayGuardrail finding."""
    tenant, item_id, obligation, events = fixture("procurement-saas", "on-prem-erp")
    history = events[:2] if snapshot == "promise_recorded" else events
    return {
        "synthetic": True,
        "snapshot": snapshot,
        "currency": obligation["currency"],
        "exposure_minor": obligation["exposure_minor"],
        **project(tenant, item_id, obligation, history),
    }


if __name__ == "__main__":
    mcp.run(transport="stdio")
