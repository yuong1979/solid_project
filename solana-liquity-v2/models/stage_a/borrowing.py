import math
from dataclasses import dataclass

from .config import SimConfig
from .state import SimState


@dataclass
class MintSellResult:
    xusd_sold: float = 0.0
    lst_received: float = 0.0
    debt_created: float = 0.0
    collateral_locked: float = 0.0
    borrowing_fee_rate: float = 0.0
    feasible: bool = False


class MintSellMechanism:
    """Mint->Sell: post collateral, open Liquity debt, mint XUSD, sell into CPMM.

    Debt remains outstanding — this is NOT a closed arbitrage loop.
    """

    def __init__(self, config: SimConfig):
        self.config = config

    def holding_cost_multiplier(self) -> float:
        """h(H) = beta * (1 + r_A * H)"""
        return self.config.beta * (
            1.0 + self.config.annual_interest_rate * self.config.repayment_horizon_years
        )

    def compute(
        self,
        x: float,
        a: float,
        P_ext: float,
        state: SimState,
    ) -> MintSellResult:
        gamma = self.config.gamma
        h = self.holding_cost_multiplier()

        # Activation: P_XUSD_USD > [h(H)/gamma] * P_peg
        p_xusd_usd = P_ext * a / x
        activation_threshold = h / gamma

        if p_xusd_usd <= activation_threshold:
            return MintSellResult()

        # Unconstrained optimum
        # m_star = [sqrt(P_ext * a * gamma * x / (h * P_peg)) - x] / gamma
        sqrt_arg = P_ext * a * gamma * x / h  # P_peg = 1
        if sqrt_arg <= 0:
            return MintSellResult()
        m_star = (math.sqrt(sqrt_arg) - x) / gamma
        if m_star <= 0:
            return MintSellResult()

        # Collateral constraint
        # c(m) = CR_open * beta * m * P_peg / P_ext
        # m_collateral = arb_collateral_pool * P_ext / (CR_open * beta * P_peg)
        CR_open = self.config.collateralization_ratio_open
        if CR_open <= 0:
            return MintSellResult()

        m_collateral = state.arb_collateral_pool * P_ext / (CR_open * self.config.beta)

        # Protocol headroom constraint (aggregate TCR/CCR)
        m_protocol = float("inf")

        # Final constrained optimum
        m_exec = min(m_star, m_collateral, m_protocol)
        if m_exec <= 0:
            return MintSellResult()

        # AMM LST output for m_exec XUSD input
        # z(m) = a * gamma * m / (x + gamma * m)
        z = a * gamma * m_exec / (x + gamma * m_exec)
        if z <= 0 or z >= a:
            return MintSellResult()

        # Debt created: beta * m
        debt_created = self.config.beta * m_exec

        # Collateral locked: CR_open * beta * m * P_peg / P_ext
        collateral_locked = CR_open * debt_created / P_ext

        if collateral_locked <= 0:
            return MintSellResult()

        return MintSellResult(
            xusd_sold=m_exec,
            lst_received=z,
            debt_created=debt_created,
            collateral_locked=collateral_locked,
            borrowing_fee_rate=self.config.f_B,
            feasible=True,
        )

    def apply(self, state: SimState, result: MintSellResult):
        if not result.feasible or result.xusd_sold <= 0:
            return

        m = result.xusd_sold

        # AMM reserves are updated by the simulation via actual swap calls
        # State reserves are synced from AMM after the swap

        # Circulating XUSD increases by m
        state.circulating_supply += m
        state.cumulative_minted += m

        # Protocol debt increases by beta * m
        state.protocol_debt += result.debt_created

        # Protocol collateral increases by locked amount
        state.protocol_collateral += result.collateral_locked

        # Arbitrageur free collateral decreases by locked amount
        state.arb_collateral_pool -= result.collateral_locked
