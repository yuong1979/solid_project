from typing import Optional

from .config import SimConfig
from .state import SimState
from .amm import ConstantProductAMM
from .redemption import BuyRedeemMechanism
from .borrowing import MintSellMechanism
from .shocks import generate_price_path, generate_pressure_path
from .metrics import compute_metrics, MetricsResult


class Simulation:
    """Discrete-time simulation with frozen Stage A economic ordering.

    Per-timestep:
    1. External LST/USD price shock
    2. Exogenous XUSD order flow against CPMM
    3. Calculate post-flow implied XUSD/USD price and peg deviation
    4. If below peg -> evaluate Buy->Redeem (at most one)
    5. Else if above peg -> evaluate Mint->Sell (at most one)
    6. Commit S_{t+1}, record closing metrics
    """

    def __init__(
        self,
        config: SimConfig,
        amm: ConstantProductAMM,
    ):
        self.config = config
        self.amm = amm
        self.buy_redeem = BuyRedeemMechanism(config)
        self.mint_sell = MintSellMechanism(config)

        self.state = SimState(
            xusd_reserve=amm.xusd_reserve,
            asset_reserve=amm.asset_reserve,
            asset_price=config.asset.starting_usd_price,
            circulating_supply=config.initial_circulating_supply,
            protocol_debt=config.initial_protocol_debt,
            protocol_collateral=config.initial_protocol_collateral,
            arb_collateral_pool=config.arb_initial_collateral_pool,
            cumulative_minted=config.initial_circulating_supply,
            seed_used=config.random_seed,
        )
        self._price_path: list[float] = []
        self._pressure_path: list[float] = []

    def _generate_exogenous_paths(self):
        if self._price_path and self._pressure_path:
            return
        seed = self.config.random_seed
        asset_seed = seed + 1 if seed is not None else None
        pressure_seed = seed + 2 if seed is not None else None
        self._price_path = generate_price_path(
            self.config.asset,
            self.config.total_ticks,
            self.config.timestep_hours,
            seed=asset_seed,
        )
        self._pressure_path = generate_pressure_path(
            self.config.total_ticks,
            seed=pressure_seed,
        )

    def _sync_state_from_amm(self):
        self.state.xusd_reserve = self.amm.xusd_reserve
        self.state.asset_reserve = self.amm.asset_reserve

    def _record_prices(self):
        x = self.state.xusd_reserve
        a = self.state.asset_reserve
        P_ext = self.state.asset_price
        if x > 0 and a > 0 and P_ext > 0:
            p_lst_xusd = x / a
            p_xusd_usd = P_ext * a / x
            peg = p_xusd_usd - 1.0
        else:
            p_lst_xusd = 0.0
            p_xusd_usd = 0.0
            peg = 0.0
        self.state.pool_price_xusd_per_asset = p_lst_xusd
        self.state.xusd_price = p_xusd_usd
        self.state.peg_deviation = peg
        self.state.price_history.append(p_lst_xusd)
        self.state.peg_history.append(peg)
        self.state.asset_price_history.append(P_ext)

    def run(self) -> MetricsResult:
        self._generate_exogenous_paths()
        for t in range(self.config.total_ticks):
            self._step(t)
        return compute_metrics(self.state)

    def _step(self, tick: int):
        self.state.tick = tick
        self.state.time_elapsed_seconds = tick * self.config.timestep_seconds

        # 1. External LST/USD price shock
        self.state.asset_price = self._price_path[tick]
        P_ext = self.state.asset_price

        # 2. Exogenous XUSD order flow against CPMM
        pressure = self._pressure_path[tick]
        if pressure > 0:
            pos = abs(pressure)
            pool_p = self.amm.pool_price()
            if pool_p > 0 and pos > 0:
                lst_needed = pos / pool_p
                self.amm.swap_asset_for_xusd(lst_needed)
        elif pressure < 0:
            neg = abs(pressure)
            if neg > 0:
                self.amm.swap_xusd_for_asset(neg)

        self._sync_state_from_amm()

        x = self.state.xusd_reserve
        a = self.state.asset_reserve
        if x <= 0 or a <= 0:
            self._record_prices()
            return

        p_xusd_usd = P_ext * a / x

        # 4/5. At most ONE native mechanism per timestep
        if p_xusd_usd < 1.0:
            self._try_buy_redeem(x, a, P_ext)
        elif p_xusd_usd > 1.0:
            self._try_mint_sell(x, a, P_ext)

        # 6. Commit S_{t+1} — record closing metrics
        self._record_prices()

    def _try_buy_redeem(self, x: float, a: float, P_ext: float):
        result = self.buy_redeem.compute(x, a, P_ext, self.state)
        if not result.feasible:
            return
        lst_in = result.lst_supplied
        if lst_in <= 0:
            return
        self.amm.swap_asset_for_xusd(lst_in)
        self._sync_state_from_amm()
        self.buy_redeem.apply(self.state, result)

    def _try_mint_sell(self, x: float, a: float, P_ext: float):
        result = self.mint_sell.compute(x, a, P_ext, self.state)
        if not result.feasible:
            return
        xusd_in = result.xusd_sold
        if xusd_in <= 0:
            return
        self.amm.swap_xusd_for_asset(xusd_in)
        self._sync_state_from_amm()
        self.mint_sell.apply(self.state, result)
