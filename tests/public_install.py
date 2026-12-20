"""Exercise the documented public uvx command in a fresh client."""
import asyncio
import json
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main():
    readme = (Path(__file__).resolve().parents[1] / "README.md").read_text()
    config = json.loads(readme.split("```json")[1].split("```")[0])
    params = StdioServerParameters(**config["mcpServers"]["bucketbrief"])
    args = json.loads(readme.split("echo '")[1].split("' | bucketbrief")[0])
    async with stdio_client(params) as (r, w):
        async with ClientSession(r, w) as client:
            await client.initialize()
            assert [tool.name for tool in (await client.list_tools()).tools] == ["compare_storage"]
            result = await client.call_tool("compare_storage", arguments=args)
            assert not result.isError, result.content
            data = result.structuredContent or json.loads(result.content[0].text)
            assert data["first_monthly_gb_r2_strictly_below_b2"] == [3974, 4003]
            assert data["lowest_cost"] is None
            print("Public installation and migration example passed")


asyncio.run(asyncio.wait_for(main(), 120))
