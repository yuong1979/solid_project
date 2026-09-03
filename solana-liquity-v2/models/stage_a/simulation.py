from typing import Optional

from .config import SimConfig
from .state import SimState
from .amm import ConstantProductAMM
from .redemption import RedemptionMechanism
from .borrowing import BorrowingMechanism
from .shocks import generate_price_path, generate_pressure_path
from .metrics import compute_metrics, MetricsResult


class Simulation:
    """Discrete-time simulation clock and state progression.

    This provides the mechanical framework: timestep/horizon execution,
    deterministic state updates, and placeholder economic components.

    The within-timestep ordering of shocks, swaps, redemption, borrowing,
    and metric recording is NOT encoded here. Actual economic ordering
    will be specified in a later modeling-design step.
    """

    def __init__(
        self,
        config: SimConfig,
        amm: ConstantProductAMM,
        redemption: Optional[RedemptionMechanism] = None,
        borrowing: Optional[BorrowingMechanism] = None,
    ):
        self.config = config
        self.amm = amm
        self.redemption = redemption or RedemptionMechanism()
        self.borrowing = borrowing or BorrowingMechanism()
        self.state = SimState(
            xusd_reserve=amm.xusd_reserve,
            asset_reserve=amm.asset_reserve,
            asset_price=config.asset.starting_usd_price,
            seed_used=config.random_seed,
        )
        self._price_path: list[float] = []
        self._pressure_path: list[float] = []

    def _generate_exogenous_paths(self):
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

    def run(self) -> MetricsResult:
        self._generate_exogenous_paths()
        for t in range(self.config.total_ticks):
            self._step(t)
        return compute_metrics(self.state)

    def _step(self, tick: int):
        """Execute one tick — currently only updates state bookkeeping.

        Later modeling will define the economic ordering here:
        shocks → arbitrage → AMM repricing → redemption → borrowing → metrics.
        """
        self.state.tick = tick
        self.state.time_elapsed_seconds = tick * self.config.timestep_seconds
        self.state.asset_price = self._price_path[tick]
        self.state.xusd_reserve = self.amm.xusd_reserve
        self.state.asset_reserve = self.amm.asset_reserve
        self.state.pool_price_xusd_per_asset = (
            self.amm.pool_price() if self.amm.asset_reserve > 0 else 0.0
        )
        peg = 0.0
        if self.state.asset_price > 0:
            peg = self.state.pool_price_xusd_per_asset / self.state.asset_price - 1.0
        self.state.peg_deviation = peg
        self.state.price_history.append(self.state.pool_price_xusd_per_asset)
        self.state.peg_history.append(peg)
        self.state.asset_price_history.append(self.state.asset_price)
