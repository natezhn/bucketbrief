import unittest
from datetime import date
from decimal import Decimal as D
from unittest.mock import patch

from bucketbrief.core import charges, compare


class Cases(unittest.TestCase):
    def setUp(self):
        p = patch("bucketbrief.core.date", wraps=date)
        self.clock = p.start()
        self.clock.today.return_value = date(2026, 12, 20)
        self.addCleanup(p.stop)

    def run_case(self, **kwargs):
        args = dict(
            storage_gb=1000,
            download_gb=100,
            class_a=1000,
            class_b=1000000,
            start_month="2027-01",
            months=1,
            existing_r2=False,
        )
        return compare(**(args | kwargs))

    def test_cloudflare_standard_example(self):
        self.assertEqual(
            self.run_case(download_gb=1000000)["total_usd_low_high"]["r2"],
            ["18.32"] * 2,
        )

    def test_cloudflare_ia_minimum_charge_components(self):
        # Already adjusted for 30-day storage floor. Official example bills 1000 GB retrieved.
        self.assertEqual(
            sum(charges(1000, 1000, 1000, 1000000, D(".0185"))["ia"].values()),
            D("29.90"),
        )

    def test_cloudflare_asset_example(self):
        self.assertEqual(
            self.run_case(storage_gb=10, class_a=100000, class_b=300000000)[
                "total_usd_low_high"
            ]["r2"][0],
            "104.40",
        )

    def test_rounding(self):
        x = self.run_case(
            storage_gb=10, class_a=1000001, class_b=10000001, include_ia=True
        )
        self.assertEqual(x["total_usd_low_high"]["r2"][0], "4.86")
        self.assertEqual(x["total_usd_low_high"]["ia"][0], "29.00")

    def test_b2(self):
        for gb, charge in [(2999, "6.88"), (3000, "6.88"), (3001, "6.89")]:
            self.assertEqual(
                self.run_case(download_gb=gb)["total_usd_low_high"]["b2"][0], charge
            )

    def test_transition(self):
        r = self.run_case(
            months=12, existing_r2=True, download_gb=4000, current="r2", move_cents=1000
        )
        self.assertEqual(r["transition_months"], ["2027-03"])
        self.assertEqual(r["total_usd_low_high"]["r2"], ["209.39", "212.85"])
        self.assertEqual(r["first_monthly_gb_r2_strictly_below_b2"], [3974, 4003])
        self.assertIsNone(r["lowest_cost"])
        self.assertIsNone(r["vs_current"]["b2"]["sustained_payback_month"])

    def test_new_existing(self):
        self.assertEqual(
            self.run_case(existing_r2=True)["total_usd_low_high"]["r2"][0], "14.85"
        )
        self.assertEqual(
            self.run_case(existing_r2=True, start_month="2027-04")[
                "total_usd_low_high"
            ]["r2"][0],
            "18.32",
        )

    def test_payback(self):
        r = self.run_case(existing_r2=True, months=12, current="r2", move_cents=1000)
        self.assertEqual(r["vs_current"]["b2"]["sustained_payback_month"], 2)
        self.assertEqual(
            r["vs_current"]["b2"]["net_savings_usd_low_high"], ["116.82", "120.28"]
        )

    def test_move_ceiling(self):
        for fee in (0, 1000, 50000):
            r = self.run_case(existing_r2=True, months=12, current="r2", move_cents=fee)
            self.assertEqual(
                r["vs_current"]["b2"]["break_even_move_usd_low_high"],
                ["126.82", "130.28"],
            )

    def test_tie(self):
        self.assertIsNone(self.run_case(storage_gb=10, download_gb=10)["lowest_cost"])

    def test_stale(self):
        self.clock.today.return_value = date(2027, 2, 1)
        r = self.run_case()
        self.assertIsNone(r["lowest_cost"])
        self.assertEqual(r["status"], "refresh_rates")

    def test_invalid(self):
        for args in [
            dict(current="r2"),
            dict(move_cents=1),
            dict(months=37),
            dict(class_b=0),
            dict(storage_gb=-1),
            dict(storage_gb=1.5),
            dict(existing_r2=0),
            dict(class_a=True),
            dict(start_month="2027-13"),
            dict(current="ia", move_cents=1),
        ]:
            with self.assertRaises(ValueError):
                self.run_case(**args)

    def test_boundary_grid(self):
        # Independent integer microdollar model tests both sides of the quoted threshold.
        for gb in (1, 10, 11, 50, 1000, 35000):
            for months in (1, 2, 3, 6, 12, 36):
                for existing in (True, False):
                    for current in ("r2", "b2"):
                        for fee in (0, 1000, 25000):
                            r = self.run_case(
                                storage_gb=gb,
                                existing_r2=existing,
                                months=months,
                                current=current,
                                move_cents=fee,
                            )
                            for i, threshold in enumerate(
                                r["first_monthly_gb_r2_strictly_below_b2"]
                            ):
                                old = min(months, 3 - i) if existing else 0
                                standard = max(0, gb - 10) * (
                                    old * 15000 + (months - old) * 18500
                                ) + (fee * 10000 if current == "b2" else 0)

                                def b2(x):
                                    return months * (
                                        max(0, gb - 10) * 6950
                                        + max(0, x - gb * 3) * 10000
                                    ) + (fee * 10000 if current == "r2" else 0)

                                self.assertGreater(b2(threshold), standard)
                                if threshold:
                                    self.assertLessEqual(b2(threshold - 1), standard)
