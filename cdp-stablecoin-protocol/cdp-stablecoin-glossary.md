# CDP Stablecoin — Glossary & Naming Conventions

Single source of truth for the English terms and symbols used across `cdp-stablecoin-spec-v2.md`, `cdp-stablecoin-overview.md`, and the simulator reference files. One canonical term per concept.

---

## Core entities

| Term | Meaning |
|---|---|
| **Stablecoin** | The native $1.00 CDP stablecoin minted by locking pINF. |
| **INF** | Sanctum's unified Solana LST basket (the base collateral asset). Productive: earns staking yield. |
| **pINF** | The walled-garden bonding-curve wrapper around INF. Mints from raw INF; burns back to raw INF. |
| **CDP vault** | A borrower's isolated debt position — pINF locked as collateral, stablecoin minted against it. |
| **Sovereign Yield Router (SYR)** | The protocol's central allocation brain. Exists only as logic: reads the Protocol Treasury each Crank and directs revenue across the four pools; holds no capital itself. |
| **Protocol Treasury** | The capital-holding account that consolidates all protocol revenue (staking yield, curve swap fees, recycled vault interest, 50% PSM entry fees, automation premium excess). Physically holds earnings until the SYR distributes each Crank. The Automation Premium Operating Buffer is a ring-fenced sub-account within it. |
| **Stability Pool** | One of the four pools. The Tier 2 liquidation backstop. Holds native stablecoins, clears bad vault debt. |
| **PSM Reserve** | The pool that backs stablecoins minted through the upper-peg Direct Minting Window (> $1.00 defense). |
| **Redemption Reserve** | The pool that pays redemptions (< $1.00 lower-peg Tier 1 defense). |
| **Borrower Overflow** | The reward pool that erodes borrower debt. Only active in peacetime. |

## Actors / roles

| Term | Meaning |
|---|---|
| **Borrower** | Someone who locks pINF (via INF) in a CDP vault and mints stablecoins as a loan. Confined to the user class; not a liquidator. |
| **Liquidator** | Anyone holding native stablecoins in the Stability Pool to earn income (outside liquidity providers, or borrowers depositing borrowed stablecoins for extra yield). Previously "staker." |
| **Arbitrageur** | An external trader who acts only when open-market price deviates enough to cover gas + fees + slippage (upper-peg Direct Minting Window; lower-peg redemptions). |
| **Liquidator income** | The return a liquidator earns from the Stability Pool: swap-fee revenue share + liquidation margin. |

## Key mechanics / incomes (don't conflate)

| Term | Meaning |
|---|---|
| **Staking yield** | The Solana staking yield INF itself earns. The "bear-market floor revenue." Not a liquidator income. |
| **Swap-fee revenue** | The protocol's inbox revenue from bonding-curve entry/exit fees (~0.3%). Flows into the Protocol Treasury; a pro-rata share can be distributed to liquidators (see "Liquidator income"). |
| **Liquidation proceeds** | Seized pINF the Stability Pool itself acquires at an 8% discount. Grows the pool's own capital stock, not a liquidator payout. |
| **Liquidation margin** | The spread liquidators realize when seized pINF (taken at 8% discount) is sold/receives at market price. A liquidator income. |
| **Automation Premium (buffer spread)** | The `+spread` markup over market, swept for optimization, that funds the hourly crank AND acts as the crisis buffer — topping up swap-fee + staking revenue during rapid pool-drawdowns. Idle buffer overflows back to borrowers. Distinct from the curve premium. |
| **Curve premium / discount** | pINF's mint/burn price spread above / below raw INF on Jupiter. |

## Allocation states

| Term | Meaning |
|---|---|
| **Peacetime** (Path A) | All four pools at/above their ceilings. Borrower Overflow receives 100% of the surplus revenue — the self-paying loop at peak capacity. Other pools receive funding while under-ceiling. |
| **Triage** (Path B) | Any pool below ceiling. Borrower Overflow frozen; revenue splits pro-rata across the endangered defensive pools. |

## Symbols

| Symbol | Meaning |
|---|---|
| `D_G` | Global Protocol Debt (total vault minted stablecoin). |
| `D_non-PSM` | Circulating stablecoin debt minted through normal CDP vaults (excludes PSM-minted). |
| `R_psm` | PSM Solvency Ratio = `P_INF × Q_psm / S_psm`. |
| `C_psm` | PSM Reserve ceiling = `S_psm` (100% backing). |
| `C_red` | Redemption Reserve ceiling = `D_non-PSM × K_red`. |
| `C_sp` | Stability Pool ceiling = `D_G × K_sp`. |
| `K_red` | Redemption Risk Coefficient (historical bank-run redemption fraction). |
| `K_sp` | Liquidation Risk Coefficient (historical SOL-drawdown loan-book fraction). |
| `S_ratio` | Stability Pool liquidity / Global vault debt. |
| `RHS` | Risk Health Score = `max(0, 1 − VaultLTV / MaxLTVCeiling)`. |
| `LW` | Loyalty Weight = duration-locked counter of Solana slots the vault has stayed open. |
| `W_Total` | Total Crisis Weight = `D_psm + D_sp + D_red`. |
| `I_G` | Global Reward Index (lazy distribution ledger). |
| `P_INF` | INF price used in `R_psm` calculation. |
| `Q_psm` | Quantity of pINF held in the PSM Reserve. |
| `S_psm` | Stablecoin supply minted through the PSM (upper-peg Direct Minting Window). |
| `D_psm` | PSM Reserve deficit weight = `max(0, 1 − R_psm)^α_psm`. |
| `D_sp` | Stability Pool deficit weight = `max(0, (K_sp − S_ratio) / K_sp)^α_sp`. |
| `D_red` | Redemption Reserve deficit weight = `max(0, (C_red − RedemptionReserve) / C_red)^α_red`. |

## Key simulator metrics (summary row)

| Metric | Business meaning |
|---|---|
| `w_total` | System stress level at a single step. Sum of all three pool deficit weights (D_psm + D_sp + D_red). The higher this number, the more pools are endangered. When w_total = 0, the protocol is in peacetime. |
| `max_w_total` | The worst system stress recorded over the full simulation run. A single number that captures the peak danger point. Lower is safer. |
| `final_w_total` | System stress at the last step of the run. Shows whether the protocol heals by the end. A value of 0 means fully healed; above 0 means still in triage. |
| `hours_in_triage` | Number of hours the protocol spent in triage (w_total > 0). If this equals total_steps, the protocol never fully healed within the simulation horizon. |
| `insolvent` | True failure flag (1 = insolvent, 0 = solvent). When 1, at least one pool ran out of funds entirely. The hardest failure metric — everything else is recoverable. |
| `net_effective_rate` | What borrowers effectively pay as an interest rate, after accounting for overflow rebates. A gross rate minus any surplus returned to borrowers during peacetime. Lower is better for borrowers. |
| `ltv_drift_proxy` | Proxy for borrower loan-to-value ratio drift under stress. Combines the gross borrowing rate with the peak stress. Higher values signal more borrower strain. |
| `borrower_overflow_total` | Total surplus revenue returned to borrowers over the full run. Revenue that was not needed by the defense pools flows back here. Higher values mean borrowers get more rebate. |
| `circuit_breaker_ever_active` | Whether the circuit breaker was tripped at any point (w_total > 0.80 threshold). 1 = tripped, 0 = never tripped. |
| `revenue_staking` (R1) | Bear-market floor revenue from the Solana staking yield on INF. Calculated as vault_debt × staking_apy ÷ hours_per_year. Always on. |
| `revenue_swap` (R2) | Revenue from the bond curve's entry/exit swap fees. Calculated as hourly swap volume × entry_exit_fee_pct (0.3%). Depends on how much people trade pINF. Under `freeze` scenario, volume collapses. |
| `revenue_interest` (R3) | Recycled vault interest — what borrowers pay to service loans. Calculated as vault_debt × (market_rate + spread) ÷ hours_per_year. The larger of the three revenue lines during normal conditions. |