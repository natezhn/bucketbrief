# BucketBrief

**At what download volume does moving storage stop saving money?** Compare Cloudflare R2 Standard (r2), Backblaze B2 pay-as-you-go (b2) and optionally R2 Infrequent Access (ia). Get costs, payback and the monthly traffic level where Standard first costs less than B2. Runs locally. No keys, telemetry, account discovery or cloud changes.

## [Try the free R2 vs B2 calculator](https://natezhn.github.io/bucketbrief/)

**Same 450 TB of downloads, $450 difference.** For an existing R2 subscription with 10 TB stored and a $250 move, the 2027 example favors B2 by $118–153 with steady downloads. Three 75 TB months and nine 25 TB months instead favor R2 by $297–332. B2's unused download allowance cannot carry over to a peak month.

[See the egress math and when a CDN changes the decision](https://natezhn.github.io/bucketbrief/r2-vs-b2-egress.html). Switch between Even and Seasonal, or edit the twelve monthly totals in your browser. No account or upload needed. The calculator uses 365 days for B2 storage and assumes operations within free allowances. The CLI and MCP estimates below use constant workloads and 30-day B2 storage equivalents.

[Read the sample decision report](https://natezhn.github.io/bucketbrief/sample.html) · [Sample JSON](https://natezhn.github.io/bucketbrief/sample.json). The website counts aggregate events once per tab session without sending workload values or visitor IDs. The CLI and MCP server remain offline during estimates.

**Would you pay $9 once for a local migration report?** We're considering an import of twelve monthly totals, growth and peak scenarios, operation costs, a shareable summary and JSON. [Give private feedback without an account](https://bucketbrief-interest.tiledmask129.chatgpt.site/) or [express interest publicly on GitHub](https://github.com/natezhn/bucketbrief/issues/new?template=report-interest.yml). No bills, usage data or credentials please. You can request one launch email after feedback. No order, payment or commitment.

## Compare Cloudflare R2 and Backblaze B2 storage costs

[Official MCP Registry](https://registry.modelcontextprotocol.io/v0.1/servers/io.github.natezhn%2Fbucketbrief/versions/latest) · [Release and checksums](https://github.com/natezhn/bucketbrief/releases/tag/v0.1.0) · [Agent Skill](skills/bucketbrief/SKILL.md)

Choose one client setup below. Both use [uv](https://docs.astral.sh/uv/) to launch the local MCP server. Initial setup downloads the published wheel and dependencies.

**Codex**

```sh
codex mcp add bucketbrief -- uvx --from 'bucketbrief[mcp] @ https://github.com/natezhn/bucketbrief/releases/download/v0.1.0/bucketbrief-0.1.0-py3-none-any.whl' bucketbrief-mcp
```

**Claude Code**

```sh
claude mcp add --transport stdio bucketbrief -- uvx --from 'bucketbrief[mcp] @ https://github.com/natezhn/bucketbrief/releases/download/v0.1.0/bucketbrief-0.1.0-py3-none-any.whl' bucketbrief-mcp
```

**Optional Agent Skill**

The [skill](skills/bucketbrief/SKILL.md) explains when to use `compare_storage`, how to interpret the result and how to run a CLI example without configuring MCP. Review the instructions before installing.

```sh
npx skills add natezhn/bucketbrief --skill bucketbrief
```

The third-party [skills CLI](https://skills.sh/docs/faq) collects anonymous installation metrics by default. Set `DISABLE_TELEMETRY=1` to opt out. BucketBrief sends no usage data.


## Install for an agent

Download [bucketbrief.mcpb](https://github.com/natezhn/bucketbrief/releases/download/v0.1.0/bucketbrief.mcpb) and open it in a client supporting MCPB 0.4 with the uv runtime. For other stdio hosts, install [uv](https://docs.astral.sh/uv/) and use this configuration.

```json
{
  "mcpServers": {
    "bucketbrief": {
      "command": "uvx",
      "args": [
        "--from",
        "bucketbrief[mcp] @ https://github.com/natezhn/bucketbrief/releases/download/v0.1.0/bucketbrief-0.1.0-py3-none-any.whl",
        "bucketbrief-mcp"
      ]
    }
  }
}
```

Initial setup downloads dependencies. Call compare_storage with the same fields as the CLI. Only supply aggregate counts and costs. Your client and model may process these values.

> Compare keeping R2 Standard with switching to B2 for $10 at the start of 2027. I subscribed in 2026. Assume 1,000 GB stored, 4,000 GB downloaded, 1,000 Class A operations and one million Class B operations per month for 12 months. Where does the cheaper option change?

## Try the CLI

Use a Python 3.11+ virtual environment. The CLI has no external runtime dependencies.

    python -m pip install https://github.com/natezhn/bucketbrief/releases/download/v0.1.0/bucketbrief-0.1.0-py3-none-any.whl
    echo '{"storage_gb":1000,"download_gb":4000,"class_a":1000,"class_b":1000000,"start_month":"2027-01","months":12,"existing_r2":true,"current":"r2","move_cents":1000,"details":true}' | bucketbrief

With this snapshot, the example yields $209.39–$212.85 for R2 and $212.57 for B2 including the $10 switch. The transition month makes the comparison inconclusive. R2 first costs less at 3,974–4,003 GB per month, depending on the rate applied in March. Try changing downloads to 3,000 and 4,500 GB.

## Model and limits

- Use a full, constant workload with dedicated free allowances, one region and direct internet reads. Use positive whole decimal GB stored and whole GB downloaded monthly. Each TB is modeled as 1,000 GB. Daily peak and time-average storage are assumed equal.
- Supply actual R2 Class A and B operation counts per month. Count multipart and listing operations appropriately. Downloads require GETs. Excludes B2 Class D, partner routes, CDN caching, other billing services, taxes, special contracts and extra bucket fees.
- existing_r2 means an uninterrupted subscription started before January 2027. New and reactivated subscriptions from January use the new rate. Choose a calendar start month from December 2026 through December 2029 and a 1–36 month horizon. Rates stay flat beyond announced changes. Actual billing cycles can differ.
- March 2027 spans the existing-subscriber change. Both the old and new rate are applied to the entire transition month as lower and upper scenarios. No assumption about exact proration. Amounts are summed before rounding to cents. These ranges cover the modeled rate transition only.
- Set include_ia only when all objects stay at least 30 days, retrieved bytes equal direct downloads, and no internal reads or copies occur. IA has no free allowance. Do not use for churn or short-lived storage.
- For a greenfield comparison omit current and move_cents. Otherwise enter both. Include migration egress, copy requests, dual running, downtime and labor in move_cents. The same one-time cost applies to every alternative. Run separate scenarios for different fees. Never interpret a missing fee as free migration.
- Details show raw monthly components in USD and the number of months per price band. A negative break_even_move value means even a free switch loses money. A positive value is the one-time cost that would erase the savings, rounded to cents. Payback counts from month one and must persist through the horizon under the conservative scenario.
- The threshold pair gives the first whole monthly GB where R2 Standard is cheaper than B2 before display rounding, with operations fixed. It includes switching costs. It excludes IA. The two bounds reflect transition uncertainty. Zero means Standard already costs less at zero traffic under the same fixed operations.
- If status is refresh_rates, the snapshot is outside its 30-day review window. Recheck before relying on any result. Treat a null lowest_cost as inconclusive. Prices alone cannot establish latency, compliance, reliability or feature equivalence.

Sources reviewed December 20, 2026 · [Cloudflare](https://developers.cloudflare.com/r2/pricing/) · [Backblaze](https://www.backblaze.com/cloud-storage/pricing)

[Report a discrepancy](https://github.com/natezhn/bucketbrief/issues/new) using synthetic inputs and public pricing links. Omit credentials and private bills. See [usage terms](NOTICE.txt).

## Related local tools

- [WheelBrief](https://github.com/natezhn/wheelbrief) · Check Python wheel compatibility before a dependency upgrade
- [BatchBrief](https://github.com/natezhn/batchbrief) · Plan paginated searches under an API rate limit
