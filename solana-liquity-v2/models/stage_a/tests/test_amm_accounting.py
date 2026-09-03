import unittest

from stage_a.amm import ConstantProductAMM


class TestAmmAccounting(unittest.TestCase):
    def test_initial_reserves(self):
        amm = ConstantProductAMM(1_000_000, 5_000)
        self.assertEqual(amm.xusd_reserve, 1_000_000.0)
        self.assertEqual(amm.asset_reserve, 5_000.0)

    def test_pool_price(self):
        amm = ConstantProductAMM(1_000_000, 5_000)
        self.assertEqual(amm.pool_price(), 200.0)

    def test_zero_fee_swap_preserves_k(self):
        x0, a0 = 1_000_000.0, 5_000.0
        amm = ConstantProductAMM(x0, a0, fee_bps=0)
        k_before = amm.k
        amm.swap_xusd_for_asset(50_000)
        self.assertAlmostEqual(amm.k, k_before, places=9)

    def test_zero_fee_swap_both_directions(self):
        x0, a0 = 1_000_000.0, 5_000.0
        amm = ConstantProductAMM(x0, a0, fee_bps=0)
        k_before = amm.k
        amm.swap_xusd_for_asset(50_000)
        self.assertAlmostEqual(amm.k, k_before, places=9)
        amm.swap_asset_for_xusd(200)
        self.assertAlmostEqual(amm.k, k_before, places=9)

    def test_fee_swap_does_not_preserve_k(self):
        amm = ConstantProductAMM(1_000_000, 5_000, fee_bps=30)
        k_before = amm.k
        xusd_in = 50_000
        amm.swap_xusd_for_asset(xusd_in)
        self.assertNotEqual(amm.k, k_before)
        self.assertAlmostEqual(amm.total_fees_collected_xusd, xusd_in * 30 / 10000)

    def test_fee_accounting_correct(self):
        amm = ConstantProductAMM(1_000_000, 5_000, fee_bps=10)
        fee_fraction = 10 / 10000
        xusd_in = 100_000
        expected_fee = xusd_in * fee_fraction
        amm.swap_xusd_for_asset(xusd_in)
        self.assertAlmostEqual(amm.total_fees_collected_xusd, expected_fee)

    def test_negative_input_raises(self):
        amm = ConstantProductAMM(1_000_000, 5_000)
        with self.assertRaises(ValueError):
            amm.swap_xusd_for_asset(-100)
        with self.assertRaises(ValueError):
            amm.swap_asset_for_xusd(-100)

    def test_zero_input_raises(self):
        amm = ConstantProductAMM(1_000_000, 5_000)
        with self.assertRaises(ValueError):
            amm.swap_xusd_for_asset(0)
        with self.assertRaises(ValueError):
            amm.swap_asset_for_xusd(0)

    def test_large_swap_asymptotic(self):
        amm = ConstantProductAMM(1_000_000, 5_000)
        asset_out = amm.swap_xusd_for_asset(1_000_000_000)
        self.assertGreater(asset_out, 0)
        self.assertLess(asset_out, 5_000)
        self.assertAlmostEqual(amm.asset_reserve, 4.995, places=2)

    def test_negative_fee_raises(self):
        with self.assertRaises(ValueError):
            ConstantProductAMM(1_000_000, 5_000, fee_bps=-1)

    def test_non_positive_reserve_raises(self):
        with self.assertRaises(ValueError):
            ConstantProductAMM(0, 5_000)
        with self.assertRaises(ValueError):
            ConstantProductAMM(1_000_000, 0)

    def test_fee_swap_asset_side(self):
        amm = ConstantProductAMM(1_000_000, 5_000, fee_bps=20)
        fee_fraction = 20 / 10000
        asset_in = 100
        expected_fee = asset_in * fee_fraction
        amm.swap_asset_for_xusd(asset_in)
        self.assertAlmostEqual(amm.total_fees_collected_asset, expected_fee)

    def test_k_unchanged_over_multiple_swaps_no_fee(self):
        amm = ConstantProductAMM(1_000_000, 5_000, fee_bps=0)
        k_before = amm.k
        amm.swap_xusd_for_asset(10_000)
        amm.swap_asset_for_xusd(50)
        amm.swap_xusd_for_asset(5_000)
        amm.swap_asset_for_xusd(25)
        self.assertAlmostEqual(amm.k, k_before, places=9)


if __name__ == "__main__":
    unittest.main()
