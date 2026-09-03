# Project Checkpoint

## Goal

Build XUSD, a Liquity V2-style CDP stablecoin on Solana. Currently in architecture exploration and modeling, NOT implementation.

## Current Architecture

Accepted architecture is limited to the inherited Liquity V2 monetary core: overcollateralized Troves, liquidations, Stability Pools, user-selected rates, redemption, redemption ordering by rate, collateral branches.

Secondary-market liquidity is architecturally separated from the monetary core. Liquidity failure must degrade trading, not destroy CDP solvency.

See `docs/architecture.md`.

## Current Research Stage

Modeling the smallest plausible market architecture to determine HOW IT FAILS.

Baseline: Liquity V2 core + XUSD/JitoSOL AMM + existing redemption.

Experimental progression A-F is provisional modeling design, not accepted architecture. See `docs/modeling.md`.

## Important Decisions

- **KEEP (later):** Intent/JIT liquidity, batch/solver execution, Solana redemption engineering, Terra/UST above-peg research question. See `docs/decisions.md`.
- **TEST:** Moving PIL, directional/inventory-sensitive fees, Meteora native fees, cold-start, above-peg arbitrage. See `docs/decisions.md`.
- **REJECTED:** Permanent USDC dependence, POL as architecture, zero-interest borrowing, Terra backing, bridge dependencies. See `docs/decisions.md`.
- **OPEN:** Cold-start bootstrap, above-peg arbitrage mechanism, redemption subsidy utility. See `docs/decisions.md`.

## Current Bottleneck

Determining the minimum robust secondary-market architecture for XUSD/LST (likely XUSD/JitoSOL), where the fair relative price moves continuously because the LST is volatile in USD terms.

Wide passive liquidity may be capital-inefficient; active repositioning introduces oracle dependence, LVR, inventory management, and attack surface. The question is what the smallest viable solution is.

## Next Actions

1. Model baseline (AMM + existing redemption) — determine actual failure modes
2. Test moving PIL only against failures it can address
3. Evaluate Meteora native dynamic fees
4. Add custom directional/inventory-sensitive fees only if justified
5. Stress-test resulting peg behavior
6. Revisit POL only after market architecture is viable

## What NOT to do

- Do NOT write production Solana programs
- Do NOT select exact percentages, fee curves, oracle windows, or liquidity-bin widths
- Do NOT add mechanisms without a demonstrated failure justifying them
- Do NOT use `/workspace/cdp-stablecoin-protocol/` as a source
- Do NOT treat TEST items as accepted architecture
- Do NOT reintroduce REJECT items unless explicitly reopened
- The Stage A modeling scaffold under `models/stage_a/` exists, but consequential Stage A economic behavior (within-timestep ordering, redemption, borrowing, arbitrage) is still intentionally NOT implemented