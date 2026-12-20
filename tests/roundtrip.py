import asyncio
import json
import shutil
import subprocess
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main():
    p = (
        StdioServerParameters(command=sys.executable, args=[sys.argv[1]])
        if len(sys.argv) > 1
        else StdioServerParameters(command=shutil.which("bucketbrief-mcp"))
    )
    async with stdio_client(p) as (read, write):
        async with ClientSession(read, write) as client:
            await client.initialize()
            tools = (await client.list_tools()).tools
            assert len(tools) == 1 and tools[0].annotations.readOnlyHint
            assert tools[0].name == "compare_storage"
            args = dict(
                storage_gb=1000,
                download_gb=4000,
                class_a=1000,
                class_b=1000000,
                start_month="2027-01",
                months=12,
                existing_r2=True,
                current="r2",
                move_cents=1000,
            )
            r = await client.call_tool("compare_storage", arguments=args)
            assert not r.isError, r.content
            data = r.structuredContent or json.loads(r.content[0].text)
            cli = json.loads(
                subprocess.check_output(
                    ["bucketbrief"], input=json.dumps(args).encode()
                )
            )
            assert data == cli and data["lowest_cost"] is None
            assert data["first_monthly_gb_r2_strictly_below_b2"] == [3974, 4003]
            for v in (True, -1, 1.1, "100"):
                assert (
                    await client.call_tool(
                        "compare_storage", arguments=dict(args, storage_gb=v)
                    )
                ).isError
            print("CLI, MCP discovery, traffic threshold and invalid inputs passed")


asyncio.run(asyncio.wait_for(main(), 30))
