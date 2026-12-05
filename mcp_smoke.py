"""Verify the public MCP example over a real local stdio session."""

import asyncio
from pathlib import Path
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main():
    server = StdioServerParameters(
        command=sys.executable,
        args=[str(Path(__file__).with_name("mcp_server.py"))],
    )
    async with stdio_client(server) as (reader, writer):
        async with ClientSession(reader, writer) as session:
            await session.initialize()
            tools = (await session.list_tools()).tools
            assert [tool.name for tool in tools] == ["get_finding"]
            assert tools[0].annotations.readOnlyHint is True

            async def read(snapshot):
                result = await session.call_tool("get_finding", {"snapshot": snapshot})
                assert not result.isError and result.structuredContent is not None
                return result.structuredContent

            pending = await read("promise_recorded")
            closed = await read("credit_verified")
            for key in ("tenant", "item_id", "owner", "currency", "exposure_minor"):
                assert pending[key] == closed[key]
            assert pending["synthetic"] and closed["synthetic"]
            assert (pending["status"], pending["recovered_minor"]) == ("recovery_pending", 0)
            assert (closed["status"], closed["recovered_minor"]) == ("closed_verified", 200_000)
            assert closed["evidence"][:-1] == pending["evidence"]
            assert closed["evidence"][-1] == {
                "system": "on-prem-erp", "record_id": "record-3", "revision": "1"
            }
            assert await read("credit_verified") == closed
            invalid = await session.call_tool("get_finding", {"snapshot": "unknown"})
            assert invalid.isError
            print("MCP stdio smoke check passed")


if __name__ == "__main__":
    asyncio.run(main())
