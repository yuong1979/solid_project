import unittest

from stage_a.config import SimConfig, AssetConfig
from stage_a.amm import ConstantProductAMM
from stage_a.simulation import Simulation
from stage_a.metrics import compute_metrics
from stage_a.redemption import BuyRedeemMechanism, BuyRedeemResult
from stage_a.borrowing import MintSellMechanism, MintSellResult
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

    def test_buy_redeem_noop_when_not_profitable(self):
        brm = BuyRedeemMechanism(SimConfig())
        state = SimState(
            xusd_reserve=1_000_000,
            asset_reserve=5_000,
            asset_price=200.0,
            circulating_supply=1_000_000,
            protocol_debt=1_000_000,
        )
        result = brm.compute(1_000_000, 5_000, 200.0, state)
        self.assertIsInstance(result, BuyRedeemResult)
        self.assertFalse(result.feasible)

    def test_mint_sell_noop_when_not_profitable(self):
        msm = MintSellMechanism(SimConfig())
        state = SimState(
            xusd_reserve=1_000_000,
            asset_reserve=5_000,
            asset_price=200.0,
            circulating_supply=1_000_000,
        )
        result = msm.compute(1_000_000, 5_000, 200.0, state)
        self.assertIsInstance(result, MintSellResult)
        self.assertFalse(result.feasible)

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
