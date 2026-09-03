import unittest

from stage_a.config import SimConfig, AssetConfig
from stage_a.amm import ConstantProductAMM
from stage_a.simulation import Simulation
from stage_a.metrics import compute_metrics
from stage_a.redemption import RedemptionMechanism, RedeemResult
from stage_a.borrowing import BorrowingMechanism, BorrowResult
from stage_a.state import SimState


class TestSmoke(unittest.TestCase):
    def test_very_short_run_completes(self):
        cfg = SimConfig(timestep_seconds=60, horizon_minutes=5, random_seed=0)
        amm = ConstantProductAMM(
            cfg.xusd_initial_reserve, cfg.asset_initial_reserve, fee_bps=0
        )
        sim = Simulation(cfg, amm)
        result = sim.run()
        self.assertEqual(result.total_ticks, 5)

    def test_two_tick_run_deterministic(self):
        cfg = SimConfig(timestep_seconds=60, horizon_minutes=2, random_seed=7)
        amm = ConstantProductAMM(1_000_000, 5_000, fee_bps=0)
        sim = Simulation(cfg, amm)
        result = sim.run()
        self.assertEqual(result.total_ticks, 2)
        self.assertEqual(len(result.peg_history), 2)

    def test_metrics_no_crash(self):
        cfg = SimConfig(timestep_seconds=60, horizon_minutes=30, random_seed=123)
        amm = ConstantProductAMM(1_000_000, 5_000, fee_bps=5)
        sim = Simulation(cfg, amm)
        result = sim.run()
        self.assertIsNotNone(result.max_peg_deviation)
        self.assertIsNotNone(result.min_peg_deviation)

    def test_redemption_placeholder_noop(self):
        rm = RedemptionMechanism()
        result = rm.try_redeem(100_000)
        self.assertIsInstance(result, RedeemResult)
        self.assertEqual(result.xusd_burned, 0.0)

    def test_borrowing_placeholder_noop(self):
        bm = BorrowingMechanism()
        result = bm.try_borrow(100_000)
        self.assertIsInstance(result, BorrowResult)
        self.assertEqual(result.xusd_minted, 0.0)

    def test_metrics_empty_state(self):
        result = compute_metrics(SimState())
        self.assertEqual(result.total_ticks, 0)
        self.assertEqual(result.max_peg_deviation, 0.0)

    def test_different_asset_runs(self):
        cfg = SimConfig(
            timestep_seconds=60,
            horizon_minutes=5,
            random_seed=42,
            asset=AssetConfig(name="INF", starting_usd_price=50.0),
        )
        amm = ConstantProductAMM(1_000_000, 5_000, fee_bps=0)
        sim = Simulation(cfg, amm)
        result = sim.run()
        self.assertEqual(result.total_ticks, 5)


if __name__ == "__main__":
    unittest.main()
