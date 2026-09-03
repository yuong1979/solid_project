import random
from typing import List, Optional

from .config import AssetConfig


def generate_price_path(
    config: AssetConfig,
    total_ticks: int,
    timestep_hours: float,
    seed: Optional[int] = None,
) -> List[float]:
    if seed is not None:
        random.seed(seed)
    price = config.starting_usd_price
    prices = [price]
    for _ in range(total_ticks - 1):
        if random.random() < config.shock_probability:
            direction = 1 if random.random() < 0.5 else -1
            price *= 1.0 + direction * config.shock_magnitude
        else:
            drift_step = config.annual_drift * timestep_hours / 8760.0
            noise = random.gauss(0, config.volatility * (timestep_hours**0.5))
            price *= 1.0 + drift_step + noise
            price = max(price, 0.01)
        prices.append(price)
    return prices


def generate_pressure_path(
    total_ticks: int,
    base_volume: float = 100_000.0,
    buy_bias: float = 0.5,
    seed: Optional[int] = None,
) -> List[float]:
    if seed is not None:
        random.seed(seed)
    path = []
    for _ in range(total_ticks):
        direction = 1.0 if random.random() < buy_bias else -1.0
        path.append(direction * base_volume * random.uniform(0.0, 1.0))
    return path
