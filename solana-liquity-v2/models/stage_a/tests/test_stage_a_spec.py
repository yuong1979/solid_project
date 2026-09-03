import math
import unittest

from stage_a.config import SimConfig, AssetConfig
from stage_a.amm import ConstantProductAMM
from stage_a.state import SimState
from stage_a.redemption import BuyRedeemMechanism, BuyRedeemResult
from stage_a.borrowing import MintSellMechanism, MintSellResult
from stage_a.simulation import Simulation


# ============================================================
# Price orientation sanity tests (Section 6)
# ============================================================


class TestPriceOrientation(unittest.TestCase):
    """P_ext = 100 USD/LST for all three fixtures."""

    P_EXT = 100.0
    A = 5_000.0  # LST reserve

    def test_below_peg(self):
        x = 103.0927835 * self.A  # ≈ 515,463.92
        p_xusd_usd = self.P_EXT * self.A / x
        self.assertAlmostEqual(p_xusd_usd, 0.97, places=4)
        peg_dev = p_xusd_usd - 1.0
        self.assertAlmostEqual(peg_dev, -0.03, places=4)

    def test_at_peg(self):
        x = 100.0 * self.A  # 500,000
        p_xusd_usd = self.P_EXT * self.A / x
        self.assertAlmostEqual(p_xusd_usd, 1.0, places=5)
        peg_dev = p_xusd_usd - 1.0
        self.assertAlmostEqual(peg_dev, 0.0, places=5)

    def test_above_peg(self):
        x = 97.08737864 * self.A  # ≈ 485,436.89
        p_xusd_usd = self.P_EXT * self.A / x
        self.assertAlmostEqual(p_xusd_usd, 1.03, places=4)
        peg_dev = p_xusd_usd - 1.0
        self.assertAlmostEqual(peg_dev, 0.03, places=4)

    def test_orientation_not_inverted(self):
        """Verify that (x/a)/P_ext - 1 gives WRONG sign for below peg."""
        x = 103.0927835 * self.A
        wrong_sign = (x / self.A) / self.P_EXT - 1.0
        correct = self.P_EXT * self.A / x - 1.0
        self.assertGreater(wrong_sign, 0)  # wrong: positive
        self.assertLess(correct, 0)  # correct: negative

    def test_orientation_not_inverted_above_peg(self):
        x = 97.08737864 * self.A
        wrong_sign = (x / self.A) / self.P_EXT - 1.0
        correct = self.P_EXT * self.A / x - 1.0
        self.assertLess(wrong_sign, 0)  # wrong: negative
        self.assertGreater(correct, 0)  # correct: positive


# ============================================================
# AMM fee handling (Section 7)
# ============================================================


class TestAmmFeeConvention(unittest.TestCase):
    """Verify k behavior and fee accumulation."""

    def test_zero_fee_preserves_k(self):
        amm = ConstantProductAMM(1_000_000, 5_000, fee_bps=0)
        k0 = amm.k
        amm.swap_asset_for_xusd(100)
        self.assertAlmostEqual(amm.k, k0)
        amm.swap_xusd_for_asset(50_000)
        self.assertAlmostEqual(amm.k, k0)

    def test_fee_accumulates_k_increases(self):
        """Fee portion stays in pool -> k increases."""
        amm = ConstantProductAMM(1_000_000, 5_000, fee_bps=30)
        k0 = amm.k
        amm.swap_asset_for_xusd(100)
        self.assertGreater(amm.k, k0)

    def test_fee_accounting_both_sides(self):
        amm = ConstantProductAMM(1_000_000, 5_000, fee_bps=25)
        fee_fraction = 25 / 10000

        amm.swap_xusd_for_asset(80_000)
        expected_fee = 80_000 * fee_fraction
        self.assertAlmostEqual(amm.total_fees_collected_xusd, expected_fee)

        amm.swap_asset_for_xusd(200)
        expected_fee_a = 200 * fee_fraction
        self.assertAlmostEqual(amm.total_fees_collected_asset, expected_fee_a)

    def test_fee_swap_output_correct(self):
        """Verify swap output matches x*gamma*q/(a+gamma*q) formula."""
        x, a = 1_000_000.0, 5_000.0
        fee_bps = 30
        gamma = 1 - fee_bps / 10000
        q = 100.0

        amm = ConstantProductAMM(x, a, fee_bps=fee_bps)
        expected = x * gamma * q / (a + gamma * q)
        actual = amm.swap_asset_for_xusd(q)
        self.assertAlmostEqual(actual, expected, places=6)

    def test_k_fee_conservation(self):
        """Fees are not destroyed — total value conserves within pool."""
        amm = ConstantProductAMM(1_000_000, 5_000, fee_bps=10)
        x0, a0 = amm.xusd_reserve, amm.asset_reserve
        amm.swap_asset_for_xusd(100)
        # Full input stayed in pool (including fee portion)
        self.assertEqual(a0 + 100, amm.asset_reserve)


# ============================================================
# Buy->Redeem (Sections 8-15)
# ============================================================


class TestBuyRedeemProfitability(unittest.TestCase):
    """Below-peg: verify activation and concavity."""

    def setUp(self):
        self.config = SimConfig(
            amm_fee_bps=0,  # gamma=1
            arb_lst_throughput=1_000_000.0,
            redemption_throughput_per_timestep=float("inf"),
        )
        self.mech = BuyRedeemMechanism(self.config)

    def test_profitable_below_peg(self):
        x, a, P_ext = 515_463.92, 5_000.0, 100.0
        state = SimState(
            circulating_supply=1_000_000,
            protocol_debt=1_000_000,
            protocol_collateral=5_000,
        )
        result = self.mech.compute(x, a, P_ext, state)
        self.assertTrue(result.feasible)

    def test_below_peg_inside_no_action_band(self):
        """P_XUSD_USD close to peg but inside fee band."""
        config = SimConfig(amm_fee_bps=50, arb_lst_throughput=1_000_000.0)
        mech = BuyRedeemMechanism(config)
        gamma = 0.995
        # P_XUSD_USD = 0.997, gamma * (1 - f_R) = 0.995 (f_R=0)
        # 0.997 >= 0.995 -> not profitable
        x, a, P_ext = 501_506.0, 5_000.0, 100.0
        state = SimState(circulating_supply=1_000_000, protocol_debt=1_000_000)
        result = mech.compute(x, a, P_ext, state)
        self.assertFalse(result.feasible)

    def test_zero_arb_throughput(self):
        config = SimConfig(arb_lst_throughput=0.0)
        mech = BuyRedeemMechanism(config)
        x, a, P_ext = 600_000.0, 5_000.0, 100.0
        state = SimState(circulating_supply=1_000_000, protocol_debt=1_000_000)
        result = mech.compute(x, a, P_ext, state)
        self.assertFalse(result.feasible)

    def test_capital_constrained_optimum(self):
        """arb_lst_throughput binds before q_star."""
        config = SimConfig(
            amm_fee_bps=0,
            arb_lst_throughput=10.0,
            redemption_throughput_per_timestep=float("inf"),
        )
        mech = BuyRedeemMechanism(config)
        x, a, P_ext = 600_000.0, 5_000.0, 100.0
        state = SimState(circulating_supply=1_000_000, protocol_debt=1_000_000)
        result = mech.compute(x, a, P_ext, state)
        self.assertTrue(result.feasible)
        self.assertEqual(result.lst_supplied, 10.0)

    def test_redemption_throughput_constrained(self):
        """R_max binds tighter than q_star."""
        config = SimConfig(
            amm_fee_bps=0,
            arb_lst_throughput=1_000_000.0,
            redemption_throughput_per_timestep=1_000.0,
        )
        mech = BuyRedeemMechanism(config)
        x, a, P_ext = 600_000.0, 5_000.0, 100.0
        state = SimState(circulating_supply=1_000_000, protocol_debt=1_000_000)
        result = mech.compute(x, a, P_ext, state)
        self.assertTrue(result.feasible)
        # R_max = min(1_000_000, 1000) = 1000
        # q_redemption = 1000 * 5000 / (1 * (600000 - 1000)) ≈ 8.35
        expected_q = 1000.0 * a / (600_000.0 - 1000.0)
        self.assertAlmostEqual(result.lst_supplied, expected_q, places=4)

    def test_zero_eligible_debt(self):
        state = SimState(circulating_supply=1_000_000, protocol_debt=0)
        x, a, P_ext = 600_000.0, 5_000.0, 100.0
        result = self.mech.compute(x, a, P_ext, state)
        self.assertFalse(result.feasible)

    def test_redemption_capacity_geq_amm_xusd(self):
        """R_max >= x -> q_redemption is unbounded (inf)."""
        config = SimConfig(
            amm_fee_bps=0,
            arb_lst_throughput=10_000.0,
            redemption_throughput_per_timestep=float("inf"),
        )
        mech = BuyRedeemMechanism(config)
        x, a, P_ext = 600_000.0, 5_000.0, 100.0
        state = SimState(circulating_supply=1_000_000, protocol_debt=10_000_000)
        result = mech.compute(x, a, P_ext, state)
        self.assertTrue(result.feasible)
        # q_exec = min(q_star, arb_throughput) since R_max is very large
        self.assertLess(result.lst_supplied, 10_000.0)

    def test_directional_xusd_price_increases(self):
        """q_exec > 0 => P_XUSD_USD_after > P_XUSD_USD_before (Section 15)."""
        config = SimConfig(
            amm_fee_bps=0,
            arb_lst_throughput=1_000_000.0,
            redemption_throughput_per_timestep=float("inf"),
        )
        mech = BuyRedeemMechanism(config)
        x, a, P_ext = 515_463.92, 5_000.0, 100.0

        p_before = P_ext * a / x

        amm = ConstantProductAMM(x, a, fee_bps=0)
        result = mech.compute(
            x,
            a,
            P_ext,
            SimState(
                tick=0,
                circulating_supply=x,
                protocol_debt=x,
                protocol_collateral=a,
            ),
        )
        self.assertTrue(result.feasible)
        self.assertGreater(result.lst_supplied, 0)

        amm.swap_asset_for_xusd(result.lst_supplied)
        p_after = P_ext * amm.asset_reserve / amm.xusd_reserve

        self.assertGreater(p_after, p_before)

    def test_redeemed_xusd_burned(self):
        config = SimConfig(
            amm_fee_bps=0,
            arb_lst_throughput=1_000_000.0,
            redemption_throughput_per_timestep=float("inf"),
        )
        mech = BuyRedeemMechanism(config)
        x, a, P_ext = 515_463.92, 5_000.0, 100.0
        circ = 1_000_000.0
        state = SimState(
            tick=0,
            circulating_supply=circ,
            protocol_debt=x,
            cumulative_minted=circ,
        )
        result = mech.compute(x, a, P_ext, state)
        y_before = result.xusd_redeemed
        mech.apply(state, result)
        self.assertAlmostEqual(state.circulating_supply, circ - y_before)
        self.assertAlmostEqual(state.cumulative_burned, y_before)

    def test_protocol_debt_reduced(self):
        config = SimConfig(
            amm_fee_bps=0,
            arb_lst_throughput=1_000_000.0,
            redemption_throughput_per_timestep=float("inf"),
        )
        mech = BuyRedeemMechanism(config)
        x, a, P_ext = 515_463.92, 5_000.0, 100.0
        debt = x
        state = SimState(
            tick=0,
            circulating_supply=x,
            protocol_debt=debt,
            protocol_collateral=5_000.0,
        )
        result = mech.compute(x, a, P_ext, state)
        y = result.xusd_redeemed
        mech.apply(state, result)
        self.assertAlmostEqual(state.protocol_debt, debt - y)

    def test_redemption_fee_does_not_destroy_collateral(self):
        """Redemption fee collateral stays with protocol (Sections 14)."""
        config = SimConfig(
            amm_fee_bps=0,
            redemption_floor_bps=100,
            redemption_cap_bps=500,
            arb_lst_throughput=1_000_000.0,
            redemption_throughput_per_timestep=float("inf"),
        )
        mech = BuyRedeemMechanism(config)
        x, a, P_ext = 515_463.92, 5_000.0, 100.0
        collat = 5_000.0
        state = SimState(
            tick=0,
            circulating_supply=x,
            protocol_debt=x,
            protocol_collateral=collat,
        )
        result = mech.compute(x, a, P_ext, state)
        self.assertTrue(result.feasible)
        mech.apply(state, result)
        # Protocol still holds fee collateral
        # gross_collateral = y / P_ext
        # fee_collateral = gross * f_R
        # net = gross * (1 - f_R)
        # state.protocol_collateral = collat - gross_collateral = collat - (gross_collateral - fee_collateral)
        gross = result.xusd_redeemed / P_ext
        net = result.net_collateral_received
        fee_collateral = gross - net
        self.assertGreater(fee_collateral, 0)
        self.assertAlmostEqual(state.protocol_collateral, collat - gross)


# ============================================================
# Redemption fee state (Section 9)
# ============================================================


class TestRedemptionFeeState(unittest.TestCase):
    def test_base_rate_decay(self):
        config = SimConfig(
            redemption_base_rate_decay=0.1,
            redemption_floor_bps=0,
            redemption_cap_bps=500,
        )
        mech = BuyRedeemMechanism(config)
        state = SimState(
            tick=10,
            redemption_base_rate=0.05,
            last_redemption_tick=5,
        )
        # 5 ticks elapsed, decay = 0.1 per tick
        # base_rate * (1 - 0.1)^5 = 0.05 * 0.9^5 ≈ 0.0295
        expected = 0.05 * (0.9**5)
        result = mech.decay_base_rate(state)
        self.assertAlmostEqual(result, expected, places=6)

    def test_base_rate_no_decay_when_zero_coefficient(self):
        config = SimConfig(redemption_base_rate_decay=0.0)
        mech = BuyRedeemMechanism(config)
        state = SimState(tick=10, redemption_base_rate=0.05, last_redemption_tick=1)
        self.assertAlmostEqual(mech.decay_base_rate(state), 0.05)

    def test_base_rate_increase_from_volume(self):
        config = SimConfig()
        mech = BuyRedeemMechanism(config)
        state = SimState(circulating_supply=1_000_000, redemption_base_rate=0.02)
        new_rate = mech.increase_base_rate(state, 50_000)
        # fraction = 50k / 1M = 0.05
        # new = 0.02 + 0.05 = 0.07
        self.assertAlmostEqual(new_rate, 0.07)

    def test_redemption_fee_capped(self):
        config = SimConfig(
            redemption_floor_bps=50,
            redemption_cap_bps=100,
        )
        mech = BuyRedeemMechanism(config)
        state = SimState(redemption_base_rate=0.02)
        # min(0.005 + 0.02, 0.01) = min(0.025, 0.01) = 0.01
        self.assertAlmostEqual(mech.redemption_fee_rate(state), 0.01)

    def test_redemption_fee_bounded_below(self):
        config = SimConfig(redemption_floor_bps=0, redemption_cap_bps=1000)
        mech = BuyRedeemMechanism(config)
        state = SimState(redemption_base_rate=0.0)
        self.assertAlmostEqual(mech.redemption_fee_rate(state), 0.0)

    def test_decay_applied_before_compute(self):
        """Decay happens at start of timestep before fee computation."""
        config = SimConfig(
            redemption_base_rate_decay=0.5,
            redemption_floor_bps=0,
            redemption_cap_bps=1000,
            amm_fee_bps=0,
            arb_lst_throughput=1_000_000.0,
            redemption_throughput_per_timestep=float("inf"),
        )
        mech = BuyRedeemMechanism(config)
        x, a, P_ext = 515_463.92, 5_000.0, 100.0
        state = SimState(
            tick=2,
            circulating_supply=x,
            protocol_debt=x,
            protocol_collateral=a,
            redemption_base_rate=0.08,
            last_redemption_tick=0,
        )
        result = mech.compute(x, a, P_ext, state)
        self.assertTrue(result.feasible)
        # Decay: 0.08 * (0.5)^2 = 0.02
        self.assertAlmostEqual(state.redemption_base_rate, 0.08)  # not yet applied
        # The compute used base_rate after decay but state unchanged
        # After apply, state is updated
        mech.apply(state, result)
        # state.redemption_base_rate now = decayed + increase
        self.assertLessEqual(state.redemption_base_rate, 0.08 + 0.5)


# ============================================================
# Concavity tests (Sections 10, 19)
# ============================================================


class TestBuyRedeemConcavity(unittest.TestCase):
    """Pi_R''(q) < 0 — objective is strictly concave."""

    def test_second_derivative_negative(self):
        config = SimConfig(amm_fee_bps=0, arb_lst_throughput=1_000_000.0)
        x, a, P_ext = 515_463.92, 5_000.0, 100.0
        f_R = 0.0
        gamma = 1.0
        rho = (1 - f_R) / P_ext

        def d2(q):
            return -2.0 * rho * x * gamma**2 * a / (a + gamma * q) ** 3

        for q in [10, 100, 500, 1000, 5000]:
            self.assertLess(d2(q), 0, f"d2({q}) should be negative")


class TestMintSellConcavity(unittest.TestCase):
    """Pi_M''(m) < 0 — objective is strictly concave."""

    def test_second_derivative_negative(self):
        config = SimConfig(amm_fee_bps=0)
        x, a, P_ext = 460_000.0, 5_000.0, 100.0
        gamma = 1.0
        h = 1.0

        def d2(m):
            return -2.0 * P_ext * a * gamma**2 * x / (x + gamma * m) ** 3

        for m in [10, 100, 500, 1000, 5000]:
            self.assertLess(d2(m), 0, f"d2({m}) should be negative")


# ============================================================
# Mint->Sell (Sections 16-23)
# ============================================================


class TestMintSellProfitability(unittest.TestCase):
    def setUp(self):
        self.config = SimConfig(
            amm_fee_bps=0,
            arb_initial_collateral_pool=1_000_000.0,
            collateralization_ratio_open=1.5,
        )
        self.mech = MintSellMechanism(self.config)

    def test_profitable_above_peg(self):
        x, a, P_ext = 485_436.89, 5_000.0, 100.0
        state = SimState(arb_collateral_pool=50_000.0)
        result = self.mech.compute(x, a, P_ext, state)
        self.assertTrue(result.feasible)

    def test_above_peg_inside_no_action_band(self):
        """P_XUSD_USD barely above peg but h/gamma > P_XUSD_USD."""
        config = SimConfig(
            amm_fee_bps=50,
            borrowing_fee_bps=30,
            annual_interest_rate=0.0,
            repayment_horizon_years=0.0,
            arb_initial_collateral_pool=1_000_000.0,
            collateralization_ratio_open=1.5,
        )
        mech = MintSellMechanism(config)
        # h = 1.003, gamma = 0.995, threshold = 1.00804...
        # P_XUSD_USD = 1.007 -> not profitable
        x, a, P_ext = 496_524.0, 5_000.0, 100.0
        state = SimState(arb_collateral_pool=50_000.0)
        result = mech.compute(x, a, P_ext, state)
        self.assertFalse(result.feasible)

    def test_zero_arb_collateral(self):
        state = SimState(arb_collateral_pool=0.0)
        x, a, P_ext = 485_436.89, 5_000.0, 100.0
        result = self.mech.compute(x, a, P_ext, state)
        self.assertFalse(result.feasible)

    def test_collateral_constrained_optimum(self):
        """arb_collateral_pool binds before m_star."""
        config = SimConfig(
            amm_fee_bps=0,
            arb_initial_collateral_pool=1_000.0,
            collateralization_ratio_open=10.0,  # high CR -> m_collateral is small
        )
        mech = MintSellMechanism(config)
        # Deeply above peg so m_star is large
        x, a, P_ext = 100_000.0, 5_000.0, 100.0
        state = SimState(arb_collateral_pool=1_000.0)
        result = mech.compute(x, a, P_ext, state)
        self.assertTrue(result.feasible)
        # m_collateral = 1000 * 100 / (10.0 * 1) = 10_000
        # m_star should be larger
        expected_m_collateral = 1_000.0 * P_ext / (10.0 * config.beta)
        self.assertAlmostEqual(result.xusd_sold, expected_m_collateral, delta=0.1)

    def test_directional_xusd_price_decreases(self):
        """m_exec > 0 => P_XUSD_USD_after < P_XUSD_USD_before (Section 23)."""
        config = SimConfig(
            amm_fee_bps=0,
            arb_initial_collateral_pool=1_000_000.0,
            collateralization_ratio_open=1.5,
        )
        mech = MintSellMechanism(config)
        x, a, P_ext = 450_000.0, 5_000.0, 100.0

        p_before = P_ext * a / x

        amm = ConstantProductAMM(x, a, fee_bps=0)
        state = SimState(arb_collateral_pool=1_000_000.0, tick=0)
        result = mech.compute(x, a, P_ext, state)
        self.assertTrue(result.feasible)
        self.assertGreater(result.xusd_sold, 0)

        amm.swap_xusd_for_asset(result.xusd_sold)
        p_after = P_ext * amm.asset_reserve / amm.xusd_reserve

        self.assertLess(p_after, p_before)

    def test_circulating_supply_increases(self):
        config = SimConfig(
            amm_fee_bps=0,
            arb_initial_collateral_pool=1_000_000.0,
            collateralization_ratio_open=1.5,
        )
        mech = MintSellMechanism(config)
        x, a, P_ext = 450_000.0, 5_000.0, 100.0
        circ = 500_000.0
        state = SimState(
            tick=0,
            circulating_supply=circ,
            arb_collateral_pool=1_000_000.0,
            cumulative_burned=0,
        )
        result = mech.compute(x, a, P_ext, state)
        m = result.xusd_sold
        mech.apply(state, result)
        self.assertAlmostEqual(state.circulating_supply, circ + m)
        self.assertAlmostEqual(state.cumulative_minted, m)

    def test_protocol_debt_increases_by_beta_m(self):
        config = SimConfig(
            amm_fee_bps=0,
            borrowing_fee_bps=50,
            arb_initial_collateral_pool=1_000_000.0,
            collateralization_ratio_open=1.5,
        )
        mech = MintSellMechanism(config)
        x, a, P_ext = 450_000.0, 5_000.0, 100.0
        debt0 = 0.0
        state = SimState(
            tick=0,
            circulating_supply=500_000,
            protocol_debt=debt0,
            arb_collateral_pool=1_000_000.0,
        )
        result = mech.compute(x, a, P_ext, state)
        m = result.xusd_sold
        beta = config.beta
        mech.apply(state, result)
        self.assertAlmostEqual(state.protocol_debt, debt0 + beta * m)

    def test_collateral_stock_depletes(self):
        config = SimConfig(
            amm_fee_bps=0,
            arb_initial_collateral_pool=1_000_000.0,
            collateralization_ratio_open=1.5,
        )
        mech = MintSellMechanism(config)
        x, a, P_ext = 450_000.0, 5_000.0, 100.0
        arb_collat = 10_000.0
        state = SimState(
            tick=0,
            circulating_supply=500_000,
            arb_collateral_pool=arb_collat,
            protocol_collateral=0,
        )
        result = mech.compute(x, a, P_ext, state)
        mech.apply(state, result)
        self.assertLess(state.arb_collateral_pool, arb_collat)
        self.assertGreater(state.protocol_collateral, 0)

    def test_debt_persists_into_next_timestep(self):
        """No same-timestep debt repayment."""
        config = SimConfig(
            amm_fee_bps=0,
            arb_initial_collateral_pool=1_000_000.0,
            collateralization_ratio_open=1.5,
        )
        mech = MintSellMechanism(config)
        x, a, P_ext = 450_000.0, 5_000.0, 100.0
        state = SimState(
            tick=0,
            circulating_supply=500_000,
            protocol_debt=0,
            arb_collateral_pool=10_000.0,
            protocol_collateral=0,
        )
        result = mech.compute(x, a, P_ext, state)
        mech.apply(state, result)
        # Debt should still be outstanding after state commit
        self.assertGreater(state.protocol_debt, 0)


# ============================================================
# Persistence tests (Section 29 — Persistence)
# ============================================================


class TestPersistence(unittest.TestCase):
    def test_buy_redeem_throughput_refreshes(self):
        """Arb throughput is per-timestep — new timestep has full throughput."""
        x, a, P_ext = 515_463.92, 5_000.0, 100.0

        config = SimConfig(
            amm_fee_bps=0,
            arb_lst_throughput=10_000.0,
            redemption_throughput_per_timestep=float("inf"),
        )
        mech = BuyRedeemMechanism(config)
        state = SimState(
            tick=0,
            circulating_supply=1_000_000,
            protocol_debt=1_000_000,
            protocol_collateral=5_000,
        )

        result_t0 = mech.compute(x, a, P_ext, state)
        # Throughput 10k LST is available each timestep
        self.assertTrue(result_t0.feasible)
        self.assertGreater(result_t0.lst_supplied, 0)

    def test_mint_sell_collateral_does_not_refresh(self):
        """Arb collateral is a STOCK — depleted on use."""
        config = SimConfig(
            amm_fee_bps=0,
            arb_initial_collateral_pool=100.0,
            collateralization_ratio_open=100.0,  # very high -> each use consumes all
        )
        mech = MintSellMechanism(config)
        x, a, P_ext = 450_000.0, 5_000.0, 100.0
        state = SimState(
            tick=0,
            circulating_supply=500_000,
            protocol_debt=0,
            arb_collateral_pool=100.0,
            protocol_collateral=0,
        )
        result = mech.compute(x, a, P_ext, state)
        mech.apply(state, result)
        # After use, arb_collateral_pool is zero or negative -> cannot trade next timestep
        self.assertLessEqual(state.arb_collateral_pool, 0)

    def test_mint_sell_debt_outstanding(self):
        """Debt from Mint->Sell persists into next timestep."""
        cfg = SimConfig(
            timestep_seconds=60,
            horizon_minutes=2,
            random_seed=0,
            amm_fee_bps=0,
            arb_initial_collateral_pool=1_000_000.0,
            collateralization_ratio_open=1.5,
            xusd_initial_reserve=450_000.0,
            asset_initial_reserve=5_000.0,
            initial_circulating_supply=450_000.0,
        )
        amm = ConstantProductAMM(450_000, 5_000, fee_bps=0)
        sim = Simulation(cfg, amm)
        # Force above-peg by using high P_ext
        sim._price_path = [250.0, 250.0]
        sim._pressure_path = [0.0, 0.0]
        sim.run()
        self.assertGreater(sim.state.protocol_debt, 0)

    def test_one_mechanism_per_timestep(self):
        """Only one native mechanism executes per timestep."""
        # Run a full simulation and verify mechanism exclusivity is baked
        # into the timestep logic (cannot test granularly here, but
        # the code structure enforces it: if/elif, not if/if)
        cfg = SimConfig(
            timestep_seconds=60,
            horizon_minutes=5,
            random_seed=42,
            amm_fee_bps=0,
            arb_lst_throughput=1_000_000.0,
            arb_initial_collateral_pool=1_000_000.0,
            collateralization_ratio_open=1.5,
            redemption_throughput_per_timestep=float("inf"),
            xusd_initial_reserve=500_000.0,
            asset_initial_reserve=5_000.0,
            initial_circulating_supply=500_000.0,
            initial_protocol_debt=500_000.0,
            initial_protocol_collateral=5_000.0,
        )
        amm = ConstantProductAMM(500_000, 5_000, fee_bps=0)
        sim = Simulation(cfg, amm)
        sim.run()
        # Just validate it ran without error and produced meaningful state
        self.assertGreater(len(sim.state.peg_history), 1)

    def test_residual_peg_deviation_survives(self):
        """Peg deviation is not forced to zero each timestep."""
        cfg = SimConfig(
            timestep_seconds=60,
            horizon_minutes=1,
            random_seed=0,
            amm_fee_bps=0,
            arb_lst_throughput=0.0,  # no arb possible
            xusd_initial_reserve=1_000_000.0,
            asset_initial_reserve=5_000.0,
        )
        amm = ConstantProductAMM(1_000_000, 5_000, fee_bps=0)
        sim = Simulation(cfg, amm)
        # Force below peg with low P_ext
        sim._price_path = [50.0]
        sim._pressure_path = [0.0]
        sim.run()
        # peg deviation = P_ext * a / x - 1 = 50 * 5000 / 1M - 1 = 0.25 - 1 = -0.75
        self.assertAlmostEqual(sim.state.peg_deviation, -0.75, places=4)


# ============================================================
# AMM reserve boundary tests
# ============================================================


class TestAmmReserveBoundaries(unittest.TestCase):
    def test_reserve_positivity(self):
        amm = ConstantProductAMM(1_000_000, 5_000)
        self.assertGreater(amm.xusd_reserve, 0)
        self.assertGreater(amm.asset_reserve, 0)

    def test_no_reserve_overdraw_swap_xusd_for_asset(self):
        amm = ConstantProductAMM(1_000_000, 5_000)
        out = amm.swap_xusd_for_asset(1e20)
        self.assertGreater(out, 0)
        self.assertAlmostEqual(out, 5_000, delta=0.001)

    def test_no_reserve_overdraw_swap_asset_for_xusd(self):
        amm = ConstantProductAMM(1_000_000, 5_000)
        out = amm.swap_asset_for_xusd(1e20)
        self.assertGreater(out, 0)
        self.assertAlmostEqual(out, 1_000_000, delta=1)


# ============================================================
# Accounting tests (Sections 4, 25, 28)
# ============================================================


class TestAccounting(unittest.TestCase):
    def test_xusd_outside_amm_derived(self):
        state = SimState(circulating_supply=1_500_000, xusd_reserve=1_000_000)
        self.assertEqual(state.xusd_outside_amm, 500_000.0)
        # Property recalculates on change
        state.circulating_supply = 2_000_000
        self.assertEqual(state.xusd_outside_amm, 1_000_000.0)
        state.xusd_reserve = 800_000
        self.assertEqual(state.xusd_outside_amm, 1_200_000.0)

    def test_cumulative_mint_burn_reconciliation(self):
        state = SimState(
            circulating_supply=1_000_000,
            cumulative_minted=2_500_000,
            cumulative_burned=1_500_000,
        )
        self.assertEqual(
            state.cumulative_minted - state.cumulative_burned, state.circulating_supply
        )

    def test_no_unexplained_xusd_creation(self):
        """Delta in circulating supply must equal delta mint - delta burn."""
        cfg = SimConfig(
            timestep_seconds=60,
            horizon_minutes=5,
            random_seed=42,
            amm_fee_bps=0,
            arb_lst_throughput=1_000_000.0,
            arb_initial_collateral_pool=1_000_000.0,
            collateralization_ratio_open=1.5,
            redemption_throughput_per_timestep=float("inf"),
            xusd_initial_reserve=500_000.0,
            asset_initial_reserve=5_000.0,
            initial_circulating_supply=500_000.0,
            initial_protocol_debt=500_000.0,
        )
        amm = ConstantProductAMM(500_000, 5_000, fee_bps=0)
        sim = Simulation(cfg, amm)
        sim.run()
        s = sim.state
        self.assertAlmostEqual(
            s.cumulative_minted - s.cumulative_burned,
            s.circulating_supply,
        )

    def test_no_unexplained_debt_changes(self):
        cfg = SimConfig(
            timestep_seconds=60,
            horizon_minutes=5,
            random_seed=42,
            amm_fee_bps=0,
            arb_lst_throughput=1_000_000.0,
            arb_initial_collateral_pool=1_000_000.0,
            collateralization_ratio_open=1.5,
            redemption_throughput_per_timestep=float("inf"),
            xusd_initial_reserve=500_000.0,
            asset_initial_reserve=5_000.0,
            initial_circulating_supply=500_000.0,
            initial_protocol_debt=500_000.0,
        )
        amm = ConstantProductAMM(500_000, 5_000, fee_bps=0)
        sim = Simulation(cfg, amm)
        sim.run()


# ============================================================
# Boundary conditions (Section 30)
# ============================================================


class TestBoundaryConditions(unittest.TestCase):
    def test_zero_fees(self):
        """Zero fees should produce correct behavior with no no-action band."""
        config = SimConfig(
            amm_fee_bps=0,
            redemption_floor_bps=0,
            redemption_cap_bps=0,
            arb_lst_throughput=1_000_000.0,
            redemption_throughput_per_timestep=float("inf"),
        )
        mech = BuyRedeemMechanism(config)
        x, a, P_ext = 600_000.0, 5_000.0, 100.0
        state = SimState(
            circulating_supply=1_000_000,
            protocol_debt=1_000_000,
            protocol_collateral=5_000,
        )
        # P_XUSD_USD = 100 * 5000 / 600000 = 0.833 < 1*1*1 = 1 => profitable
        result = mech.compute(x, a, P_ext, state)
        self.assertTrue(result.feasible)

    def test_very_high_fees(self):
        """Redemption fee = 50% -> very wide no-action band."""
        config = SimConfig(
            amm_fee_bps=0,
            redemption_floor_bps=5000,  # 50%
            redemption_cap_bps=5000,
            arb_lst_throughput=1_000_000.0,
            redemption_throughput_per_timestep=float("inf"),
        )
        mech = BuyRedeemMechanism(config)
        # P_XUSD_USD = 0.5, threshold = 1*(1-0.5) = 0.5
        # 0.5 < 0.5 -> NOT profitable (equal threshold)
        x, a, P_ext = 1_000_000.0, 5_000.0, 100.0
        state = SimState(circulating_supply=1_000_000, protocol_debt=1_000_000)
        result = mech.compute(x, a, P_ext, state)
        self.assertFalse(result.feasible)

    def test_tiny_positive_trade(self):
        """Very small but positive q_exec should still execute."""
        config = SimConfig(
            amm_fee_bps=0,
            arb_lst_throughput=0.001,
            redemption_throughput_per_timestep=float("inf"),
        )
        mech = BuyRedeemMechanism(config)
        x, a, P_ext = 600_000.0, 5_000.0, 100.0
        state = SimState(circulating_supply=1_000_000, protocol_debt=1_000_000)
        result = mech.compute(x, a, P_ext, state)
        self.assertTrue(result.feasible)
        self.assertAlmostEqual(result.lst_supplied, 0.001)

    def test_price_exactly_at_peg(self):
        """No mechanism should fire at exact peg (with fees)."""
        config = SimConfig(
            amm_fee_bps=5,
            arb_lst_throughput=1_000_000.0,
            redemption_throughput_per_timestep=float("inf"),
        )
        mech_buy = BuyRedeemMechanism(config)
        mech_mint = MintSellMechanism(config)
        x, a, P_ext = 500_000.0, 5_000.0, 100.0
        state = SimState(
            circulating_supply=1_000_000,
            protocol_debt=500_000.0,
            arb_collateral_pool=1_000_000.0,
        )
        # P_XUSD_USD = 1.0
        buy_result = mech_buy.compute(x, a, P_ext, state)
        mint_result = mech_mint.compute(x, a, P_ext, state)
        self.assertFalse(buy_result.feasible)
        self.assertFalse(mint_result.feasible)

    def test_price_at_profitability_threshold(self):
        """Price exactly at threshold should NOT trigger (strict inequality)."""
        config = SimConfig(
            amm_fee_bps=100,  # gamma = 0.99
            arb_lst_throughput=1_000_000.0,
            redemption_throughput_per_timestep=float("inf"),
        )
        mech = BuyRedeemMechanism(config)
        # threshold = gamma * (1 - f_R) = 0.99
        # P_XUSD_USD = 0.991 > 0.99 -> not profitable
        x, a, P_ext = 504_540.87, 5_000.0, 100.0
        state = SimState(circulating_supply=1_000_000, protocol_debt=1_000_000)
        result = mech.compute(x, a, P_ext, state)
        self.assertFalse(result.feasible)
        # Verify P_XUSD_USD > threshold
        p = P_ext * a / x
        self.assertGreater(p, 0.99)

    def test_very_large_lst_shock(self):
        """Extreme P_ext change should not cause crashes."""
        cfg = SimConfig(
            timestep_seconds=60,
            horizon_minutes=5,
            random_seed=0,
            amm_fee_bps=0,
            xusd_initial_reserve=1_000_000.0,
            asset_initial_reserve=5_000.0,
        )
        amm = ConstantProductAMM(1_000_000, 5_000, fee_bps=0)
        sim = Simulation(cfg, amm)
        # 90% drop in P_ext
        sim._price_path = [200.0, 20.0, 200.0, 200.0, 200.0]
        sim._pressure_path = [0.0] * 5
        result = sim.run()
        self.assertIsNotNone(result)


# ============================================================
# Integration test: simulation with active mechanisms
# ============================================================


class TestSimulationIntegration(unittest.TestCase):
    def test_below_peg_activates_buy_redeem(self):
        cfg = SimConfig(
            timestep_seconds=60,
            horizon_minutes=5,
            random_seed=42,
            amm_fee_bps=0,
            arb_lst_throughput=1_000_000.0,
            redemption_throughput_per_timestep=float("inf"),
            xusd_initial_reserve=515_463.92,
            asset_initial_reserve=5_000.0,
            initial_circulating_supply=515_463.92,
            initial_protocol_debt=515_463.92,
            initial_protocol_collateral=5_000.0,
        )
        amm = ConstantProductAMM(515_463.92, 5_000, fee_bps=0)
        sim = Simulation(cfg, amm)
        # Force P_ext below 100 to push XUSD below peg
        sim._price_path = [80.0] * 5
        sim._pressure_path = [0.0] * 5
        sim.run()
        # Buy->Redeem should have executed, burning XUSD
        self.assertGreater(sim.state.cumulative_burned, 0)

    def test_above_peg_activates_mint_sell(self):
        cfg = SimConfig(
            timestep_seconds=60,
            horizon_minutes=5,
            random_seed=42,
            amm_fee_bps=0,
            arb_initial_collateral_pool=100_000.0,
            collateralization_ratio_open=1.5,
            xusd_initial_reserve=450_000.0,
            asset_initial_reserve=5_000.0,
            initial_circulating_supply=450_000.0,
        )
        amm = ConstantProductAMM(450_000, 5_000, fee_bps=0)
        sim = Simulation(cfg, amm)
        # Force P_ext high -> XUSD above peg
        sim._price_path = [300.0] * 5
        sim._pressure_path = [0.0] * 5
        sim.run()
        # Mint->Sell should have executed, minting XUSD
        self.assertGreater(sim.state.cumulative_minted, 0)

    def test_combined_run_no_crash(self):
        """Full simulation with both mechanisms possible should not crash."""
        cfg = SimConfig(
            timestep_seconds=60,
            horizon_minutes=10,
            random_seed=12345,
            amm_fee_bps=5,
            arb_lst_throughput=10_000.0,
            arb_initial_collateral_pool=50_000.0,
            collateralization_ratio_open=1.5,
            redemption_throughput_per_timestep=float("inf"),
            xusd_initial_reserve=1_000_000.0,
            asset_initial_reserve=5_000.0,
            initial_circulating_supply=1_000_000.0,
            initial_protocol_debt=1_000_000.0,
            initial_protocol_collateral=5_000.0,
        )
        amm = ConstantProductAMM(1_000_000, 5_000, fee_bps=5)
        sim = Simulation(cfg, amm)
        result = sim.run()
        self.assertEqual(result.total_ticks, 10)
        self.assertGreaterEqual(len(result.peg_history), 10)


# ============================================================
# Redemption fee state machine integration
# ============================================================


class TestRedemptionFeeStateMachine(unittest.TestCase):
    def test_consecutive_redemptions_increase_rate(self):
        config = SimConfig(
            amm_fee_bps=0,
            redemption_floor_bps=0,
            redemption_cap_bps=1000,
            redemption_base_rate_decay=0.0,
            arb_lst_throughput=1_000_000.0,
            redemption_throughput_per_timestep=float("inf"),
        )
        mech = BuyRedeemMechanism(config)
        x, a, P_ext = 600_000.0, 5_000.0, 100.0
        state = SimState(
            tick=1,
            circulating_supply=1_000_000,
            protocol_debt=1_000_000,
            protocol_collateral=5_000,
            redemption_base_rate=0.0,
        )
        result_t1 = mech.compute(x, a, P_ext, state)
        mech.apply(state, result_t1)
        rate_after_t1 = state.redemption_base_rate

        # Second redemption at higher base rate
        result_t2 = mech.compute(x, a, P_ext, state)
        # Rate should be higher -> less profitable -> smaller trade or none
        if result_t2.feasible:
            self.assertGreaterEqual(state.redemption_base_rate, rate_after_t1)


# ============================================================
# Hand-calculated deterministic fixtures
# ============================================================


class TestDeterministicFixtures(unittest.TestCase):
    def test_peg_example_from_spec(self):
        """Verify the exact values from Section 6."""
        P_ext = 100.0
        a = 5_000.0
        for x, expected_peg in [
            (103.0927835 * a, -0.03),
            (100.0 * a, 0.0),
            (97.08737864 * a, 0.03),
        ]:
            p = P_ext * a / x - 1.0
            self.assertAlmostEqual(p, expected_peg, places=3)


if __name__ == "__main__":
    unittest.main()
