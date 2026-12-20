#!/usr/bin/env python3
"""Compare VPS plans on a like-for-like basis.

Flash-sale and annual plans are usually quoted as a lump sum for a billing
period, which makes them hard to compare against monthly plans. This tool
normalises every plan to an effective monthly price and derives unit costs
(per vCPU, per GiB of RAM, per TiB of monthly transfer), then ranks the
plans by a simple value score so the cheapest-for-what-you-get plan is
obvious at a glance.

Zero dependencies; Python 3.9+ standard library only.
"""

import argparse
import json
import sys
from dataclasses import dataclass


@dataclass
class Plan:
    name: str
    price: float          # total price for the billing period
    months: float = 1.0   # length of the billing period in months
    vcpu: float = 0.0
    ram_gb: float = 0.0
    disk_gb: float = 0.0
    transfer_tb: float = 0.0  # monthly transfer allowance, TiB
    setup_fee: float = 0.0    # one-off fee, amortised over the period

    @property
    def effective_monthly(self) -> float:
        """Monthly cost including the amortised setup fee."""
        return (self.price + self.setup_fee) / self.months

    def unit_cost(self, amount: float):
        """Effective monthly cost per unit of a resource, or None."""
        if amount <= 0:
            return None
        return self.effective_monthly / amount

    @property
    def value_score(self) -> float:
        """Resource-per-dollar score; higher is better value.

        Weights favour RAM and CPU (what usually bottlenecks a small VPS),
        then transfer, then disk. Plans missing a resource simply score
        nothing for that component.
        """
        monthly = self.effective_monthly
        if monthly <= 0:
            return float("inf")
        weighted = (
            2.0 * self.vcpu
            + 2.0 * self.ram_gb
            + 0.5 * self.transfer_tb
            + 0.05 * self.disk_gb
        )
        return weighted / monthly


def parse_plan(spec: str) -> Plan:
    """Parse ``name:price[:months[:vcpu[:ram_gb[:disk_gb[:transfer_tb]]]]]``."""
    parts = spec.split(":")
    if len(parts) < 2 or not parts[0]:
        raise ValueError(f"plan spec needs at least name:price, got {spec!r}")
    numbers = []
    for raw in parts[1:]:
        try:
            numbers.append(float(raw))
        except ValueError:
            raise ValueError(f"non-numeric field {raw!r} in plan spec {spec!r}")
    fields = ["price", "months", "vcpu", "ram_gb", "disk_gb", "transfer_tb"]
    plan = Plan(name=parts[0], price=numbers[0])
    for field, value in zip(fields[1:], numbers[1:]):
        setattr(plan, field, value)
    if plan.price < 0 or plan.months <= 0:
        raise ValueError(f"price must be >= 0 and months > 0 in {spec!r}")
    return plan


def load_plans_file(path: str):
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    if not isinstance(data, list):
        raise ValueError("plans file must contain a JSON list of plan objects")
    plans = []
    for item in data:
        if not isinstance(item, dict) or "name" not in item or "price" not in item:
            raise ValueError(f"each plan needs at least name and price: {item!r}")
        known = {f for f in Plan.__dataclass_fields__}
        plans.append(Plan(**{k: v for k, v in item.items() if k in known}))
    return plans


def fmt(value, suffix=""):
    return "-" if value is None else f"${value:,.2f}{suffix}"


def render_table(plans) -> str:
    ranked = sorted(plans, key=lambda p: p.value_score, reverse=True)
    header = (
        f"{'#':<3}{'Plan':<24}{'Eff./mo':>9}{'Yearly':>9}"
        f"{'$/vCPU':>9}{'$/GiB':>9}{'$/TiB':>9}{'Score':>8}"
    )
    lines = [header, "-" * len(header)]
    for i, p in enumerate(ranked, 1):
        lines.append(
            f"{i:<3}{p.name[:23]:<24}"
            f"{fmt(p.effective_monthly):>9}"
            f"{fmt(p.effective_monthly * 12):>9}"
            f"{fmt(p.unit_cost(p.vcpu)):>9}"
            f"{fmt(p.unit_cost(p.ram_gb)):>9}"
            f"{fmt(p.unit_cost(p.transfer_tb)):>9}"
            f"{p.value_score:>8.2f}"
        )
    best = ranked[0]
    lines.append("")
    lines.append(
        f"Best value: {best.name} at {fmt(best.effective_monthly)}/mo effective "
        f"({fmt(best.effective_monthly * 12)}/yr), score {best.value_score:.2f}."
    )
    return "\n".join(lines)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="Compare VPS plans by effective monthly and unit costs."
    )
    parser.add_argument(
        "--plan",
        action="append",
        default=[],
        metavar="SPEC",
        help="name:price[:months[:vcpu[:ram_gb[:disk_gb[:transfer_tb]]]]] "
        "(repeatable). Example: --plan flash:36.90:12:1:1:20:1",
    )
    parser.add_argument(
        "--file",
        metavar="PATH",
        help="JSON file with a list of plan objects "
        "(name, price, months, vcpu, ram_gb, disk_gb, transfer_tb, setup_fee)",
    )
    parser.add_argument(
        "--max-yearly",
        type=float,
        metavar="USD",
        help="only show plans whose effective yearly cost is at most USD",
    )
    args = parser.parse_args(argv)

    try:
        plans = [parse_plan(s) for s in args.plan]
        if args.file:
            plans.extend(load_plans_file(args.file))
    except (ValueError, OSError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if not plans:
        parser.print_usage(sys.stderr)
        print("error: give at least one --plan or --file", file=sys.stderr)
        return 2

    if args.max_yearly is not None:
        plans = [p for p in plans if p.effective_monthly * 12 <= args.max_yearly]
        if not plans:
            print(f"No plans at or under ${args.max_yearly:,.2f}/yr effective.")
            return 0

    print(render_table(plans))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
