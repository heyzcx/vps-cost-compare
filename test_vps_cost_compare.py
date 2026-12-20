#!/usr/bin/env python3
"""Tests for vps_cost_compare. Run: python3 -m unittest -v"""

import unittest

from vps_cost_compare import Plan, parse_plan, render_table


class TestPlan(unittest.TestCase):
    def test_annual_plan_effective_monthly(self):
        plan = Plan(name="flash", price=36.90, months=12)
        self.assertAlmostEqual(plan.effective_monthly, 3.075)

    def test_setup_fee_is_amortised(self):
        plan = Plan(name="setup", price=60, months=12, setup_fee=12)
        self.assertAlmostEqual(plan.effective_monthly, 6.0)

    def test_unit_cost_missing_resource_is_none(self):
        plan = Plan(name="bare", price=5)
        self.assertIsNone(plan.unit_cost(plan.vcpu))
        self.assertAlmostEqual(Plan(name="x", price=10, ram_gb=2).unit_cost(2), 5.0)

    def test_better_specs_same_price_score_higher(self):
        small = Plan(name="small", price=5, vcpu=1, ram_gb=1)
        big = Plan(name="big", price=5, vcpu=2, ram_gb=4)
        self.assertGreater(big.value_score, small.value_score)


class TestParsePlan(unittest.TestCase):
    def test_full_spec(self):
        plan = parse_plan("flash:36.90:12:1:1:20:1")
        self.assertEqual(plan.name, "flash")
        self.assertEqual(plan.months, 12)
        self.assertEqual(plan.transfer_tb, 1)

    def test_minimal_spec_defaults_to_monthly(self):
        self.assertEqual(parse_plan("basic:4.99").months, 1.0)

    def test_bad_specs_raise(self):
        for spec in ("nocolon", "x:abc", "x:10:0", ":10"):
            with self.assertRaises(ValueError):
                parse_plan(spec)


class TestRender(unittest.TestCase):
    def test_best_value_named_last(self):
        out = render_table(
            [Plan(name="pricey", price=20, vcpu=1, ram_gb=1),
             Plan(name="deal", price=36, months=12, vcpu=1, ram_gb=1)]
        )
        self.assertIn("Best value: deal", out)


if __name__ == "__main__":
    unittest.main()
