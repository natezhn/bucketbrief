from typing import Literal

from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations
from pydantic import StrictBool, StrictInt

from .core import compare

server = FastMCP(
    "BucketBrief",
    instructions="Estimate only. No cloud access. Never request account credentials. Report uncertainty and source date. Do not propose migrations on stale data.",
)


@server.tool(
    annotations=ToolAnnotations(
        readOnlyHint=True,
        destructiveHint=False,
        idempotentHint=False,
        openWorldHint=False,
    )
)
def compare_storage(
    storage_gb: StrictInt,
    download_gb: StrictInt,
    class_a: StrictInt,
    class_b: StrictInt,
    start_month: str,
    months: StrictInt,
    existing_r2: StrictBool,
    include_ia: StrictBool = False,
    current: Literal["r2", "b2", "ia"] | None = None,
    move_cents: StrictInt | None = None,
    details: StrictBool = False,
) -> dict:
    """Estimate R2 Standard vs B2 for a dedicated constant workload. Whole decimal GB stored and directly downloaded monthly. Supply R2 monthly Class A and B counts including GETs, YYYY-MM start, 1-36 months. existing_r2 means uninterrupted subscription since before 2027. Only include R2 IA if all objects stay 30+ days and retrieval equals downloads. For payback supply current plan and all-in one-time move_cents per alternative. Details adds rate components. The download threshold compares R2 Standard vs B2 at fixed operation counts. Ties and stale rates give no winner."""
    return compare(**locals())


def main():
    server.run(transport="stdio")
