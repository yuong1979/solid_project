# Modeling

## Objectives

Determine the minimum robust secondary-market architecture for XUSD/LST trading (likely XUSD/JitoSOL) given that the relative price moves continuously because the LST is volatile in USD terms.

Stop broad mechanism brainstorming. First model the smallest plausible architecture and determine HOW IT FAILS. Add mechanisms only when a demonstrated failure justifies them.

## Baseline Candidate

Liquity V2 monetary core + XUSD/JitoSOL AMM + existing redemption mechanism.

Do NOT assume moving PIL, custom directional fees, inventory-sensitive fees, or POL are required in the baseline.

## Experimental Progression

The following is provisional modeling design, NOT accepted architecture. Each stage is tested only if earlier stages reveal a specific failure requiring it:

| Stage | Variant |
|---|---|
| A | AMM + existing Liquity redemption |
| B | A + moving/oracle-centered PIL incentives |
| C | B + applicable native Meteora dynamic-fee behavior |
| D | C + custom directional fees |
| E | C + inventory-sensitive fees |
| F | C + both custom directional and inventory-sensitive fees |

## Assumptions

- The experimental progression order is provisional and may change based on findings.
- The baseline (Stage A) does not require the additional mechanisms in later stages.
- XUSD/JitoSOL is the leading pair to investigate, but this is a research candidate, not accepted architecture.
- Meteora DLMM provides native dynamic fees that may reduce the need for custom machinery; this must be evaluated before building custom solutions.

## Conventions

- When a simulation uses randomness, the run must use and record an explicit random seed so the result can be reproduced.
- Modeling code lives under `models/stage_a/`. This is a modeling scaffold, not accepted protocol architecture.

## Modeling Framework (Stage A)

The Stage A framework under `models/stage_a/` provides the mechanical simulation infrastructure. Within-timestep economic ordering is not encoded — the clock drives state bookkeeping only, with placeholder components for redemption and borrowing.

**Modules:**
- `config.py` — `SimConfig` and `AssetConfig` dataclasses. Timestep (seconds) and horizon (minutes) are independently configurable. Counterasset is configurable via `AssetConfig`; JitoSOL is the default.
- `state.py` — `SimState` dataclass tracking tick, time, reserves, prices, peg deviation, seed.
- `amm.py` — `ConstantProductAMM`: `x * y = k` with simple configurable fee (basis points). Supports `swap_xusd_for_asset()` and `swap_asset_for_xusd()`. Fees retained in reserves increase k.
- `redemption.py` — `RedemptionMechanism` placeholder (no-op). Behavioral assumptions TBD.
- `borrowing.py` — `BorrowingMechanism` placeholder (no-op). Behavioral assumptions TBD.
- `shocks.py` — Exogenous LST price path and XUSD buy/sell pressure path generators, deterministic via seed.
- `simulation.py` — `Simulation` class: discrete-time clock, state progression, deterministic execution using no-op placeholders.
- `metrics.py` — `compute_metrics()`: max/min peg deviation, time outside thresholds, reserve states.
- `run_stage_a.py` — CLI entry point with configurable parameters.

**Framework conventions (not protocol rules):**
- Discrete time, configurable timestep and horizon.
- Deterministic via explicit seed; seed recorded in state.
- No behavioral assumptions for redemption, borrowing, arbitrage, or within-timestep ordering yet.
- No oracle, latency, or gas model yet.
- No LP entry/exit behavior yet.

**Contamination guard:** Do not use `/workspace/cdp-stablecoin-protocol/` as a source.

## Scenarios

Market movement:

- SOL/LST +10%, +25%, +50%
- SOL/LST -10%, -25%, -50%, -80%
- Sustained trends
- Flash crashes

XUSD pressure:

- XUSD sell waves
- XUSD buy waves
- Redemption waves

Liquidity:

- Different liquidity depths
- LP withdrawals
- One-sided inventory
- Different incentive budgets
- Different reward-zone widths
- Different LP repositioning frequencies

Infrastructure:

- Oracle latency
- Oracle staleness/failure
- Solana congestion
- LST/SOL depeg

Mechanisms:

- Native dynamic fees
- Moving PIL
- Directional fees
- Inventory-sensitive fees
- Combinations of the above

## Metrics

Candidate metrics (exact definitions may be refined during modeling):

- Maximum XUSD peg deviation
- Time outside ±0.5%
- Time outside ±1%
- Redemption volume
- Executable liquidity near peg
- Incentive expenditure
- LP P&L
- LVR / adverse-selection losses
- Repositioning frequency
- Inventory imbalance
- Protocol losses under oracle lag
- Peg recovery time

## Experiments

No experiments have been performed yet. The initial experiment will model Stage A (AMM + redemption) to identify baseline failure modes.

## Results

No simulation results yet.