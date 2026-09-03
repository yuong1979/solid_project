from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class SimState:
    tick: int = 0
    time_elapsed_seconds: float = 0.0
    xusd_reserve: float = 0.0
    asset_reserve: float = 0.0
    xusd_price: float = 1.0
    asset_price: float = 1.0
    peg_deviation: float = 0.0
    pool_price_xusd_per_asset: float = 0.0
    seed_used: Optional[int] = None

    price_history: List[float] = field(default_factory=list)
    peg_history: List[float] = field(default_factory=list)
    asset_price_history: List[float] = field(default_factory=list)
