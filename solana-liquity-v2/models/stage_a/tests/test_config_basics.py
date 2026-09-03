import unittest

from stage_a.config import SimConfig, AssetConfig


class TestConfigBasics(unittest.TestCase):
    def test_default_config(self):
        cfg = SimConfig()
        self.assertEqual(cfg.timestep_seconds, 60)
        self.assertEqual(cfg.horizon_minutes, 360)

    def test_timestep_and_horizon_independent(self):
        cfg = SimConfig(timestep_seconds=10, horizon_minutes=60)
        self.assertEqual(cfg.timestep_seconds, 10)
        self.assertEqual(cfg.horizon_minutes, 60)
        self.assertEqual(cfg.total_ticks, 360)

    def test_counterasset_changeable(self):
        cfg = SimConfig(asset=AssetConfig(name="JupSOL", starting_usd_price=180.0))
        self.assertEqual(cfg.asset.name, "JupSOL")
        self.assertEqual(cfg.asset.starting_usd_price, 180.0)

    def test_different_asset_no_code_change(self):
        cfg = SimConfig(asset=AssetConfig(name="INF", starting_usd_price=50.0))
        self.assertEqual(cfg.asset.name, "INF")

    def test_negative_timestep_raises(self):
        with self.assertRaises(ValueError):
            SimConfig(timestep_seconds=-1)

    def test_zero_horizon_raises(self):
        with self.assertRaises(ValueError):
            SimConfig(horizon_minutes=0)

    def test_total_ticks_computed_correctly(self):
        cfg = SimConfig(timestep_seconds=30, horizon_minutes=5)
        self.assertEqual(cfg.total_ticks, 10)


if __name__ == "__main__":
    unittest.main()
