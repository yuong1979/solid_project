from dataclasses import dataclass, field
from typing import Optional


@dataclass
class AssetConfig:
    name: str = "JitoSOL"
    starting_usd_price: float = 200.0
    volatility: float = 0.02
    shock_probability: float = 0.01
    shock_magnitude: float = 0.10
    annual_drift: float = 0.0


@dataclass
class SimConfig:
    timestep_seconds: int = 60
    horizon_minutes: int = 360
    random_seed: Optional[int] = None
    asset: AssetConfig = field(default_factory=AssetConfig)
    amm_fee_bps: int = 0

    xusd_initial_reserve: float = 1_000_000.0
    asset_initial_reserve: float = 5_000.0

    def __post_init__(self):
        if self.timestep_seconds <= 0:
            raise ValueError("timestep_seconds must be positive")
        if self.horizon_minutes <= 0:
            raise ValueError("horizon_minutes must be positive")

    @property
    def total_ticks(self) -> int:
        return max(1, (self.horizon_minutes * 60) // self.timestep_seconds)

    @property
    def timestep_hours(self) -> float:
        return self.timestep_seconds / 3600.0
