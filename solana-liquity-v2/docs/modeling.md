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

The Stage A framework under `models/stage_a/` now implements the frozen Stage A economic specification:

- **Price orientation fixed:** `P_XUSD_USD = P_ext * a / x` with `peg_deviation = P_XUSD_USD - 1`. The prior inverted orientation (`(x/a)/P_ext - 1`) has been corrected.
- **Within-timestep ordering encoded:** Frozen timestep sequence specified in section 27 of the Stage A specification: price shock → exogenous order flow → post-flow pricing → at most ONE native mechanism (below-peg Buy→Redeem or above-peg Mint→Sell) → commit state + record metrics.
- **No recursive clearing:** Residual peg deviation survives across timesteps.
- **No forced peg closure:** Mechanisms act through constrained optimization only.

**Modules:**
- `config.py` — `SimConfig` and `AssetConfig` dataclasses. All Stage A economic parameters configurable (AMM fee, redemption fee floor/cap/decay, borrowing fee, annual interest rate, repayment horizon, arb LST throughput, arb initial collateral pool, collateralization ratio, redemption throughput).
- `state.py` — `SimState` with full accounting: supply, debt, collateral, arb pool, cumulative minted/burned, redemption base rate, derived `xusd_outside_amm`.
- `amm.py` — `ConstantProductAMM`: `x * a = k` with configurable fee. Fees accumulate in reserves (k increases). No change from prior scaffold.
- `redemption.py` — `BuyRedeemMechanism`: below-peg composite arbitrage (buy XUSD → redeem through Liquity). Implements constrained optimum (`q_star`, throughput, redemption capacity), redemption fee state (base rate decay, volume-based increase, floor/cap).
- `borrowing.py` — `MintSellMechanism`: above-peg composite arbitrage (post collateral → mint XUSD → sell into AMM). Implements constrained optimum (`m_star`, collateral stock, protocol headroom), borrowing fee (`beta = 1 + f_B`), holding cost (`h(H) = beta * (1 + r_A * H)`). Debt persists — no same-timestep repayment.
- `shocks.py` — Exogenous LST price path and XUSD buy/sell pressure path generators, deterministic via seed. Unchanged.
- `simulation.py` — `Simulation` class implementing the frozen Stage A economic timestep ordering.
- `metrics.py` — `compute_metrics()`: max/min peg deviation, time outside thresholds, reserve states. Unchanged but peg deviation orientation corrected.
- `run_stage_a.py` — CLI entry point. Unchanged.

**Framework conventions (not protocol rules):**
- Discrete time, configurable timestep and horizon.
- Deterministic via explicit seed; seed recorded in state.
- Behavioral assumptions encoded for Buy→Redeem and Mint→Sell based on the frozen Stage A mathematical specification.
- No oracle, latency, or gas model yet.
- No LP entry/exit behavior yet.
- Interest rate distribution / Stability Pool yield flows not implemented (tracked separately if applicable).
- Borrowing fees and interest create supply/debt divergence — both tracked explicitly.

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