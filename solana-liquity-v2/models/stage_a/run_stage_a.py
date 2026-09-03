import argparse
import random

from .config import SimConfig, AssetConfig
from .amm import ConstantProductAMM
from .simulation import Simulation


def main():
    parser = argparse.ArgumentParser(description="Run Stage A XUSD simulation")
    parser.add_argument(
        "--timestep", type=int, default=60, help="timestep in seconds (default: 60)"
    )
    parser.add_argument(
        "--horizon",
        type=int,
        default=360,
        help="horizon in minutes (default: 360)",
    )
    parser.add_argument(
        "--seed", type=int, default=None, help="random seed (default: random)"
    )
    parser.add_argument(
        "--asset", type=str, default="JitoSOL", help="counterasset name"
    )
    parser.add_argument(
        "--asset-price",
        type=float,
        default=200.0,
        help="starting asset USD price",
    )
    parser.add_argument(
        "--fee-bps",
        type=int,
        default=0,
        help="AMM fee in basis points (default: 0)",
    )
    parser.add_argument(
        "--xusd-reserve",
        type=float,
        default=1_000_000.0,
        help="initial XUSD reserve",
    )
    parser.add_argument(
        "--asset-reserve",
        type=float,
        default=5_000.0,
        help="initial asset reserve",
    )

    args = parser.parse_args()

    if args.seed is None:
        args.seed = random.randint(0, 2**31 - 1)

    config = SimConfig(
        timestep_seconds=args.timestep,
        horizon_minutes=args.horizon,
        random_seed=args.seed,
        asset=AssetConfig(
            name=args.asset,
            starting_usd_price=args.asset_price,
        ),
        amm_fee_bps=args.fee_bps,
        xusd_initial_reserve=args.xusd_reserve,
        asset_initial_reserve=args.asset_reserve,
    )

    amm = ConstantProductAMM(
        config.xusd_initial_reserve,
        config.asset_initial_reserve,
        fee_bps=config.amm_fee_bps,
    )

    sim = Simulation(config, amm)
    result = sim.run()

    print(f"Config: {config.asset.name} @ ${config.asset.starting_usd_price}")
    print(f"Timestep: {config.timestep_seconds}s, Horizon: {config.horizon_minutes}m")
    print(f"Total ticks: {config.total_ticks}, Seed: {config.random_seed}")
    print(f"AMM fee: {config.amm_fee_bps} bps")
    print()
    print(f"Max peg deviation: {result.max_peg_deviation:.6f}")
    print(f"Min peg deviation: {result.min_peg_deviation:.6f}")
    print(f"Time outside +-0.5%: {result.time_outside_half_pct} ticks")
    print(f"Time outside +-1%:  {result.time_outside_one_pct} ticks")
    print(f"Final XUSD reserve: {result.final_xusd_reserve:.2f}")
    print(f"Final asset reserve: {result.final_asset_reserve:.4f}")


if __name__ == "__main__":
    main()
