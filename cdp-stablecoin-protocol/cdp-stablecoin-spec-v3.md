# CDP Stablecoin — Protocol Specification (v3)

> A CDP stablecoin on Solana built on a Liquity V2 base layer with Sanctum INF productive collateral and a walled-garden pINF bonding curve. Core thesis: a **sovereign minting monopoly** — the protocol mints its own dollars, so interest recycles back to the borrower base via the **Sovereign Yield Router (SYR)** during peacetime, making loans self-paying. One-page overview in `cdp-stablecoin-overview.md`.

**Status:** Working model (v3 draft). Structured around a **three-component model** (Defense / Revenue / Overflow) — see §4.0. Body sections cover the decided mechanics; on-demand reference lives in Appendices A–D. Open items are listed inline as `(TBD — App A #N)` and consolidated in **Appendix A**. Terminology is defined centrally in `cdp-stablecoin-glossary.md`.

## Table of Contents

**Body**

- §1 Overview & Design Thesis
  - 1.1 Minting engine thesis
  - 1.2 Model contrast — P2P vs sovereign
  - 1.3 Net rate & the self-paying loop
  - 1.4 System map (component → section index)
  - 1.5 Self-paying loop gating (→ §5.3, §6)
- §2 Collateral Stack (3 Layers)
  - 2.1 Layer A — Sanctum INF (base asset)
  - 2.2 Layer B — pINF wrapper (bonding curve)
  - 2.3 Layer C — CDP vault
  - 2.4 INF-floor LTV indexing (→ §3.4)
  - 2.5 Flow summary (entry / exit)
- §3 Vault Terms — Interest Rate & LTV
  - 3.1 Interest rate — fixed parameters
  - 3.2 Candidate rate mechanisms (A / B / C)
  - 3.3 Oracle manipulation defense — TWAR
  - 3.4 Final LTV rule (incl. INF-floor LTV indexing — full rule)
- §4 Protocol Treasury, Revenue & the Three-Component Model
  - 4.0 How the model is organized — Defense / Revenue / Overflow (sequencing & feedback)
  - 4.1 Treasury asset & reserve — LST over-provisioning
- §5 Peg Crisis, Liquidity Defense & Allocation *(Component A — Expense / Defense; details for §4 A)*
  - 5.1 The four defensive pools (what exists)
  - 5.2 The stress fronts & borrower-collateral isolation
  - 5.3 The decision engine — deficits, W_Total, Path A/B
  - 5.4 Redemption Reserve (lower-peg, Tier 1)
  - 5.5 PSM Reserve (upper-peg, Tier 1)
  - 5.6 Stability Pool (vault insolvency, Tier 2)
- §6 Borrower Overflow — the Reward Tail *(Component C — Overflow; details for §4 C)*
  - 6.1 What it is — the self-paying loop (Path A)
  - 6.2 When it activates — gating (→ §5.3)
  - 6.3 Distribution weight — Dollar-Days of Debt (`Debt × maturity_factor`)
  - 6.4 Effects — negative net rate & time-to-repayment
  - 6.5 Release pacing — Two-Tiered Static Floor (peacetime 3d / alert freeze)
  - 6.6 Refund lifecycle — mint fee as refundable deposit (pro-rata distress refund)
- §7 Automation Premium (+1.50%) & Crank Architecture
  - 7.1 Purpose & budget — funds the hourly crank
  - 7.2 Incentivized open crank (no Solana cron)
  - 7.3 Crank runs the SYR allocation
  - 7.4 Lazy Global Reward Index
  - 7.5 Unified State Account

**Appendices**

- Appendix A — Open Design Items
- Appendix B — Excluded Alternative Architectures
- Appendix C — Security Risk Register (C.1–C.8)
- Appendix D — Modeling & Simulation Framework

---

## How to read this document

- **Body (§1–§7)** — the decided design. Read top to bottom.
- **Appendices (A–D)** — reference you consult on demand, not by accident: Open Items (A), excluded architectures (B), security register (C), modeling/simulation (D).
- **Decision digest** (below) — a stable map of the fixed decisions so you can skim before the detail.

## Decision digest

One row per **resolved** decision. Numeric v1 candidates are deliberately excluded — they are untested and live in Appendix D pending simulation.

| Decision | Statement | Body ref |
|---|---|---|
| Sovereign minting engine | Protocol mints its own dollars; no external USD depositors. | §1 |
| Protocol Treasury | Single capital-holding account consolidates all protocol revenue; holds native LSTs; the SYR reads and distributes it each Crank. | §4 |
| Treasury over-provisioning (Component A) | Treasury holds a strategic LST reserve target `vault_debt × treasury_buffer_multiplier`; overflow to borrowers gated on it being full. Multiplier + gate position are v1 candidates swept by the simulator. | §4.1, §5.3 |
| One-time upfront mint fee | Each loan pays an EVT-sized `mint_fee_pct` at origination that pre-stocks the Treasury shield instantly; it is a refundable deposit, not a cost (refunded pro-rata against real distress consumed, §6.6). Replaces streaming `spread` as the defense stock. | §4.1, §6.6 |
| Self-paying loop | Peacetime surplus erodes borrower debt via `Debt × maturity_factor` (Dollar-Days of Debt). | §4, §6 |
| Paced release (Two-Tiered Static Floor) | Borrower Overflow released over a window, not dumped: 3-day linear trickle in peacetime, literal freeze in alert (`W_Total > 0`). Gated on `W_Total`, not an oracle. | §6.5 |
| Three-layer collateral | INF → pINF (bonding curve) → CDP vault → stablecoin. | §2 |
| INF-floor LTV indexing | LTV priced off raw INF floor, never the floating pINF curve price. | §2, §3 |
| Fixed global rate | One floating global rate; no per-user rates. | §3 |
| Automation Premium | +1.50% funds the hourly crank/operating costs. | §3, §7 |
| One fixed LTV ceiling | Single max LTV / liquidation threshold for all vaults (~90%). | §3 |
| Hybrid PSM | Native-LST PSM protected by a revenue-shifting cushion. | §5.5 |
| Autonomous allocation | Pro-rata deficit-weighted; no governance. | §5.3 |
| Stability Pool isolation | Liquidations route to the pool, never the bonding curve. | §5.6, App B |
| Open incentivized crank | Permissionless hourly state update outsourced to MEV bots. | §7 |

---

# Body

## 1. Overview & Design Thesis

### 1.1 Minting engine thesis
The protocol is a **minting engine** — it mints its own dollars; no external USD depositors demand a yield.

After the +1.50% Automation Premium covers operating cost (§7), the remaining interest captured from vaults is routed through the **Sovereign Yield Router (SYR)** (§5) across four pools. In peacetime, once every pool is at ceiling, the surplus overflows to borrowers and their loans self-pay.

### 1.2 Model contrast — P2P vs sovereign
| Model | Value Flow |
|---|---|
| Peer-to-peer lending (Kamino, MarginFi) | Zero-sum — borrower's loss = depositor's gain; value leaks out |
| Sovereign minting engine (this protocol) | Positive-sum compound loop — value stays inside and compounds against the debt |

### 1.3 Net rate & the self-paying loop
The nominal rate need not be competitive on paper — it recycles rather than leaks. What matters is the **net value to the user**, which can go deeply negative: a 5.00% nominal rate minus staking-yield and swap-fee credits is a negative net rate, so the loan balance shrinks. The full mechanics of this reward tail live in §6.

### 1.4 System map (component → section index)
The design below is a set of coupled mechanisms serving that thesis:

| Component | Ref |
|---|---|
| Collateral stack — INF → pINF → stablecoin | §2 |
| Protocol Treasury & revenue | §4 |
| Interest rate & LTV terms | §3 |
| Peg crisis, liquidity defense & allocation | §5 |
| Borrower Overflow — the reward tail | §6 |
| Hourly Crank & lazy reward index | §7 |

### 1.5 Self-paying loop gating (→ §5.3, §6)
The self-paying loop is protected by gating: Borrower Overflow rewards only in peacetime; any pool deficit freezes it and splits revenue across the endangered pools (canonical in §5.3). Borrower Overflow's own mechanics live in §6.

---

## 2. Collateral Stack (3 Layers)

### 2.1 Layer A — Sanctum INF (base asset)
- Consolidates multiple Solana LSTs (JitoSOL, bSOL, mSOL, JupSOL) into one unified LST → diversified validator exposure.
- Earns a continuous baseline Solana staking yield (bear-market floor revenue).

### 2.2 Layer B — pINF wrapper (bonding curve)
- Raw INF pushed through the protocol's bonding curve **mints pINF**; burning pINF returns raw INF.
- The protocol holds a monopoly over INF↔pINF conversion; all volume flows through the curve.
- **Entry/exit fees** (~0.3% each side) are the primary revenue capture point. **During panic exits**, burn-volume surge pumps fees directly into the Protocol Treasury (§4) — users leaving fund healing for those who stay.
- Curve price **floats on mint/burn demand**: minting (borrowers entering) pushes pINF *above* raw INF's market price (curve premium); burning pushes it *below* (curve discount). The premium/discount vs. raw INF on Jupiter is the arbitrage spread HFT bots capture by routing through the curve — every bot swap pays the protocol.
- pINF is **productive collateral**: it carries the underlying INF staking yield.

### 2.3 Layer C — CDP vault
- pINF locked as collateral → **mints the native $1.00 stablecoin**.
- Closing a loan: return stablecoin to burn debt → unlock pINF → unwrap through the curve (pay exit fee) → receive raw INF.

### 2.4 INF-floor LTV indexing (→ pointer to §3.4)
LTV is computed against the raw INF floor price, never the floating pINF curve price. The full rule and rationale live in §3.4.

### 2.5 Flow summary (entry / exit)
```
ENTRY:  Raw INF → [Bonding Curve] → pINF → [CDP Vault] → Stablecoin ($1.00)
EXIT:   Stablecoin → [CDP Vault] → pINF → [Bonding Curve] → Raw INF
```

---

## 3. Vault Terms — Interest Rate & LTV

### 3.1 Interest rate — fixed parameters
*(OPEN — App A #1.)* Oracle-tracked market rate + 1.50% premium is the current leading candidate; alternatives under evaluation.

**Fixed parameters regardless of mechanism chosen:**
- **No per-user rates.** Everyone in the single global pool shares **one floating global rate**.
- The **+1.50% Automation Premium is KEPT** in all variants (see §7).

### 3.2 Candidate rate mechanisms (A / B / C)

| Option | Description | Oracle role |
|---|---|---|
| **A. Oracle-tracked market rate + premium** *(leading)* | Pyth samples volume-weighted average borrow rate across Solana money markets (Kamino, MarginFi); protocol sets base to that average + 1.50% Automation Premium. | Rate-setting |
| **B. Protocol-set, independent of market** | Rate set high (e.g., 8%) directly by the protocol, justified by the sovereignty thesis (rate recycles to SYR; external tracking moot). | Price/volatility only |
| **C. Hybrid** | Oracle baseline with protocol override capability. | Rate-setting with override |

### 3.3 Oracle manipulation defense — TWAR
If Option A is chosen, a raw live feed is a flash-loan vector: an attacker could warp Kamino/MarginFi borrow rates for one block and spike the protocol's global rate at that exact sample.

**Fix:** the rate is computed as a **Time-Weighted Average Rate (TWAR)** over a rolling 24-hour window. Sustaining warped rates across a full day costs millions, neutralizing the exploit. *(TBD — hard floor / elastic ceiling — App A #4.)*

### 3.4 Final LTV rule (incl. INF-floor LTV indexing — full rule)
- **ONE fixed maximum LTV / liquidation threshold for ALL vaults** (e.g., ~90%).

**INF-floor LTV indexing** (collateral-valuation rule, from §2.4):
- **LTV is calculated against the virtual floor price of raw INF, not the floating pINF curve price.** This insulates liquidation logic from curve-price noise: if the bonding curve discounts pINF sharply during an existential crisis, indexing to the floating price would trigger artificial liquidation cascades even when raw INF/SOL are stable.
- The pINF curve price is a revenue capture and redemption mechanism, not a collateral-valuation oracle.

---

## 4. Protocol Treasury, Revenue & the Three-Component Model

All protocol revenue is captured into a single **Protocol Treasury** — the capital-holding account. The **Sovereign Yield Router (SYR)** is the allocation engine beside it: each hourly Crank it reads the Treasury plus system state (PSM solvency, Stability-Pool safety ratio, peg price, total debt) and directs that revenue across the four pools. The SYR holds no capital — defensive funds physically live in the pools or the Treasury.

### 4.0 How the Three-Component Model is organized — Defense / Revenue / Overflow

The protocol is deliberately split into **three components** so they can be modelled,
sized and debated independently — in order of risk, with a feedback loop tying the
first two together.

| Component | Questions it answers | Described in | Priority |
|---|---|---|---|
| **A. Expense / Defense** | How much reserve must the treasury + three pools hold to survive market volatility? | §5 (pools, deficits, W_Total) | Most critical — model first |
| **B. Revenue** | Given the reserve target from A, what must the protocol charge (interest spread, swap fee) to fill and hold it? | §4 | Second — depends on A, feeds back to A |
| **C. Overflow / Redistribution** | After A and B are met, how does the surplus return to borrowers? What KPI sets each borrower's share? | §6 | Least critical — may be deferred |

**Model them in sequence.** This is a reverse-engineering workflow: you cannot know
what to charge (B) until you know what you must hold (A), and you cannot know what to
return (C) until B confirms a surplus exists. Through the one simulator, the stages
mean reading different outputs:

- **Phase 1 — Defense sizing (A):** sweep reserve %, read `max_w_total` and pool
  floors. At what reserve % does the protocol survive the worst modelled crisis?
- **Phase 2 — Revenue fitting (B):** with the reserve fixed from Phase 1, find what
  interest rate / spread fills it. If impossible → raise rates or shrink reserve →
  re-run Phase 1. (Feedback loop.)
- **Phase 3 — Overflow design (C):** read overflow amounts + distribution fairness;
  decide whether overflow is modeled at all for v1.

**The reserve % may need to be dynamic**, not fixed: if revenue cannot protect current
loans during stress, rates should rise. Whether one dynamic rule is needed is open
(Appendix A).

### 4.1 Treasury asset & reserve — LST over-provisioning
**A single capital-holding account** consolidates **all** protocol revenue (INF staking yield, pINF curve swap fees, recycled vault interest, 50% of upper-peg PSM entry fees, Automation Premium excess). It physically holds earnings between collection and the next Crank's distribution. The Automation Premium **Protocol Operating Buffer** lives inside it as a ring-fenced sub-account — only the excess beyond actual crank costs rejoins general revenue.

**What the Treasury holds — native yield-bearing LSTs** (e.g. jitoSOL, or the INF basket itself). Because all protocol revenue and borrower collateral are already denominated in productive LSTs, the Treasury holds the same class: it earns R1 staking yield continuously, is never frozen, and carries no counterparty / freeze-key risk.

**Over-provisioning buffer target.** The Treasury maintains a **strategic LST reserve** sized by a crash multiplier over nominal liabilities — not a pass-through. If the protocol's real-world floor needs $V of cover, the Treasury accumulates `multiplier × V` in LST value before Borrower Overflow activates:

```
T_buf target ($) = vault_debt × treasury_buffer_multiplier     (v1 candidate: 3.0)
```

This is the "Extreme Over-Provisioning" stance: even if the LST basket drops 66% in a black swan, the residual value still covers the nominal floor. **The multiplier is a v1 candidate, not a decree** — the simulator sweeps it and the gate position to find the least burdensome that keeps the system solvent, and EVT/Expected Shortfall (Appendix D) is the recommended data-driven way to set its final value at a chosen confidence level.

**The one-time upfront mint fee — defense is pre-stocked, not streamed.** Streaming interest is too slow to backstop volatility that can land the day a loan is opened. Instead, each loan pays a **one-time mint fee** at origination, sized by EVT/ES (the capital floor that covers the new debt's share of a worst-case crash):

```
mint_fee = mint_fee_pct × minted_amount     (mint_fee_pct: v1 candidate 1.0%, EVT-calibrated)
```

This fee is **instantly routed to the Treasury LST reserve** — the shield is fully stocked from the microsecond debt is created, per-loan, eliminating the "Day-1 vulnerability." The fee is a **refundable deposit, not a cost**: any portion not consumed by actual distress flows back to the borrower (see §6.6). Operating costs during peace are thin, so in peacetime the borrower recovers essentially the whole deposit — "self-insurance" rather than a tax.

**Gate note (two candidate positions — a simulation question):**
- **Option L1 (buffer gates overflow only):** the SYR still fills PSM/Redemption/Stability ceilings first; overflow to borrowers additionally requires the Treasury buffer ≥ target.
- **Option L2 (buffer pre-gates everything):** the entire revenue stream fills the Treasury LST buffer before any pool allocation or overflow.

The two positions sweep as a parameter (§D); L1 is the starting hypothesis because it is the incremental departure from today's pools.

**Allocation of the drained balance when not gating: §5.3.**

> **Modeled revenue (R1–R3, per simulator, mint-fee era):** R1 INF staking yield, R2 pINF curve swap fees (`volume × 0.3%`), R3 thin **maintenance stream** (`debt × maintenance_rate_pct` = 0.1%, covers forever-loan operating costs only). **Defense is NOT streamed** — it comes from the **one-time upfront mint fee** (`mint_fee_pct × debt`, EVT-sized) collected at origination and already sitting in the Treasury, instantly pre-stocking the shield. The old streaming `spread`'s defense-stock role is retired; `spread`/market rate remain borrower-cost inputs. R4 (50% PSM entry fees) and R5 (Automation Premium excess) deferred (documented, not modeled). See §6.6 for the refund lifecycle.

---

## 5. Peg Crisis, Liquidity Defense & Allocation

This chapter is one coupled system. The three defensive pools and the allocator that funds them are not independent components — redemptions drain a reserve, that drain raises a deficit, the deficit redirects revenue, and the Stability Pool clears bad vault debt.

### 5.1 The four defensive pools (what exists)

| Pool | Role | What it holds |
|---|---|---|
| **PSM Reserve** | Upper-peg (> $1.00) defense — backs arbitrage-minted stablecoins (§5.5) | INF/pINF from arbitrageurs |
| **Redemption Reserve** | Lower-peg (< $1.00) Tier 1 defense (§5.4) | Liquid assets (SOL/pINF) |
| **Stability Pool** | Tier 2 liquidation backstop (§5.6) | Native stablecoins |
| **Borrower Overflow** | Self-paying reward loop — erodes borrower debt (§6) | Revenue directed to borrowers |

The mechanics of each pool are detailed in the subsections below; they interact as one machine.

### 5.2 The stress fronts & borrower-collateral isolation
- **Upper peg (> $1.00)** — defended by the PSM, which mints against a quarantined PSM Reserve (§5.5).
- **Lower peg (< $1.00)** — defended first by redemptions from the Redemption Reserve (§5.4), with the Stability Pool as the final liquidation backstop (§5.6).
- **Resource allocation** — the deficit-weighted allocator (§5.3) funds all three defensive pools from a single revenue stream, and in peacetime passes the true surplus to Borrower Overflow (§6).

**Borrower collateral upside is always preserved**
Redemptions and PSM activity pay out from their own reserves, never from an individual vault's pINF collateral. Every borrower keeps 100% Solana upside regardless of redemption or arbitrage activity elsewhere. A vault is an isolated debt position; its LTV is untouched by actions elsewhere in the system.

### 5.3 The decision engine — deficits, W_Total, Path A/B

**In plain terms:** the allocator watches the three reserve pools. Each one scores how weak it is on a 0–1 scale; those scores add up into a single system stress number (`W_Total`). Revenue flows to the pools with the worst deficits first — and only when all three are healthy does the surplus reach borrowers.

**Mechanics:** a hard-coded **pro-rata deficit-weighted allocation** governed by real-time health — no governance needed. Unlike sequential routing, which under a multi-front black swan sends 100% of revenue to a single pool and leaves the other fires unattended, the pro-rata model splits revenue across *every* endangered pool at once, weighted by severity, so no fire is ignored.

*(SOL-price volatility as a *pre-emptive* trigger is **deferred to v2** — App A #7.)*

**The three defensive pools and their deficit weights**
Every hourly Crank, the SYR computes a **deficit weight** for each defensive pool — a 0–1 score of how far the pool sits below its required safety ceiling:

| Pool | What its deficit means | Detailed in |
|---|---|---|
| **PSM Reserve** | How far its backing has fallen below 100% | §5.5 |
| **Redemption Reserve** | How far its balance sits below its target cap | §5.4 |
| **Stability Pool** | How far its liquidity sits below its target cap | §5.6 |

```
PSM Deficit:         D_psm = max(0, 1 − R_psm)^α_psm            (α_psm = 1, linear)

Stability Pool:      D_sp  = max(0, (K_sp − S_ratio) / K_sp)^α_sp   (α_sp = 2, exponential)

Redemption Deficit:  D_red = max(0, (C_red − RedemptionReserve) / C_red)^α_red
                                                                      (α_red = 1, linear)
```
- `R_psm` = PSM Solvency Ratio (§5.5). `S_ratio` = Stability Pool liquidity / Global vault debt (§5.6). `K_sp` = Stability Pool target cap (~25% TBD). `C_red` = Redemption Reserve ceiling (§5.4).
- `max(0, …)` enforces that a full/over-full pool contributes **zero** deficit — a full pool is never penalized for being over-capitalized.
- **What the score numbers mean:** each deficit runs 0–1. A score of 0 means the pool is at or above where it should be; a score approaching 1 means it is badly stretched and needs revenue first.
- **Why the Stability Pool's score is squared:** in a DeFi crash, unsettled liquidations cause immediate catastrophic insolvency, so the truncation of the deficit was intended to give it a fast-growing priority override. But for a 0–1 deficit a square *shrinks* the score (`x² ≤ x`), so under `α_sp = 2` the Stability Pool claims a **smaller** share of triage revenue than a linear pool at the same shortfall — in effect a **soft-throttle**, not a priority boost. Whether the Stability Pool should instead be throttled or prioritized is exactly what the α sweep resolves. *(TBD — scaling curve calibration — App A #15.)*

**Total Crisis Weight (`W_Total`)**
```
W_Total = D_psm + D_sp + D_red
```
The three deficits add up into one system-wide stress score. It stays at 0 while every pool is healthy, and rises as any pool falls behind.

**The two allocation paths — canonical gating statement** *(referenced from §1 and §6)*

| Path | When it applies | Where revenue goes |
|---|---|---|
| **A. Peacetime** | `W_Total = 0` — every pool at/above ceiling | Revenue accrues into the Treasury. Once the Treasury LST buffer reaches target (`vault_debt × treasury_buffer_multiplier`, §4.1), surplus overflows to **Borrower Overflow** (self-paying loop at peak capacity) — released gradually over the peacetime release window, not all at once (§6.5). If the buffer is below target, surplus builds the buffer instead. |
| **B. Triage** | `W_Total > 0` — at least one pool below ceiling | **Pro-rata** across the endangered pools; Borrower Overflow = **0%** (frozen) |

In Triage the revenue split is:
```
Share to PSM Reserve        = D_psm / W_Total
Share to Stability Pool     = D_sp  / W_Total
Share to Redemption Reserve = D_red / W_Total
Share to Borrower Overflow  = 0
```
As each pool heals and its deficit hits zero, its weight drops out and revenue tilts toward still-endangered pools. When all deficits return to zero, the system re-enters peacetime — and Borrower Overflow additionally requires the Treasury LST buffer (§4.1) to be filled. Both the buffer multiplier and the gate position (buffer-gates-overflow L1 vs buffer-pre-gates-everything L2) are v1 candidates the simulator sweeps.

Revenue flows toward all defensive perimeters from the first slot — every pool below its ceiling receives its pro-rata share immediately. Only true net leftovers (all deficits healed) reach borrowers.

**Worked example — dual-front crisis**
*Mid-crash state:* vault debt $10M; PSM debt $2M (fully backed, `R_psm = 1.0`); Stability Pool drained to $1.5M (target `C_sp = 0.25 × $10M = $2.5M`); Redemption Reserve at $1.6M (target `C_red = 0.20 × $10M = $2.0M`). Hourly revenue: $10,000.

```
D_psm = max(0, 1 − 1.0)^1              = 0
D_sp  = max(0, (0.25 − 0.15)/0.25)^2   = (0.4)^2 = 0.16
D_red = max(0, (2.0M − 1.6M)/2.0M)^1   = 0.2

W_Total = 0 + 0.16 + 0.2 = 0.36
```
Allocation of the $10,000:
```
PSM Reserve:        0 / 0.36 = 0%        → $0
Stability Pool:  0.16 / 0.36 = 44.4%     → $4,444
Redemption Res.:  0.2 / 0.36 = 55.6%     → $5,556
Borrower Overflow:                      → $0
```
Even though the Stability Pool's raw dollar shortfall ($1M) exceeded the Redemption Reserve's ($400k), squaring *shrank* its deficit from 0.4 to 0.16, landing it **below** the Redemption Reserve's linear 0.2. So revenue tilted **away** from the pool with the larger shortfall — the Redemption Reserve received more ($5,556) than the Stability Pool ($4,444). That is the soft-throttle effect of `α_sp = 2`, not the "priority override" a squaring is often (incorrectly) assumed to be. Both fires were still attended at the same time — but whether the Stability Pool should be *harder*-weighted rather than throttled is precisely what the α sweep (§D) must decide.

**Autonomous circuit breaker**
If `W_Total` crosses an absolute safety threshold (**v1 candidate: `> 0.80`**, TBD pending simulation), the protocol rejects new mint / vault-open txs and protects the base from added balance-sheet risk. The freeze auto-lifts the moment pro-rata distributions reduce `W_Total` below the threshold. *(TBD — threshold & scope — App A #8.)*

**Dynamic target caps**
All three defensive ceilings are data-driven and scale with debt:
- **PSM Reserve ceiling:** `C_psm = S_psm` (100% backing of PSM-minted stablecoins — §5.5).
- **Redemption Reserve ceiling:** `C_red = D_non-PSM × K_red` (~20% TBD — §5.4).
- **Stability Pool ceiling:** `C_sp = D_G × K_sp` (~25% TBD — §5.6).

All coefficients require historical data collection (§D) before final calibration. *(TBD — pro-rata parameters & coefficients — App A #5, #6.)*

### 5.4 Redemption Reserve (lower-peg, Tier 1)
Redemptions settle from the **Redemption Reserve** — a dedicated pool separate from the SYR and from individual vault collateral.

**Mechanism**
1. **Peg de-pegs:** stablecoin slips below $1.00 on Jupiter.
2. **Arbitrageur acts:** buys cheap stablecoin and redeems through the protocol for $1.00 worth of collateral.
3. **Reserve absorbs:** protocol burns the redeemed stablecoins (contracting global supply) and pays the corresponding value in SOL/pINF **from the Redemption Reserve**.

Peg-snap result: redemption shrinks global stablecoin supply → peg snaps back to $1.00.

**Economic consequence — deficit-driven refill**
A redemption drains the Reserve below `C_red`, creating a Redemption Deficit that raises the pool's weight in the SYR's pro-rata allocation (§5.3). The SYR routes a share of incoming revenue to refill it until it heals. If severe enough that `W_Total` crosses the circuit breaker, new minting freezes (§5.3). The pause/redirect applies economic pressure on high-LTV positions to de-risk while the floor is defended.

**Redemption Reserve ceiling (`C_red`)**
```
C_red = D_non-PSM × K_red     (~20% TBD — v1 candidate)
```
- `D_non-PSM` = circulating stablecoin debt minted through normal CDP vaults (excludes PSM-minted stablecoins, backed 1:1 by the PSM Reserve — §5.5).
- `K_red` = **Redemption Risk Coefficient**, derived from historical DeFi bank-run data: peak panic redemption volume as a fraction of circulating supply (typically 20–30% in major stablecoin panics).
- The ceiling **scales fluidly** with non-PSM debt. *(TBD — Redemption Reserve peacetime baseline — App A #14.)*

### 5.5 PSM Reserve (upper-peg, Tier 1)
The PSM is **hybrid**: the instant, risk-free capital efficiency of a Native-LST PSM (to match Solana's millisecond speed), protected by a parallel revenue-shifting engine (to absorb downside volatility a pure 1:1 PSM cannot survive).

**Price corridor**
```
$0.995  ──[ normal operation ]──  $1.005
    ▲                                  ▲
  lower-peg defense               upper-peg defense
  (§5.4)                          (this section)
```
- v1 candidate corridor: **$0.995 – $1.005** (TBD pending simulation).
- Inside the corridor, the protocol operates per §1. Outside, PSM overrides take effect.

**Upper-peg relief valve (Price > ceiling)**
When the stablecoin trades above the corridor ceiling, the protocol opens a temporary **Direct Minting Window** ("Arbitrage Vault"):

1. **Arbitrageur deposits raw INF** — *entirely new capital*. It does not touch any existing depositor's vault; each depositor's isolated LTV is unchanged.
2. **Protocol routes INF through the bonding curve** → wraps to pINF. Captures the standard **0.3% entry fee**.
3. **Protocol mints stablecoins at a temporary 100% LTV** against this new pINF, with zero liquidation risk applied to the arbitrageur.
4. **Arbitrageur sells on Jupiter** for the premium (e.g., $1.05), pockets ~4.7% risk-free profit. Peg snaps back to $1.00.

**Fee revenue split (50/50)**
Entry fee + ongoing yield from arbitrage-created pINF:
```
50% → PSM Reserve buffer (localized; heals 0% backing risk — below)
50% → Treasury general distribution (pro-rata across all pools; reaches borrowers in peacetime, §6)
```
In peacetime the SYR share reaches borrowers as overflow — upper-peg expansion actively feeds the self-paying loop.

**Why a 1:1 PSM needs the hybrid cushion — the 0% buffer problem**
A pure 1:1 PSM mints at 100% LTV; borrower vaults have a 90% liquidation buffer, the PSM has **zero**. A 20% INF crash on 100 INF backing 10,000 stablecoins → backing worth $8,000 vs. $10,000 owed → **$2,000 unbacked shortfall** on redemption. The hybrid cushion solves this: the 50% fee share accumulates a PSM Reserve buffer during good times, and the `R_psm < 1.0` trigger (below) routes SYR revenue to heal any shortfall — without touching the borrower-reward pool's peacetime flow.

**The PSM Reserve (separate component)**
Standalone pool independent of the SYR and the Redemption Reserve. Holds INF/pINF deposited by arbitrageurs during upper-peg expansion; exists solely to back stablecoins minted through the Direct Minting Window. Replenished when `R_psm < 1.0` triggers a diversion of incoming protocol revenue to restore 100% backing. This quarantine is what keeps short-term upper-peg arbitrageur activity from freezing long-term borrowers' rewards after a crash.

**PSM Solvency Ratio (`R_psm`)**
```
         P_INF × Q_psm
R_psm = ───────────────
             S_psm
```
- `P_INF` = current market price of INF (via Pyth/Switchboard oracle).
- `Q_psm` = total INF physically held in the PSM Reserve.
- `S_psm` = circulating supply of stablecoins minted specifically through the PSM upper-peg window.

| State | Condition | Behavior |
|---|---|---|
| **Solvent** | `R_psm ≥ 1.0` | Assets cover liabilities. Excess yield can safely bypass this pool. |
| **Undercollateralized** | `R_psm < 1.0` | Balance-sheet hole exists. SYR must intervene: routes revenue to heal (§5.3). |

**PSM Reserve ceiling (`C_psm`)**
```
C_psm = S_psm     (100% backing)
```
Reached when asset value inside the Reserve equals 100% of PSM-minted stablecoin supply. When `R_psm ≥ 1.0`, the PSM Deficit is hard-zeroed and the SYR redirects revenue elsewhere. If INF appreciates beyond `C_psm` (`R_psm > 1.0`), the SYR skims excess into the Redemption Reserve (§5.4) or Borrower Overflow (§6).

Cross-ref — excluded alternatives in App B. *(TBDs: upper-peg trigger price App A #9; PSM overflow routing App A #10; window freeze on unhealed buffer App A #11.)*

### 5.6 Stability Pool (vault insolvency, Tier 2)
Funded by the SYR's pro-rata allocation (§5.3). **Never touches the bonding curve** — this insulates curve pricing from mass liquidations (see excluded alternatives App B).

**Composition — stablecoins, not LSTs**
The Stability Pool holds the protocol's **native stablecoins**, not raw LSTs, so it earns **no organic staking yield**. The pool's own capital stock grows from two sources only:
1. **Liquidation proceeds** — the pool burns its stablecoins to wipe bad vaults and acquires the seized pINF at an 8% discount, growing its net asset value below the DEX market price.
2. **SYR top-ups** — revenue funneled in by the pro-rata allocation whenever the pool sits below its target cap.

**Debt-relative target cap (`C_sp`)**
```
C_sp = D_G × K_sp     (~25% TBD — v1 candidate)
```
- `D_G` = Global Protocol Debt (total vault minted stablecoin).
- `K_sp` = **Liquidation Risk Coefficient**, derived from historical SOL drawdowns (e.g., May 2021, Nov 2022 FTX collapse): what % of the loan book crosses 90% LTV in a black-swan 40% drop.
- Scales fluidly with total protocol debt. The debt-relative cap ensures every generation of borrowers pays a proportional amount for the security it consumes: when the protocol is small ($1M debt → $250k cap), early borrowers fill it quickly and excess yield unlocks to erode their debt; as new users join ($10M → $2.5M cap), new vaults' yield funds the expanded margin. Calibration requires historical SOL price-drawdown analysis (§D). *(TBD — max INF drawdown % for 60-min window — App A #13.)*

**Liquidation mechanics**
1. A vault's LTV breaches the fixed max ceiling (indexed to INF floor price — §2.4).
2. Liquidation bot triggers the contract.
3. Pool **burns its stablecoins** to wipe the bad debt.
4. Pool **takes the seized pINF collateral** and hands it to liquidators at a **permanent 8% discount**.
5. Bonding curve pricing stays completely insulated.

**Liquidator income sources**
Anyone holding stablecoins in the Stability Pool — outside liquidity providers, or CDP vault users who deposit their borrowed stablecoins there for extra yield instead of using them outside the system — earns income on that deposit from two sources:

| # | Income source | Mechanism |
|---|---|---|
| 1 | **Swap-fee revenue share** | A pro-rata share of the protocol's daily bonding-curve swap-fee revenue, distributed to liquidators in proportion to their staked stablecoin positions — continuous, regardless of liquidation activity. |
| 2 | **Liquidation margin** | Seized pINF is offered to participating liquidators at a permanent 8% discount; they realize the spread when the market stabilizes. |

**Withdrawal lockup**
- **Withdrawal lockup:** 3–7 days, to prevent capital flight mid-panic.

---

## 6. Borrower Overflow — the Reward Tail

### 6.1 What it is — the self-paying loop (Path A)
Borrower Overflow is the reward arm of the allocation engine — Path A of §5.3. In peacetime, once every pool is at ceiling, the true surplus of protocol revenue overflows toward borrowers as the self-paying loop: revenue is directed back at the borrowers' own debt. The surplus is **released over a window, not paid out instantly** — see §6.5 for the pacing rule that guards both peacetime benefit and crisis-defense.

### 6.2 When it activates — gating (→ §5.3)
Fully governed by the deficit-weighted allocator in §5.3: Borrower Overflow is active only when `W_Total = 0` (all four pools at/above ceiling). Any deficit (`W_Total > 0`) freezes it to 0% and splits revenue across the endangered pools until they heal — see Path A/B in §5.3. In addition, the **release** of already-earned surplus also freezes during triage: even surplus accrued earlier stops flowing to borrowers until `W_Total` returns to zero (the Two-Tiered Static Floor, §6.5).

### 6.3 Distribution weight — Dollar-Days of Debt (`Debt × maturity_factor`)
In peacetime, released capital distributes via a single combined weight per vault,
measured in **Dollar-Days of Debt** — the size of the debt multiplied by how long it
has been held:

```
Vault share ∝ Debt × maturity_factor
                     ↑ Dollar-Days of Debt (Sybil-proof by construction)
```

**maturity_factor (the metric that sets a borrower's share)**
```
maturity_factor = clamp( hours_active / 336, 0, 1 )     (0 at day 1 → 1 at day 14)
```
- Scales linearly from **0% at day 1** to **100% at day 14** of an active, healthy loan.
- **Anti-mercenary:** short-term capital and flash-loan borrowers earn little to no
  overflow until they hold a healthy loan for two weeks.
- **Anti-Sybil / anti-wash-borrowing:** the weight is a function of **dollars × time**,
  not account count. Splitting capital across thousands of fake accounts yields zero
  mathematical advantage, and Solana's per-account rent makes it worse than useless.

**Why Debt × maturity_factor (final KPI decision).** This settles the earlier open
`Debt × RHS × LW` sketch:
- **RHS (Risk Health Score) dropped.** A low-LTV vault earns a larger per-dollar share;
  but a vault that survives is not one that needs subsidising — vaults that are
  liquidated are gone and receive no overflow anyway. Actively weighting only the
  healthy survivors' health adds compute for little differentiation, and the maturity
  term already rewards the responsible borrower more simply.

**App A #3 — Loyalty Weight resolved.** The old duration-locked counter is replaced by
`maturity_factor`, which accumulates linearly to 100% over 14 days. The open question —
does a partial paydown reset the clock? — is **resolved**: the clock accumulates while
the loan is healthy and is **not** reset by a partial paydown.

| Profile | Overflow share |
|---|---|
| Long-held + large debt | Highest — many dollar-days |
| Long-held + small debt | Moderate |
| New short-term + any debt | Small — maturity not yet earned |
| < 14 days | Scales with maturity_factor (0–100%) |

Position size scales the absolute share without changing the per-dollar treatment.
Settles through the **Lazy Global Reward Index** (§7.4).

**Sybil-resistance argument.** Because every vault's weight is its own dollar-days,
forging thousands of fake accounts to claim more overflow earns the attacker nothing —
the total dollar-days is conserved regardless of how it is split, and Solana account
rent makes fragmentation net-negative.

**v2 candidate — the 90/10 bonus split (NOT modeled in v1).** A future extension could
carve **10%** of the pot into a **"Systemic Risk Grand Rebate"**: a bi-weekly single-winner
draw whose tickets are proportional to each vault's share of the 90% stream, rewarding
the largest actual risk carriers and acting as an engagement hook. It is out of v1 scope
(keeps v1 professional and simple) and recorded here as a candidate, not a commitment.

### 6.4 Effects — negative net rate & time-to-repayment
- Peacetime overflow offsets the nominal rate → a **Net Effective Rate** and implicit time-to-repayment clock per vault. On healthy, long-tenured vaults the net rate goes **negative** and principal shrinks automatically.
- A vault breaching the max LTV ceiling (independent of SYR state) triggers Stability Pool liquidation (§5.6).

### 6.5 Release pacing — Two-Tiered Static Floor

Borrower Overflow is released **gradually**, never dumped all at once. The whole self-paying loop is a *rolling stream based on timestamps*: the protocol tracks how much surplus is earmarked for borrowers but not yet released (`B_ovf`, on the shared Protocol Global State account — §7.5), and meters a fraction of it into the reward ledger each crank.

**Two-tiered state switch (binary), gated on the existing system-health metric `W_Total`** — no new health metric, no oracles:

| State | Condition (`W_Total`) | Release behavior |
|---|---|---|
| 🟢 **Peacetime** | `W_Total = 0` (all pools at/above ceiling) | Release `B_ovf ÷ release_window_peacetime` (72 h = 3 days) per crank — a smooth linear trickle, low capital drag |
| 🔴 **Alert** | `W_Total > 0` (any pool below ceiling) | **Literal freeze** — release drops to **0**. Surplus continues to accrue into `B_ovf`, but nothing flows to borrowers until triage clears |

**Lazy evaluation** (mirrors §7.4): the release is computed only when the crank runs and applied only when a user interacts with their vault. No per-vault loops, no user-facing claims — constant O(1) work per crank and per user tx.

**Catch-up on recovery:** while the tap is frozen, `B_ovf` keeps growing (surplus still accrues into the pending balance), so when `W_Total` returns to zero the pending pool is larger and resumes trickling at the peacetime rate — recovery of unreleased surplus is automatic, no special accounting.

> **Why a paced release.** Two independent clocks (the thesis in Component A): revenue refills continuously, but market shocks arrive suddenly. If all accrued surplus were dumped the instant a pool crosses its ceiling, a fragile recovering system could face a sudden outflow right when its defenses are weakest. A slow, metered release — and a hard freeze in triage — keeps borrowers rewarded in peacetime while never letting a reward tail outpace the treasury's defensive resilience. *(Both window values 72 h / freeze are fixed v1 constants, not swept parameters.)*

### 6.6 Refund lifecycle — the mint fee as refundable deposit

The one-time mint fee (§4.1) is **not a cost** — it is a refundable self-insurance deposit. The protocol consumes it only for *actual defense consumed*, returning the rest to the borrower. Two return channels combine:

**Channel 1 — pro-rata distress refund (exit-timed).** At loan close, the unused portion of the mint fee comes straight back. The amount consumed reflects real distress, not loan duration:

```
refund = mint_fee × (1 − distress_hours / distress_refund_window_hours)
```

- **Flat-fraction-per-distress-hour consumption (v1, preferred — choice iii):** a fixed slice of the fee is consumed for each hour the shield is actually bleeding (`W_Total > 0`); in calm hours nothing is consumed. Simple, cheap.
- **EVT-per-exposure consumption (v2 backup — choice ii):** each hour charges `fee × (loan × EVT_rate × market_stress)`, so exposure size and stress severity both matter. More precise, more compute.
- `distress_refund_window_hours` = 336 (14 days) — a loan held through 14 consecutive distress hours forfeits the fee; a loan under no distress gets it all back.

**Channel 2 — the existing gated overflow stream.** In peacetime, the paced overflow (§6.5, Dollar-Days distribution §6.3) continues to return genuine protocol surplus on top — the self-paying loop.

**Fairness across tenures:** this is the "fund your own defense" rule — a borrower pays only for the defense actually consumed while their loan was open. It is deliberately tenure-agnostic: a calm whale who holds 8 weeks consumes little and is refunded almost everything; a borrower who holds through a 3-day crash consumes a meaningful slice. Short-tenure borrowers under 2 weeks are not special-cased — their refund is whatever distress they actually consumed.

**Liveness rule (bounded subsidy):** if a borrower's full mint fee has been refunded, they hold the loan onward at only the 0.1% maintenance stream — the deposit buy-back is capped, never a permanent zero-cost loan.

*(Dynamic risk-pricing of the mint fee — scaling it up/down by loan size and current defense state to prevent fully-paid-off loans from freeloading on latecomers' fees — is a deferred downstream design, tracked in TODO.md Phase 7.)*

---

## 7. Automation Premium (+1.50%) & Crank Architecture

### 7.1 Purpose & budget — funds the hourly crank
**Status: KEPT.**
- **Purpose:** funds the hourly background crank / compute costs ("Protocol Operating Buffer").
- **Excess** (beyond actual crank costs) is recycled into the Protocol Treasury (and onward to pools / borrower overflow via the pro-rata allocation, §5.3).
- Applies to the single global pool regardless of which rate mechanism is chosen (§3).

### 7.2 Incentivized open crank (no Solana cron)
Solana has no native cron jobs. Instead of running a private server, the hourly state update is an **open, permissionless, incentivized** instruction:
1. **Trigger:** anyone (MEV bots, keepers, searchers) can call `update_protocol_state` on-chain.
2. **Rule:** the program checks the slot timestamp — if `current_time >= last_crank_time + 1 hour`, the tx succeeds; otherwise it fails immediately to prevent spam.
3. **Payout:** the successful caller is instantly paid a small slice of SOL from the +1.50% premium collected that hour.
4. **Result:** MEV bots compete in micro-seconds to run the protocol's hourly updates for guaranteed, risk-free profit. The "cron" is outsourced to the free market.

### 7.3 Crank runs the SYR allocation
Each hourly Crank turn executes the SYR's full allocation cycle: reads all oracle prices, computes `R_psm`, `S_ratio`, Redemption Reserve balance, calculates the deficit weights and `W_Total`, and routes incoming revenue per Path A or B (§5.3). It also evaluates the circuit breaker and freezes/unfreezes minting accordingly.

### 7.4 Lazy Global Reward Index
Looping thousands of vaults every hour to distribute tokens would break Solana's transaction size and compute budget. Instead a lazy distribution ledger (MasterChef-style):
- The protocol maintains a single global state variable: the **Global Reward Index (`I_G`)**.
- When the hourly crank runs, it calculates the **released** Borrower Overflow for the hour (the metered fraction of `B_ovf` per §6.5 — zero in triage, the linear trickle in peacetime) and adds it to `I_G` (weighted by each vault's `Debt × maturity_factor` dollar-days).
- Individual vaults are untouched by the crank. Each vault stores its own `last_applied_index`.
- When a user interacts with their vault (deposit, borrow, repay), the program calculates accrued rewards in that single slot: `pending = (I_G − vault.last_applied_index) × vault.weight`, applies the debt erosion, and updates the vault's index. The user pays the minor compute fee only when actively using the protocol.

### 7.5 Unified State Account
A single `ProtocolGlobalState` account holds total debt, the global reward index, all four pool balances, and the deficit-weight state — minimizing Rust boilerplate, account-validation logic, and compute costs. The entire hourly revenue routing executes in a single lightweight Solana transaction slot.

---

# Appendices

## Appendix A — Open Design Items

| # | Item | Status | Direction |
|---|---|---|---|
| 1 | **Interest rate mechanism** (§3) | OPEN | (A) Oracle-tracked market rate + 1.50% premium *(leading)*; (B) Protocol-set; (C) Hybrid. TWAR included for Option A. |
| 2 | **PSM (Peg Stability Module)** | **RESOLVED** | Hybrid Native-LST PSM with curve insulation + pro-rata healing (§5.5). USDC, pure-RAI, and pure-LST variants excluded (App B). |
| 3 | **Overflow distribution clock** | **RESOLVED** | `maturity_factor` (Dollar-Days of Debt) replaces the old Loyalty Weight: linear 0→100% over 14 days, not reset on partial paydown (§6.3). |
| 4 | **Interest rate hard floor / elastic ceiling** | TBD | Minimum nominal rate for bear-market solvency; max cap to prevent debt-growth outpacing the crank. Deferred to simulation (§D). |
| 5 | **Pro-rata deficit-weight parameters & ceilings** | TBD | `K_red` (~20%), `K_sp` (~25%), α exponents, and the deficit formulas are v1 candidates pending simulation (§5.3). |
| 6 | **Risk coefficients `K_red` & `K_sp`** | TBD | Require historical SOL drawdown + DEX redemption-volume + LST de-peg data collection before calibration (§5.4, §5.3, §5.6). |
| 7 | **SOL-volatility trigger (v2)** | DEFERRED | Pre-emptive overlay on the deficit-weight model. Noted for v2 (§5.3). |
| 8 | **Circuit breaker threshold & scope** | TBD | `W_Total > 0.80` is v1 candidate; which operations it freezes (new minting only? withdrawals?) pending simulation (§5.3). |
| 9 | **Upper-peg PSM trigger price** | TBD | What stablecoin price (e.g., $1.01 / $1.02) opens the Direct Minting Window? (§5.5) |
| 10 | **PSM overflow routing** | TBD | When `R_psm > 1.0`, does excess route to Redemption Reserve, Borrower Overflow, or split? (§5.5) |
| 11 | **Direct Minting Window freeze on unhealed buffer** | TBD | Should the window freeze when `R_psm < 1.0`? (§5.5) |
| 12 | **SYR vault-lock during Emergency Solvency** | TBD | Should the SYR block borrowers from closing vaults while `R_psm < 1.0`? (§5.3) |
| 13 | **Max INF drawdown % for 60-min window** | TBD | Max SOL/LST drawdown the protocol must withstand in 60 minutes — drives `K_sp` calibration (§5.6, §D). |
| 14 | **Redemption Reserve peacetime baseline** | TBD | Baseline % allocation to Redemption Reserve during peacetime to ensure a healthy floor for lower-peg defense (§5.4). |
| 15 | **Deficit-weight scaling curve calibration** | TBD | Whether α = 2 for the Stability Pool (and α = 1 for others) is the right exponent set, or whether curves need different shapes — resolved via simulation (§5.3, §D). |

## Appendix B — Excluded Alternative Architectures

Alternative approaches evaluated and ruled out — listed to prevent regression:

| Mechanic | Status | Reason |
|---|---|---|
| **Bonding-curve-handled liquidations** | PERMANENTLY EXCLUDED | Liquidations route to the Stability Pool, never the curve. Dumping seized pINF into the curve under mass liquidation would crush curve pricing faster than real INF falls, creating uncovered bad debt and collapsing the peg. |
| **Pure Polaris (global-rate-only, no Stability Pool)** | RULED OUT | Bonding curve cannot survive a mass liquidation storm alone. |
| **Pure algorithmic (Terra/UST-style)** | RULED OUT | Uncollateralized dual-token mint/burn; death spiral under panic. |
| **Rate-scaled / dynamic LTV** (low rate = 75%, high rate = 90%) | DROPPED | Rates do not drive LTV; LTV governs only liquidation triggering. |
| **"Undercut Kamino's headline rate by 0.5%" framing** | REJECTED | Sovereignty thesis — nominal rate irrelevant (recycles to SYR); net value is what matters. |
| **Hard Asset PSM (USDC-backed)** | REJECTED | Breaks "sovereign minting engine" identity — centralized fiat liability with freeze-key risk. |
| **Pure dynamic yield-shifting (RAI-style)** | REJECTED | $5M imbalance takes ~2.5 years to heal via ~$5.5k/day yield; too slow for Solana. (RAI itself: ~$1M cap, dead.) |
| **Pure Native-LST PSM (no hybrid cushion)** | REJECTED | 1:1 with zero buffer — 20% INF crash = immediate balance-sheet hole with no healing. (MakerDAO pivoted to USDC for this reason.) |
| **Sequential (priority-list) crisis routing** | REJECTED | Under 3-front black swan, 100% to one pool ignores the other fires. Replaced by pro-rata (§5.3). |

## Appendix C — Security Risk Register

Identified attack vectors and structural risks to resolve before/with simulation (§D). None block v1; all must be stress-tested.

### C.1 Oracle latency / crash exploits
- **Risk:** During Solana network congestion, Pyth oracle updates can lag minutes. If SOL is crashing but the feed lags, bots mint stablecoin against overvalued collateral and exit before the oracle updates — leaving unbacked bad debt.
- **Mitigation in v1:** TWAR (§3) neutralizes rate-feed manipulation. Staleness checks / max-deviation circuit breakers on price feeds still needed for LTV/liquidation logic and for `R_psm` / deficit-weight calculations.

### C.2 Rogue validator / LST-hack bleed-through
- **Risk:** If one LST in the Sanctum INF basket is hacked or admin keys compromised, that token drops to zero, bleeding into CDP collateral valuation.
- **Action:** Verify Sanctum INF's individual-token-default handling. Confirm a single LST failure cannot cascade into vault liquidations.

### C.3 Economic front-running of the hourly crank
- **Risk:** Because the crank is open, bots see the tx in mempool before execution. If the next crank triggers triage, a bot can front-run by paying down debt / exiting a millisecond before the lock — leaving slower retail users to absorb the sudden reward loss.
- **Mitigation:** TBD — candidate approaches include commit-reveal, crank randomness, or throttled state transitions.

### C.4 Treasury liquidity crunch
- **Risk:** Protocol assumes liability for Redemption Reserve and PSM Reserve payouts. If mass redemptions / PSM-heal demands hit faster than staking yield + swap fees replenish, the treasury may lack cold liquidity to honor obligations.
- **Action:** Simulate cash-flow latency — incoming yield/fees vs. sudden redemption + PSM-heal drain (§D, Vector 2).

### C.5 pINF curve de-peg under existential crisis
- **Risk:** In an existential crisis the bonding curve could swing wildly, discounting pINF sharply.
- **Mitigation in v1:** The INF-floor LTV indexing rule (§3.4) insulates liquidation logic from curve noise. Extreme scenarios still need stress-testing.

### C.6 Stablecoin swap dependency (centralized stablecoin freeze-key risk)
- **Risk:** Holding the peg requires deep native-stablecoin ↔ USDC/USDT liquidity. USDC/USDT are centrally managed with freeze keys — a regulatory freeze on the pool's USDC would break the pair and the peg.
- **Cross-ref:** PSM design avoids holding USDC inside the protocol (§5.5, App B); external DEX liquidity still depends on it.

### C.7 The 3-front "DeFi Doom Loop"
- **Risk:** A black-swan SOL crash bombs all three defensive fronts simultaneously: (1) PSM Reserve asset value drops (`R_psm` crashes); (2) vaults breach 90% LTV and the Stability Pool drains; (3) panic selling drives peg below $1.00 and the Redemption Reserve depletes.
- **Mitigation in v1:** Pro-rata proportional shifting (§5.3). SYR computes deficits for all three pools simultaneously and splits revenue across every endangered pool, weighted by severity. The Stability Pool's `α_sp = 2` exponent soft-throttles its deficit (`x² ≤ x` for 0–1), so it claims a **smaller** share than a linear pool at the same shortfall — it does not dominate liquidation defense. Whether this throttling is the right shape is an open calibration question (§5.3, §D).

### C.8 PSM undercollateralization on market crash
- **Risk:** Stablecoins minted through the upper-peg Direct Minting Window are backed 1:1 with zero buffer. A 20% INF crash leaves the PSM Reserve undercollateralized — unhealed, this collapses the floor peg on redemption.
- **Mitigation in v1:** The hybrid yield cushion. The 50% fee share accumulates a PSM Reserve buffer during good times; the `R_psm < 1.0` trigger routes Treasury revenue to heal the shortfall (§5.5). Critically, healing draws from the Treasury's general distribution (reaches borrowers only in peacetime), so the borrower-reward pool is not directly polluted by arbitrageur activity.

## Appendix D — Modeling & Simulation Framework

> Modeling precedes development. On Solana, changing program architecture after writing Rust/Anchor is painful and expensive. Find flaws on a whiteboard / in a Python script before a multi-million-dollar audit.

### Simulation engine — four sequential states
Track four core states across hourly blocks over a 30-day crash simulation:
```
[ INPUT PARAMETERS ]               [ SIMULATION ENGINE ]
 • SOL / INF price                  📉 State 1: Market Drawdown     (e.g., 40% SOL drop in 3h)
 • Total minted stablecoins         🔄 State 2: SYR Pro-Rata Split   (routes revenue to PSM/Redemption/Stability)
 • Pool safety coefficients         🛡️ State 3: Peg Defense          (drains Redemption/PSM Reserves)
 • K_red, K_sp, α exponents         💰 State 4: Borrower Overflow    (debt erosion via Dollar-Days, peacetime only)
```

### Reference simulator (standalone files)
The reference implementation lives in standalone files alongside this doc — **`simulator.py`** (deficit formulas mirror §5.3 exactly, grid-search orchestrator via `itertools.product`, SQLite/CSV output, three run modes: `demo` / `single` / `grid`), **`config.json`** (parameter matrix), **`README.md`** (run guide, output schema, bug-pattern SQL queries). The model and the doc evolve independently; `demo` mode reproduces the doc's worked 3-hour crash example, `grid` writes results to `simulation_results.sqlite3` (per-step `steps` table + per-run `run_summaries` table) and `simulation_results.csv`. Key summary outputs for the mint-fee era: `mint_fee_collected` (upfront defense deposit on the loan book), `distress_hours` (total bleeding hours), `mint_fee_refund_rate` (fraction of the deposit borrowers recover) and the maintenance-stream `revenue_maintenance` (R3).

*Note on v1 candidates:* the parameter matrix below lists the untested numeric v1 values. They are not "resolved" parameters — the whole point of the grid search is to find where they break.

### Parameter matrix — what to test & why

| Parameter | Range to test | DeFi logic / why |
|---|---|---|
| **Time step interval** (`time_step_minutes`) | **Fixed at hourly** (60 min) for v1 tuning | **Deferred:** the grid currently tests the hourly regime only. `time_step_minutes` has been removed from the parameter sweep (it was inert — not wired into revenue). Once hourly params are settled, re-enable it to verify the same parameters hold when the STEP represents minutes or days (requires scaling revenue per step). See "Future: other time frames" below the table. |
| **Staking yield** (`staking_apy`) | [0.04, 0.065, 0.09] | Yield engines dry up during bear markets or intense unstaking. Test if the router can still heal deficits if base LST yield drops to its historical floor of 4%. |
| **Base swap volume** (`volume_base`) | [$0.5M, $2M, $8M, $30M] per day | The base level of pINF curve swap volume; fee revenue = volume × 0.3%. Swept as a *level*. |
| **Volume behavior** (`volume_behavior`) | `spike` \| `flat` \| `freeze` (scenario) | What volume does **during** the crash. `spike` = panic churn (fees rise, optimistic); `flat` = neutral; `freeze` = liquidity dries (fees collapse ~5%, most conservative — the regime results are judged under). |
| **Market rate base** (`market_base_rate`) + crisis rise | scenario | Oracle-linked baseline that tracks the borrowing environment; varies over the run (rises during crisis). A borrower-cost/scenario input — **no longer a defense-stock revenue source** (that role is the one-time mint fee). |
| **One-time mint fee** (`mint_fee_pct`) | Fixed v1 candidate 1.0% (EVT/ES final calibration) | The upfront fee charged at loan origination that pre-stocks the Treasury shield; EVT/ES is the final calibration method. Not a grid axis in v1 (no new sweep dimensions) — evaluated as a constant until the coupled parts converge. |
| **Maintenance stream** (`maintenance_rate_pct`) | 0.1% (fixed) | Thin ongoing stream covering long/forever-loan operating costs; not a defense stock. |
| **Distress refund window** (`distress_refund_window_hours`) | 336 h (fixed) | Window over which the mint-fee deposit is consumed during distressed hours (§6.6); loan under no distress gets the full deposit back. |
| **Market rate oscillate amplitude** | scenario | How far the market rate rises during the crash window. |
| **Arbitrageur slippage / behavior cutoff** (`arb_threshold`) | [0.003, 0.005, 0.015, 0.03] | Arbitrageurs won't defend the peg if gas + slippage cost more than profit. 0.03 simulates a fragmented, high-slippage market where arbitrageurs refuse to step in until the stablecoin falls to $0.97. |
| **Liquidation execution latency** (`liquidation_delay_steps`) | [0, 1, 3, 6] | During extreme liquidations, Solana can experience deep RPC congestion. A delay of 3–6 steps simulates liquidation bots blocked for minutes/hours, allowing undercollateralized vaults to sit un-liquidated while prices slide. |
| **Stability Pool target cap** (`k_sp`) | [0.15, 0.20, 0.25, 0.35] | Sweet spot where protocol stays fully secure without over-allocating capital and stripping long-term borrowers of debt-erosion rewards. |
| **Redemption Reserve target cap** (`k_red`) | [0.10, 0.15, 0.20, 0.30] | Sufficient lower-peg defense vs. borrower reward preservation. |

**Future: other time frames.** The grid currently models the **hourly** regime only. To later test whether the chosen parameters also hold at minute or day granularity, re-enable `time_step_minutes` as a swept parameter *and* wire it into revenue scaling (per-step revenue must scale with the step's real duration — `revenue × time_step_minutes / 60`). Deferred until the hourly parameters are settled, to avoid multiplying grid cost before they converge.

### Three bug patterns to spot in the results database
Once the database is populated with thousands of rows, look for these classic failure modes via basic SQL filtering:

1. **The "Too-Slow-to-Heal" Loop** — `system_insolvent = False` but `W_Total > 0` for > 48 consecutive hours. Hard-coded caps too low to generate enough defensive traction; borrower rewards frozen too long, destroying retention.
2. **The "Front-Running" Leak** — Redemption Reserve empties *before* the Stability Pool's first liquidation. Linear vs. exponential scaling mis-weighted; over-defends internal liquidations while the open-market floor peg collapses.
3. **The "LTV Trap"** — system breaks despite a slow asset-price drop. Slow time-step + high liquidation latency lets bad debt compound quietly without triggering dynamic allocations.

### Four modeling vectors

| Vector | Question to answer |
|---|---|
| **1. Liquidity capture velocity** | If a baseline split yields ~8% Stability Pool APR, how much capital stays? If an emergency pro-rata tilt spikes APR to ~45%, how many slots before external capital arrives? |
| **2. Core drawdown threshold** | Worst case: 50% SOL flash crash in 2 hours. Calculate debt volume entering >90% LTV liquidation zone, Stability Pool burn rate, whether panic-exit fees (~0.3%) replenish SYR revenue faster than redemptions + PSM drain it. |
| **3. Borrowing disincentive floor** | At what net effective rate do borrowers start leaving? If nominal is 6% and triage drops overflow to 0%, net shifts from −4% to +6%. Model the self-de-risking rate. |
| **4. Pool drain / heal dynamics** | Track all four pool balances across the full crash-and-recovery cycle. Validate that pro-rata deficit weights and circuit breaker behave correctly under sustained multi-front stress. |

### Historical data prerequisites
Before calibrating `K_red`, `K_sp`, and the α exponents, collect:
- **SOL price volatility vectors** — 1-min and 1-hour price data during major liquidation events (May 2021, Nov 2022 FTX, Aug 2024). Maximum velocity of price drops → liquidation-bot execution requirements.
- **DEX liquidity depth / slippage** — Jupiter routing logs for $1M / $5M / $10M stablecoin swaps → Redemption Reserve sizing against whale exits.
- **LST de-peg history** — Sanctum INF component LSTs' historical SOL-discount deviations during mass panic → Stability Pool sizing to absorb liquidations even if pINF discounts.
- **Stablecoin bank-run redemption volumes** — historical peak panic redemption % of circulating supply across major de-peg events → calibrate `K_red`.

**Calibrating `treasury_buffer_multiplier` — Extreme Value Theory / Expected Shortfall (EVT/ES).** The over-provisioning multiplier (v1 placeholder **3.0**, §4.1) should be set with a fat-tail-aware method, not a guess. Standard VaR assumes a normal distribution, which underestimates the deep tail that black swans occupy. **Extreme Value Theory (EVT)** models only the extreme tail of the LST-collateral return distribution and feeds **Expected Shortfall (ES)** — the *average* loss beyond a chosen confidence level — to compute the capital floor the Treasury must hold to survive a catastrophic cascade.

- The confidence level is a **deliberate solvency/opportunity-cost dial**: a higher ES level (e.g. 99.9%) demands a larger reserve and more locked capital, but is safer; a lower level (e.g. 99.5%) locks less but covers less. Pick the level the simulation shows keeps the system solvent at the least capital drag — not a fixed decree.
- The naive 3x ("survives ~66% drop") is a **place-me pointer to this method**, not the final value. EVT replaces a blind guess with a number actually anchored to the protocol's solvency target.

(Monte Carlo extension: wrap the hourly loops in a function feeding random % moves from a standard distribution to measure auto-recovery time from catastrophe.)