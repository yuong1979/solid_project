from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class SimState:
    tick: int = 0
    time_elapsed_seconds: float = 0.0

    # AMM reserves
    xusd_reserve: float = 0.0
    asset_reserve: float = 0.0

    # External LST/USD price
    asset_price: float = 1.0

    # Derived price state (updated after each timestep)
    # P_LST_XUSD = xusd_reserve / asset_reserve  (XUSD per LST)
    pool_price_xusd_per_asset: float = 0.0
    # P_XUSD_USD = asset_price * asset_reserve / xusd_reserve
    xusd_price: float = 1.0
    peg_deviation: float = 0.0

    # Supply accounting
    circulating_supply: float = 0.0
    cumulative_minted: float = 0.0
    cumulative_burned: float = 0.0

    # Protocol debt/collateral
    protocol_debt: float = 0.0
    protocol_collateral: float = 0.0

    # Arbitrageur state
    arb_collateral_pool: float = 0.0

    # Redemption base-rate state
    redemption_base_rate: float = 0.0
    last_redemption_tick: int = 0

    seed_used: Optional[int] = None

    # Histories
    price_history: List[float] = field(default_factory=list)
    peg_history: List[float] = field(default_factory=list)
    asset_price_history: List[float] = field(default_factory=list)

    @property
    def xusd_outside_amm(self) -> float:
        return self.circulating_supply - self.xusd_reserve
