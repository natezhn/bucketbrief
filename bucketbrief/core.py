"""Constant workload, direct internet reads. No account or network access."""

import json
import re
from datetime import date, timedelta
from decimal import ROUND_HALF_UP
from decimal import Decimal as D
from pathlib import Path

RATES = json.loads(Path(__file__).with_name("rates.json").read_text())
R, B = RATES["r2"], RATES["b2"]
ZERO = D(0)
M = 1000000


def money(n):
    return str(D(n).quantize(D("0.01"), rounding=ROUND_HALF_UP))


def blocks(count):
    return (count + M - 1) // M


def charges(storage, download, a, b, rate):
    return {
        "r2": {
            "storage": max(0, storage - R["free_gb"]) * rate,
            "operations": blocks(max(0, a - R["free_a"])) * D(R["a"])
            + blocks(max(0, b - R["free_b"])) * D(R["b"]),
        },
        "b2": {
            "storage": max(0, storage - B["free_gb"]) * D(B["storage_tb"]) / 1000,
            "egress": max(0, download - B["egress_multiplier"] * storage)
            * D(B["excess_gb"]),
        },
        "ia": {
            "storage": storage * D(R["ia_storage"]),
            "operations": blocks(a) * D(R["ia_a"]) + blocks(b) * D(R["ia_b"]),
            "retrieval": download * D(R["ia_retrieval"]),
        },
    }


def schedule(start, months, existing):
    change = date.fromisoformat(R["existing_start" if existing else "new_start"])

    def period(i):
        year, month = divmod(start.year * 12 + start.month - 1 + i, 12)
        return date(year, month + 1, 1)

    def rate(d):
        return D(R["revised"] if d >= change else R["storage"])

    return [
        (
            period(i).isoformat()[:7],
            rate(period(i)),
            rate(period(i + 1) - timedelta(days=1)),
        )
        for i in range(months)
    ]


def compare(
    storage_gb,
    download_gb,
    class_a,
    class_b,
    start_month,
    months,
    existing_r2,
    *,
    include_ia=False,
    current=None,
    move_cents=None,
    details=False,
):
    for value in (storage_gb, download_gb, class_a, class_b):
        if type(value) is not int or not 0 <= value <= 10**12:
            raise ValueError(
                "Use nonnegative whole GB and operation counts up to 10^12."
            )
    if download_gb and not class_b:
        raise ValueError("Include GET operations for direct downloads.")
    if not storage_gb:
        raise ValueError("Constant stored GB must be positive.")
    if type(months) is not int or not 1 <= months <= 36:
        raise ValueError("Use 1 to 36 months.")
    if any(type(x) is not bool for x in (existing_r2, include_ia, details)):
        raise ValueError("Expected booleans.")
    if not isinstance(start_month, str) or not re.fullmatch(
        r"[0-9]{4}-[0-9]{2}", start_month
    ):
        raise ValueError("Expected YYYY-MM.")
    start = date.fromisoformat(start_month + "-01")
    if not date(2026, 12, 1) <= start <= date(2029, 12, 1):
        raise ValueError("Start between 2026-12 and 2029-12.")
    if not existing_r2 and start < date(2027, 1, 1):
        raise ValueError("December 2026 R2 starts qualify as pre-2027.")
    plans = ["r2", "b2"] + (["ia"] if include_ia else [])
    if current is not None and current not in plans:
        raise ValueError("Choose an included current plan.")
    if current is None and move_cents is not None:
        raise ValueError("Specify current plan for migration.")
    if current is not None and (
        type(move_cents) is not int or not 0 <= move_cents <= 10**12
    ):
        raise ValueError(
            "Supply an explicit total switching cost in cents per alternative, even if zero."
        )
    fee = D(move_cents or 0) / 100
    rates = schedule(start, months, existing_r2)

    def invoice(rate):
        return charges(storage_gb, download_gb, class_a, class_b, rate)

    def fmt(pair):
        return [money(x) for x in pair]

    monthly = {rate: invoice(rate) for _, lo, hi in rates for rate in (lo, hi)}

    def path(p, side):
        total = fee if p != current else ZERO
        result = []
        for row in rates:
            total += sum(monthly[row[side]][p].values())
            result.append(total)
        return result

    paths = {p: [path(p, 1), path(p, 2)] for p in plans}
    ends = {p: (lo[-1], hi[-1]) for p, (lo, hi) in paths.items()}
    # Avoid a spurious winner when both totals display as the same cents.
    leaders = [
        p
        for p in plans
        if all(D(money(ends[p][1])) < D(money(ends[q][0])) for q in plans if p != q)
    ]
    fresh = (date.today() - date.fromisoformat(RATES["reviewed"])).days
    stale = not 0 <= fresh <= 30
    result = dict(
        reviewed=RATES["reviewed"],
        sources=[R["url"], B["url"]],
        start=start_month,
        months=months,
        status="refresh_rates"
        if stale
        else ("estimate" if leaders else "tie_or_uncertain"),
        lowest_cost=leaders[0] if leaders and not stale else None,
        total_usd_low_high={p: fmt(pair) for p, pair in ends.items()},
        r2_change=R["existing_start" if existing_r2 else "new_start"],
        transition_months=[d for d, l, h in rates if l != h],
        assumptions="Constant whole decimal GB, full allowances, direct downloads, standard pay-as-you-go. No taxes, partner routes, discounts or service equivalence checks. Future rates held flat after announced changes.",
        move_cents_per_alternative=move_cents,
        current=current,
    )
    if include_ia:
        result["ia_assumption"] = (
            "Every object stays at least 30 days. Retrieved GB equals direct downloads. No internal reads or copies."
        )
    if current:
        base = paths[current]
        result["vs_current"] = {}
        for p in plans:
            if p == current:
                continue
            # Payback is the first month with positive conservative savings that persist.
            net = [a - b for a, b in zip(base[0], paths[p][1])]
            last_loss = max(
                (i for i, x in enumerate(net) if D(money(x)) <= 0), default=-1
            )
            result["vs_current"][p] = dict(
                net_savings_usd_low_high=fmt([net[-1], base[1][-1] - paths[p][0][-1]]),
                break_even_move_usd_low_high=fmt(
                    [net[-1] + fee, base[1][-1] - paths[p][0][-1] + fee]
                ),
                sustained_payback_month=last_loss + 2
                if last_loss + 1 < months
                else None,
            )
    # Only B2 grows with egress in the standard-tier pair. Include switching fees.
    free = storage_gb * B["egress_multiplier"]
    slope = months * D(B["excess_gb"])
    floor = ends["b2"][0] - max(0, download_gb - free) * slope

    def first(rate_total):
        if floor > rate_total:
            return 0
        return free + int((rate_total - floor) // slope) + 1

    result["first_monthly_gb_r2_strictly_below_b2"] = [first(t) for t in ends["r2"]]
    if details:
        result["monthly_components_usd_by_r2_rate"] = {
            str(rate): {p: {k: str(v) for k, v in invoice[p].items()} for p in plans}
            for rate, invoice in monthly.items()
        }
        result["rate_month_counts"] = {
            f"{l}..{h}": sum((x, y) == (l, h) for _, x, y in rates) for _, l, h in rates
        }
    return result
