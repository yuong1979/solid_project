from dataclasses import dataclass, field
from typing import List

from .state import SimState


@dataclass
class MetricsResult:
    max_peg_deviation: float = 0.0
    min_peg_deviation: float = 0.0
    time_outside_half_pct: int = 0
    time_outside_one_pct: int = 0
    total_ticks: int = 0
    final_pool_price: float = 0.0
    final_peg: float = 0.0
    final_xusd_reserve: float = 0.0
    final_asset_reserve: float = 0.0
    peg_history: List[float] = field(default_factory=list)
    price_history: List[float] = field(default_factory=list)
    asset_price_history: List[float] = field(default_factory=list)
    xusd_volume: float = 0.0
    asset_volume: float = 0.0


def compute_metrics(state: SimState) -> MetricsResult:
    if not state.peg_history:
        return MetricsResult()
    peg = state.peg_history
    result = MetricsResult(
        max_peg_deviation=max(peg),
        min_peg_deviation=min(peg),
        time_outside_half_pct=sum(1 for p in peg if abs(p) > 0.005),
        time_outside_one_pct=sum(1 for p in peg if abs(p) > 0.01),
        total_ticks=len(peg),
        final_pool_price=state.pool_price_xusd_per_asset,
        final_peg=state.peg_deviation,
        final_xusd_reserve=state.xusd_reserve,
        final_asset_reserve=state.asset_reserve,
        peg_history=list(state.peg_history),
        price_history=list(state.price_history),
        asset_price_history=list(state.asset_price_history),
    )
    return result
