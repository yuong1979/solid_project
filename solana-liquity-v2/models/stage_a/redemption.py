import math
from dataclasses import dataclass

from .config import SimConfig
from .state import SimState


@dataclass
class BuyRedeemResult:
    lst_supplied: float = 0.0
    xusd_bought: float = 0.0
    xusd_redeemed: float = 0.0
    redemption_fee_rate: float = 0.0
    redemption_fee_collateral: float = 0.0
    net_collateral_received: float = 0.0
    gross_collateral_released: float = 0.0
    feasible: bool = False


class BuyRedeemMechanism:
    """Buy->Redeem: buy XUSD from CPMM, then redeem through Liquity.

    This is ONE composite mechanism — not two independent actions.
    """

    def __init__(self, config: SimConfig):
        self.config = config

    def redemption_fee_rate(self, state: SimState) -> float:
        floor = self.config.redemption_floor
        cap = self.config.redemption_cap
        return min(floor + state.redemption_base_rate, cap)

    def decay_base_rate(self, state: SimState) -> float:
        """Apply time decay to redemption base rate."""
        if self.config.redemption_base_rate_decay <= 0.0:
            return state.redemption_base_rate
        ticks_elapsed = state.tick - state.last_redemption_tick
        if ticks_elapsed <= 0:
            return state.redemption_base_rate
        return (
            state.redemption_base_rate
            * (1.0 - self.config.redemption_base_rate_decay) ** ticks_elapsed
        )

    def increase_base_rate(self, state: SimState, burned: float) -> float:
        """Increase base rate proportionally to redemption volume."""
        if burned <= 0:
            return state.redemption_base_rate
        if state.circulating_supply <= 0:
            return state.redemption_base_rate
        # Rate increase proportional to fraction of supply redeemed
        fraction = burned / state.circulating_supply
        return state.redemption_base_rate + fraction

    def compute(
        self,
        x: float,
        a: float,
        P_ext: float,
        state: SimState,
    ) -> BuyRedeemResult:
        gamma = self.config.gamma

        # Decay base rate first (time passes before action)
        current_base = self.decay_base_rate(state)
        f_R = min(
            self.config.redemption_floor + current_base, self.config.redemption_cap
        )
        rho = (1.0 - f_R) / P_ext  # P_peg = 1

        # Activation condition: P_XUSD_USD < gamma * (1 - f_R) * P_peg
        p_xusd_usd = P_ext * a / x
        activation_threshold = gamma * (1.0 - f_R)

        if p_xusd_usd >= activation_threshold:
            return BuyRedeemResult()

        # Unconstrained optimum
        # q_star = [sqrt(rho * x * gamma * a) - a] / gamma
        sqrt_arg = rho * x * gamma * a
        if sqrt_arg <= 0:
            return BuyRedeemResult()
        q_star = (math.sqrt(sqrt_arg) - a) / gamma
        if q_star <= 0:
            return BuyRedeemResult()

        # Arb throughput constraint
        arb_lst = self.config.arb_lst_throughput

        # Redemption capacity constraint
        D_eligible = state.protocol_debt
        R_max = min(D_eligible, self.config.redemption_throughput_per_timestep)

        q_redemption = float("inf")
        if R_max > 0 and R_max < x:
            # q_redemption = R_max * a / [gamma * (x - R_max)]
            q_redemption = R_max * a / (gamma * (x - R_max))
        elif R_max <= 0:
            q_redemption = 0.0

        # Final constrained optimum
        q_exec = min(q_star, arb_lst, q_redemption)
        if q_exec <= 0:
            return BuyRedeemResult()

        # XUSD output from AMM for q_exec LST input
        # y(q) = x * gamma * q / (a + gamma * q)
        y = x * gamma * q_exec / (a + gamma * q_exec)

        if y <= 0 or y >= x:
            return BuyRedeemResult()

        # Redemption fee
        f_R_exec = min(
            self.config.redemption_floor + current_base, self.config.redemption_cap
        )

        # Net LST from redemption: (1 - f_R) * (P_peg / P_ext) * y
        net_collateral = (1.0 - f_R_exec) * y / P_ext
        gross_collateral = y / P_ext  # gross collateral released for y XUSD
        fee_collateral = gross_collateral - net_collateral

        if net_collateral <= 0:
            return BuyRedeemResult()

        return BuyRedeemResult(
            lst_supplied=q_exec,
            xusd_bought=y,
            xusd_redeemed=y,
            redemption_fee_rate=f_R_exec,
            redemption_fee_collateral=fee_collateral,
            net_collateral_received=net_collateral,
            gross_collateral_released=gross_collateral,
            feasible=True,
        )

    def apply(self, state: SimState, result: BuyRedeemResult):
        if not result.feasible or result.xusd_redeemed <= 0:
            return

        y = result.xusd_redeemed

        # Decay base rate first
        state.redemption_base_rate = self.decay_base_rate(state)

        # AMM reserves are updated by the simulation via actual swap calls
        # State reserves are synced from AMM after the swap

        # Circulating XUSD decreases by redeemed amount
        state.circulating_supply -= y
        state.cumulative_burned += y

        # Protocol debt decreases by redeemed amount
        state.protocol_debt -= y

        # Protocol collateral decreases by gross collateral released
        state.protocol_collateral -= result.gross_collateral_released

        # Redemption fee collateral stays with protocol (not destroyed)
        # net_collateral_received goes to the redeemer (not tracked in protocol)

        # Increase base rate based on volume
        state.redemption_base_rate = self.increase_base_rate(state, y)
        state.last_redemption_tick = state.tick
