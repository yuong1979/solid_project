# CDP Stablecoin — Optimization Log

State file for the parameter/formula optimization loop. Read this at the start of
each session (alongside the framework diagram in `cdp-stablecoin-overview.md` and
`TODO.md`) to know where the tuning stands. One row per experiment.

- **Framework (fixed):** see `cdp-stablecoin-overview.md` diagram — R1–R3 revenue → Treasury → SYR → 4 pools → crisis drains. Changes only if the model changes.
- **Live repo:** spec `cdp-stablecoin-spec-v3.md` (canonical); mirrors = overview, glossary, README, simulator.py, config.json; gate = `sync_check.py` (A–G).

## Current recommended parameter sheet

*To be re-confirmed by a full discriminating grid (freeze regime). Current live values (Phase 6):*

- **Revenue model:** R1 + R2 + R3 — staking yield · swap fees (`volume × 0.3%`) · recycled vault interest (`debt × (market_rate + spread)`). **Implemented.**
- **α_sp:** 2.0 (v1 hypothesis; soft-throttle — sweep re-tests)
- **`spread` (buffer):** swept `[0.005, 0.010, 0.015, 0.020, 0.025]` — the +1.5% Automation Premium re-framed as the crisis buffer
- **`volume_base`:** `[$0.5M, $2M, $8M, $30M]` swap $/day
- **`volume_behavior`:** `spike | flat | freeze` scenario — **judge under `freeze`** (most conservative)
- **Market-rate path:** `market_base_rate` + `market_crisis_rise` (scenario; rises over crash window)
- **Circuit breaker:** `W_Total > 0.80` (v1 candidate)
- **Scenario:** drop 0.35 / peak redemption $180k / 72 steps / freeze

## Experiment log

| # | Type | Date | Param / Metric | Range tried | Why | Result | Accept / Reject | Notes |
|---|---|---|---|---|---|---|---|---|
| 1 | scenario | 2026-08-22 | crash size (`total_price_drop_pct` 0.40, `peak_panic_redemption_usd` $500k) | — | Initial spec default | **All 92,160 runs insolvent at step 4** — cumulative redemption demand ($2.4M) > reserves ($2M); crisis too large to ever heal; no parameter spread | **Reject scenario** | Nothing discriminative. α/k-caps never mattered. Diagnosed as scale mismatch, not engine failure. |
| 2 | conduction | 2026-08-23 | `volume_multiplier` single-run sweep | 3 → 1000 | test how much revenue needed to heal | triage only fell 72→44 at vol=1000; final_w → 0 | **Accept direction** | Revealed revenue model ~1000× too small → framework defect (revenue = single yield scalar, no swap-fee term). |
| 3 | framework | 2026-08-23 | Revenue model | 1 term: `vault_debt × apy ÷ 8760 × volume_multiplier` | — | swap-fee + recycled-interest omitted; swap-fee income confuted into a yield scalar | **Reject (fix)** | Phase 6 rewrite → R1+R2+R3; see locked decisions in TODO.md. |
| 4 | scenario | 2026-08-23 | drop 0.35 / redemption $180k | single mid | softer crisis | α_sp start to spread (`max_w_tot` 1.48→0.99); no insolvency anywhere, triage 72h always | **Partial** | Discriminates on `max_w_total` but still too gentle to exercise heal/insolvency patterns. |
| 5 | framework (Phase 6) | 2026-08-23 | Revenue → R1+R2+R3 + spread/market/volume | spread [0.5–2.5%], volume [$0.5M–$30M], 3 behaviors | re-fix revenue model | spike→final_w 0.97 · flat→1.09 · freeze→1.13; spread moves net_eff 4.5–6.5% | **Accept** | Judge under `freeze` (most conservative) |
| 6 | grid (freeze) | 2026-08-26 | Full 460,800-run sweep under `freeze` | all params × 5 spread × 6 α | pick spread + revisit α | 0 insolvent everywhere; `alpha_sp` 0.5→max_w 1.40, 3.0→0.92 (strong); `volume_base` almost no effect (1.189→1.184); `hours_in_triage` pinned 72; spread→net_eff 4.5–6.5% but max_w flat | **TBD (analyze)** | Discriminators: alpha_sp (defense), net_eff/ltv via spread (cost). volume_base null-effect + never-heals need investigation |
| 7 | framework (Component C) | 2026-08-27 | Borrower Overflow release pacing — Two-Tiered Static Floor | — | replace instant overflow payout with a paced release; literal freeze in alert | **Accepted (design)** | §6.5: peacetime 3-day linear trickle (1/72 of `B_ovf` per crank); alert (`W_Total > 0`) literal freeze (release 0). No new pool/account — `B_ovf` sits on existing Protocol Global State. Fixed constants 72h / freeze, not swept. |
| 8 | framework (Component C) | 2026-08-27 | Overflow distribution KPI — Dollar-Days of Debt | — | settle the §6.3 overflow KPI (was `Debt × RHS × LW`, 2 open candidates) | **Accepted (design)** | §6.3: distribute ∝ `Debt × maturity_factor` (Dollar-Days), `maturity_factor = clamp(hours_active/336, 0, 1)`. Drops RHS + LW; App A #3 RESOLVED (clock not reset on partial paydown). Sybil-proof (dollars×time, not account count). 90/10 lottery recorded as v2 candidate, not modeled in v1. Sim unchanged (weight is a per-vault metric, not in the aggregate allocator). |
| 9 | **framework (Component A)** | 2026-08-27 | Treasury asset & over-provisioning reserve | — | answer Component A: what asset does the Treasury hold, and how much reserve? | **Accepted (design)** | **Framework change (diagram touched).** Treasury holds native yield-bearing LSTs; strategic reserve target `T_buf = vault_debt × treasury_buffer_multiplier` (v1 candidate 3x — survives ~66% LST drop). Overflow to borrowers gated on buffer being full. Two candidate gate positions (L1 buffer-gates-overflow only — starting hypothesis; L2 buffer-pre-gates-everything) — a simulation question. Multiplier value also to be swept by sim. Mirror update: §4.1, §5.3 Path A, overview diagram/table, glossary (`T_buf`), config constant, simulator. |


## Reference

- Locked decisions + open sub-decisions (spread set, market-rate amplitude, volume range): `TODO.md` → Phase 6.
- Framework diagram + invariant note: `cdp-stablecoin-overview.md`.