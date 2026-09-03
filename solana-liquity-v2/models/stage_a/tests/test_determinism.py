import unittest

from stage_a.config import SimConfig
from stage_a.amm import ConstantProductAMM
from stage_a.simulation import Simulation


class TestDeterminism(unittest.TestCase):
    def test_same_seed_same_result(self):
        cfg = SimConfig(
            timestep_seconds=60,
            horizon_minutes=30,
            random_seed=42,
        )
        amm1 = ConstantProductAMM(
            cfg.xusd_initial_reserve, cfg.asset_initial_reserve, fee_bps=0
        )
        amm2 = ConstantProductAMM(
            cfg.xusd_initial_reserve, cfg.asset_initial_reserve, fee_bps=0
        )
        sim1 = Simulation(cfg, amm1)
        sim2 = Simulation(cfg, amm2)
        r1 = sim1.run()
        r2 = sim2.run()
        self.assertEqual(r1.max_peg_deviation, r2.max_peg_deviation)
        self.assertEqual(r1.min_peg_deviation, r2.min_peg_deviation)
        self.assertEqual(r1.peg_history, r2.peg_history)

    def test_different_seed_different_result(self):
        cfg1 = SimConfig(timestep_seconds=60, horizon_minutes=10, random_seed=1)
        cfg2 = SimConfig(timestep_seconds=60, horizon_minutes=10, random_seed=2)
        amm1 = ConstantProductAMM(
            cfg1.xusd_initial_reserve, cfg1.asset_initial_reserve, fee_bps=0
        )
        amm2 = ConstantProductAMM(
            cfg2.xusd_initial_reserve, cfg2.asset_initial_reserve, fee_bps=0
        )
        r1 = Simulation(cfg1, amm1).run()
        r2 = Simulation(cfg2, amm2).run()
        self.assertNotEqual(r1.peg_history, r2.peg_history)

    def test_seed_recorded_in_state(self):
        cfg = SimConfig(timestep_seconds=60, horizon_minutes=10, random_seed=99)
        amm = ConstantProductAMM(cfg.xusd_initial_reserve, cfg.asset_initial_reserve)
        sim = Simulation(cfg, amm)
        sim.run()
        self.assertEqual(sim.state.seed_used, 99)


if __name__ == "__main__":
    unittest.main()
