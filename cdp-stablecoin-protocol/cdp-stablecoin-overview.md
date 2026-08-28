# CDP Stablecoin — Protocol Overview

*A one-page reference. Full design in `cdp-stablecoin-spec-v3.md`. Terminology in `cdp-stablecoin-glossary.md`.*

**What it is**
A collateralized debt position (CDP) stablecoin on Solana — a **sovereign minting engine**. The protocol mints its own dollars (no external depositors). A **one-time upfront mint fee** (EVT-sized) pre-stocks the Treasury LST reserve the instant a loan opens, making defense instant and per-loan; thin ongoing revenue (R1–R3: staking yield + curve swap fees + a 0.1% maintenance stream) feeds the **Sovereign Yield Router (SYR)** — the protocol's central allocation brain — which in peacetime recycles the surplus to borrowers so loans are **self-paying** and the mint-fee deposit is refunded against real distress consumed (§6.6).

**Collateral flow (3 layers)**
```
Raw INF → [Bonding Curve] → pINF → [CDP Vault] → Stablecoin ($1.00)
```
- **INF** — unified Solana LST basket (Sanctum). Productive, earns staking yield, no single-validator risk.
- **pINF** — protocol-monopoly bonding-curve wrapper. Entry/exit fees (~0.3%) are the primary revenue. Curve price floats (curve premium on entry, curve discount on exit), creating arbitrage HFT bots trade through — every bot swap pays the protocol.
- **Stablecoin** — minted by locking pINF. Burn it to close the loan and unwrap back to INF.
- LTV is indexed to the INF floor price, never the floating pINF curve price — prevents artificial liquidation cascades.

**The four pools**

| Pool | Role |
|---|---|
| **PSM Reserve** | Upper-peg (> $1.00) defense — backs arbitrage-minted stablecoins (see PSM below) |
| **Redemption Reserve** | Lower-peg (< $1.00) Tier 1 defense — pays redemptions; borrower collateral untouched |
| **Stability Pool** | Tier 2 liquidation backstop — clears bad vault debt |
| **Borrower Overflow** | The self-paying reward loop — erodes borrower debt (`Debt × maturity_factor` = Dollar-Days). Released on a paced window (3 days peacetime / frozen in alert, §6.5) — not dumped instantly |

---

## Revenue & Allocation

All protocol revenue is captured into a **Protocol Treasury**, then the SYR — logic only — reads it and splits it each hourly Crank.

```
                      PROTOCOL REVENUE SOURCES
   INF staking    pINF curve       maintenance   50% PSM      min fee pre-stock
   yield          swap fees        stream (0.1%) entry fees  (one-time, defense)
       \            |   interest      |         (deferred)     (→ shields, §4.1)
        \__         /        ___     /               R4          R5
           ▼       ▼        ▼       ▼
┌────────────────────────────────────────────────────────────┐
        │                    PROTOCOL TREASURY                        │
        │       (holds native LSTs + strategic over-provisioned      │
        │        buffer target: vault_debt × treasury_buffer_mult)   │
        └────────────────────────────────────────────────────────────┘
                                           │  read each hourly Crank
                                           ▼
                          ┌──────────────────────────┐
                          │   SYR — allocation LOGIC  │  (holds no capital)
                          └─────┬──────┬───────┬──────┘
                                │      │       │
                         ┌──────┴─┐ ┌──┴───┐ ┌─┴──────┐
                         │  PSM   │ │STABIL│ │REDEMPT │   Triage (W_Total > 0):
                         │ RESERVE│ │POOL  │ │RESERVE │     pro-rata split = D_x / W_Total
                         └────┬───┘ └──┬───┘ └───┬────┘
                              │        │         │
                    ▼ drain  │        ▼ drain  │      ▼ drain
               INF de-peg    │   liquidations │    redemptions
               (undercollateral. R_psm<1)  bad debt      (arbitrageur redeem)
                              ▼         ▼         ▼
                          all deficits = 0 (W_Total = 0) AND Treasury buffer full → overflow
                                 ▼
                          ┌─────────────┐
                          │ BORROWER    │  debt erosion ∝ Debt × maturity_factor
                          │ OVERFLOW    │  (Dollar-Days; peacetime only)
                          └─────────────┘
                            ↑ paced release (§6.5):
                            peacetime 3-day trickle /
                            frozen while W_Total > 0
```
> **INVARIANT FRAMEWORK.** This is the fixed model — revenue sources R1–R3 feed the Treasury, the SYR routes each hourly Crank to the four pools, and the three defensive pools are drained by the crisis (PSM de-peg, liquidations, redemptions). R4/R5 are documented but not yet modeled (deferred). **This diagram and the R1–R3 revenue structure change only if the model itself changes** — not during parameter tuning. Any experiment that seems to demand a change here is a *framework finding*, to be logged (OPTIMIZATION-LOG.md) and confirmed before actor-changing the model.

> The drains shown above are what "triage" refills. The three terms drawn into the three pools are: PSM Reserve (INF de-peg → undercollateralized `R_psm < 1`), Stability Pool (liquidation bad-debt burns pool), Redemption Reserve (arbitrageur redemptions). See spec §5.3/§5.4/§5.5/§5.6.

### Table 1 — Revenue sources (into the Protocol Treasury)

| # | Source | What it is | Notes |
|---|---|---|---|
| 1 | **INF staking yield** (R1) | Continuous Solana staking yield earned by INF collateral | Bear-market floor revenue · modeled |
| 2 | **pINF curve swap fees** (R2) | ~0.3% bonding-curve entry/exit fees on every INF↔pINF conversion | Primary revenue; total rises with panic *volume* (per-trade fee constant) · modeled |
| 3 | **Maintenance stream** (R3) | Thin ongoing stream covering long/forever-loan operating costs | `debt × maintenance_rate_pct (0.1%) ÷ 8760` · modeled |
| 4 | **50% of PSM entry fees** (R4) | Half of upper-peg Direct Minting Window fee + yield on arbitrage-created pINF | **Deferred** (documented, not modeled) |
| 5 | **One-time upfront mint fee** (defense) | EVT-sized fee at loan origination that pre-stocks the Treasury LST shield instantly | `mint_fee_pct × minted_amount` · refundable against real distress consumed (§6.6) · modeled |

### Table 2 — Allocation (decision logic → destination)

| Condition (`W_Total`) | Revenue split | α exponent | Destination |
|---|---|---|---|
| **Path A** — `W_Total = 0` + Treasury LST buffer full | 100% of surplus | n/a | **Borrower Overflow** (erosion ∝ `Debt × maturity_factor` — Dollar-Days), paced over a 3-day release window (§6.5). If buffer below target, builds it first |
| **Path B** — `W_Total > 0` (any pool below ceiling) | Pro-rata `D_x / W_Total` | `D_psm` α=1 · `D_sp` α=2 · `D_red` α=1 | PSM Reserve · Stability Pool · Redemption Reserve · **Borrower Overflow = 0** (and its release is frozen — §6.5) |

Deficit weights: `D_psm = max(0, 1−R_psm)`, `D_sp = max(0, (K_sp−S_ratio)/K_sp)²`, `D_red = max(0, (C_red−RedemptionReserve)/C_red)`; `W_Total = D_psm + D_sp + D_red`. Full formulas in spec §5.3.

Fully autonomous — no governance. *(Circuit-breaker threshold `W_Total > 0.80` and corridor `$0.995–$1.005` are v1 candidates pending simulation.)* SOL-volatility trigger deferred to v2.

---

## Peg Defense (both sides)

- **Upper peg (> $1.00) — PSM (hybrid):** if the stablecoin spikes above the corridor ceiling (~$1.005), arbitrageurs deposit raw INF → protocol routes it through the bonding curve (captures 0.3% fee) → wraps to pINF → mints stablecoins at 100% LTV against that *new* pINF → arbitrageur sells, snapping the peg. The INF is new capital (doesn't touch existing vaults). Fee revenue splits 50/50: 50% to the PSM Reserve buffer, 50% to the Treasury. If a crash later undercollateralizes the PSM Reserve (`R_psm < 1.0`), the SYR routes revenue to heal it.
- **Lower peg (< $1.00) — Redemption (Tier 1):** peg slips → arbitrageur buys cheap stablecoin, redeems via protocol → Redemption Reserve pays out → global supply contracts → peg snaps back. Borrower collateral untouched.
- **Liquidation (Tier 2 — Stability Pool):** a vault breaches the 90% LTV ceiling → pool burns stablecoins to wipe bad debt → seizes pINF, sells to liquidators at 8% discount. Bonding curve stays insulated (never absorbs liquidations).

## Crank (no Solana cron)

Hourly state updates run as an open, permissionless, incentivized instruction — MEV bots compete to call it for a slice of the Automation Premium. Each Crank turn also runs the SYR's full allocation cycle (deficit weights, `W_Total`, circuit breaker) and meters Borrower Overflow on its paced release window (3-day trickle in peacetime, freeze in alert — §6.5). The one-time mint fee pre-stocks the Treasury LST shield at origination (§4.1/§6.6). Rewards settle lazily via a single Global Reward Index (MasterChef-style) — no per-vault token pushes.