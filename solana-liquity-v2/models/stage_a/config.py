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

    # AMM
    amm_fee_bps: int = 0

    # Initial reserves
    xusd_initial_reserve: float = 1_000_000.0
    asset_initial_reserve: float = 5_000.0

    # Protocol accounting
    initial_circulating_supply: float = 0.0
    initial_protocol_debt: float = 0.0
    initial_protocol_collateral: float = 0.0

    # Redemption fee (Liquity V2 inspired)
    # f_R = min(floor + base_rate, cap)
    redemption_floor_bps: int = 0  # floor component in basis points
    redemption_cap_bps: int = 0  # cap in basis points
    redemption_base_rate_decay: float = 0.0  # per-timestep decay factor (0=no decay)

    # Borrowing fee: f_B = effective upfront fraction
    # beta = 1 + f_B
    borrowing_fee_bps: int = 0

    # Interest rate and expected holding cost
    annual_interest_rate: float = 0.0  # r_A
    repayment_horizon_years: float = 0.0  # H

    # Buy->Redeem constraint
    arb_lst_throughput: float = 0.0  # per-timestep LST throughput

    # Mint->Sell constraint
    arb_initial_collateral_pool: float = 0.0
    collateralization_ratio_open: float = 0.0  # CR_open

    # Redemption capacity constraint
    redemption_throughput_per_timestep: float = float("inf")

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

    @property
    def f_A(self) -> float:
        return self.amm_fee_bps / 10000.0

    @property
    def gamma(self) -> float:
        return 1.0 - self.f_A

    @property
    def f_B(self) -> float:
        return self.borrowing_fee_bps / 10000.0

    @property
    def beta(self) -> float:
        return 1.0 + self.f_B

    @property
    def redemption_floor(self) -> float:
        return self.redemption_floor_bps / 10000.0

    @property
    def redemption_cap(self) -> float:
        return self.redemption_cap_bps / 10000.0
