# CDP Stablecoin — Glossary & Naming Conventions

Single source of truth for the English terms and symbols used across `cdp-stablecoin-spec-v3.md`, `cdp-stablecoin-overview.md`, and the simulator reference files. One canonical term per concept.

---

## Core entities

| Term | Meaning |
|---|---|
| **Stablecoin** | The native $1.00 CDP stablecoin minted by locking pINF. |
| **INF** | Sanctum's unified Solana LST basket (the base collateral asset). Productive: earns staking yield. |
| **pINF** | The walled-garden bonding-curve wrapper around INF. Mints from raw INF; burns back to raw INF. |
| **CDP vault** | A borrower's isolated debt position — pINF locked as collateral, stablecoin minted against it. |
| **Sovereign Yield Router (SYR)** | The protocol's central allocation brain. Exists only as logic: reads the Protocol Treasury each Crank and directs revenue across the four pools; holds no capital itself. |
| **Protocol Treasury** | The capital-holding account that consolidates all protocol revenue (staking yield, curve swap fees, maintenance stream, 50% PSM entry fees) **plus the one-time mint-fee deposits**. **Holds native, yield-bearing LSTs** and a strategic over-provisioning buffer. Physically holds earnings until the SYR distributes each Crank. The Automation Premium Operating Buffer is a ring-fenced sub-account within it. |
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
| **Automation Premium** | The +1.50% markup that funds the hourly crank / operating costs. No longer a defense stock (that role moved to the one-time mint fee). Excess overflows back to borrowers. Distinct from the curve premium. |
| **One-time mint fee** | The EVT-sized upfront fee charged at loan origination (`mint_fee_pct × minted_amount`). Instantly pre-stocks the Treasury LST shield; a **refundable deposit**, consumed only by real distress (§6.6). |
| **Maintenance stream** | The thin ongoing flow (`debt × maintenance_rate_pct` = 0.1% annualized) covering long/forever-loan operating costs. Not a defense stock. |
| **Distress refund window** | The 14-day (336 h) window over which the mint-fee deposit is consumed during distressed hours; loans under no distress recover the full deposit (§6.6). |
| **Curve premium / discount** | pINF's mint/burn price spread above / below raw INF on Jupiter. |
| **Treasury over-provisioning buffer** | The strategic LST reserve the Treasury holds, targeted at `vault_debt × treasury_buffer_multiplier` (v1 candidate 3x). Overflow to borrowers is gated on the buffer being full. Survives a ~66% LST drawdown. See §4.1. |
| **Release window** | The window over which accrued Borrower Overflow is metered into the reward ledger — 3 days (72 h) in peacetime; a literal freeze (0 release) during triage (`W_Total > 0`). See Two-Tiered Static Floor (§6.5). |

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
| `maturity_factor` | Overflow distribution weight = `clamp(hours_active / 336, 0, 1)` — scales 0% (day 1) → 100% (day 14). Dollar-Days of Debt metric. |
| `RHS` | Risk Health Score — **dropped** in v1 (§6.3); replaced by `maturity_factor`. Kept for historical reference. |
| `LW` | Loyalty Weight — **dropped** in v1 (§6.3); replaced by `maturity_factor`. Kept for historical reference. |
| `W_Total` | Total Crisis Weight = `D_psm + D_sp + D_red`. |
| `I_G` | Global Reward Index (lazy distribution ledger). |
| `B_ovf` | Pending Borrower Overflow — surplus earmarked for borrowers but not yet released by the Two-Tiered Static Floor pacing (§6.5). |
| `T_buf` | Treasury LST buffer value (USD). Buffer target = `vault_debt × treasury_buffer_multiplier`. |
| `mint_fee` | One-time upfront defense deposit = `mint_fee_pct × minted_amount` (§4.1). |
| `maintenance_rate` | Thin ongoing stream rate for forever-loan ops (0.1% annualized). |
| `distress_refund_window` | Hours over which the mint-fee deposit is consumed during distress (336 h = 14 days, §6.6). |
| `P_INF` | INF price used in `R_psm` calculation. |
| `Q_psm` | Quantity of pINF held in the PSM Reserve. |
| `S_psm` | Stablecoin supply minted through the PSM (upper-peg Direct Minting Window). |
| `D_psm` | PSM Reserve deficit weight = `max(0, 1 − R_psm)^α_psm`. |
| `D_sp` | Stability Pool deficit weight = `max(0, (K_sp − S_ratio) / K_sp)^α_sp`. |
| `D_red` | Redemption Reserve deficit weight = `max(0, (C_red − RedemptionReserve) / C_red)^α_red`. |

## Key simulator metrics (summary row)

| Metric | Business meaning |
|---|---|
| `w_total` | System stress level at a single hour (one iteration). Sum of all three pool deficit weights (D_psm + D_sp + D_red). The higher this number, the more pools are endangered. `w_total = 0` means the protocol is in peacetime. **Reading the scale:** 0.00 = all pools healthy; 0.01–0.30 = mild triage (one pool slightly below ceiling); 0.30–0.60 = moderate stress (several pools impaired); 0.60–1.00 = heavy stress; > 1.00 = severe; > 0.80 trips the circuit breaker (new borrowing frozen). The exact numbers depend on `alpha_sp`, because the exponent compresses or inflates the Stability Pool's deficit (e.g. a pool 40% below ceiling scores 0.40 at α=1 but only 0.16 at α=2). |
| `max_w_total` | The single worst `w_total` value recorded across all 72 hours of one test run. A single number capturing the peak danger point. Lower is safer. **Why it matters:** when every test survives (nobody goes insolvent), this replaces "did it die?" as the discriminator — it measures *how close to failure* the protocol got. Example: in the freeze grid, `alpha_sp=0.5` gave `max_w_total=1.40` (worse) vs `alpha_sp=3.0` giving `0.92` (better); a higher exponent throttles the Stability Pool's revenue share and lets the other pools heal, lowering peak stress. |
| `final_w_total` | System stress at the last hour of the run. Shows whether the protocol heals by the end. A value of 0 means fully healed; above 0 means still in triage. |
| `hours_in_triage` | Number of hours the protocol spent in triage (w_total > 0). If this equals total_steps (72), the protocol never fully healed within the simulation horizon. |
| `insolvent` | True failure flag (1 = insolvent, 0 = solvent). When 1, at least one pool ran out of funds entirely. The hardest failure metric — everything else is recoverable. |
| `net_effective_rate` | What borrowers effectively pay as an interest rate, after accounting for overflow rebates. A gross rate minus any surplus returned to borrowers during peacetime. Lower is better for borrowers. |
| `ltv_drift_proxy` | Proxy for borrower loan-to-value ratio drift under stress. Combines the gross borrowing rate with the peak stress. Higher values signal more borrower strain. |
| `borrower_overflow_total` | Total surplus revenue returned to borrowers over the full run. Revenue that was not needed by the defense pools flows back here. Higher values mean borrowers get more rebate. |
| `circuit_breaker_ever_active` | Whether the circuit breaker was tripped at any point (w_total > 0.80 threshold). 1 = tripped, 0 = never tripped. |
| `revenue_staking` (R1) | Bear-market floor revenue from the Solana staking yield on INF. Calculated as vault_debt × staking_apy ÷ hours_per_year. Always on. |
| `revenue_swap` (R2) | Revenue from the bond curve's entry/exit swap fees. Calculated as hourly swap volume × entry_exit_fee_pct (0.3%). Depends on how much people trade pINF. Under `freeze` scenario, volume collapses. |
| `revenue_maintenance` (R3) | The thin maintenance stream covering forever-loan ops. Calculated as vault_debt × maintenance_rate_pct (0.1%) ÷ hours_per_year. |
| `mint_fee_collected` | The one-time upfront defense fee on the loan book (mint_fee_pct × vault_debt at origination). Pre-stocks the Treasury shield. |
| `distress_hours` | Total hours the shield was bleeding (w_total > 0). Drives the mint-fee refund consumption (§6.6). |
| `mint_fee_refund_rate` | Fraction of the mint-fee deposit borrowers recover = `1 − distress_hours / distress_refund_window`. 1.0 in calm peacetime. |