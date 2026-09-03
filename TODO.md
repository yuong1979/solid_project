# CDP Stablecoin Protocol — Rolling TODO Checklist

Master rolling checklist for the CDP Stablecoin Protocol cleanup. Process through in sequence; check boxes off as completed. This carries across sessions — `context-dump` brings the conversation, this file carries the state. Phases are informational groupings, not gates — you may stop anywhere and resume at the next unchecked box.

Last updated: 2026-08-23 (locked revenue/rate/overflow model; Phase 5, 6 added)

**Session hand-off:** `.claude/context-dump-latest.md` carries the latest session's conversation. Next session: read it first, then resume from the first unchecked box below.

---

## Phase 0 — Finish current walkthrough (IN PROGRESS)

- [x] Teach `W_Total` to user (last formula; anchoring drill completed — W_Total = D_psm + D_sp + D_red = the pro-rata denominator; =0 → Path A peacetime, >0 → Path B triage, >0.80 → circuit breaker).
- [x] Finish error scan of spec §1–§7 + Appendices for more math/prose inconsistencies — DONE (α=2 bug found + fixed in Phase 1; no other math/prose bugs surfaced in scan). Keep the plain-English-walkthrough method while carrying this forward.

**Continue-from:** ceilings 1–3 done, deficits 4–6 done, exponent/alpha lesson done. Formula walkthrough method: plain-English word-reading (e.g. "R_psm = Price of INF × Quantity held ÷ Supply printed") + one-line rule + concrete pretend-numbers example.

---

## Phase 1 — Bug fix: §5.3 α=2 prose (DONE 2026-08-23)

- [x] Reworded `cdp-stablecoin-spec-v3.md` §5.3 rationale (line ~239) + worked-example narration (line ~282) + App C.7 (line ~548): squaring now correctly described as *soft-throttling* the Stability Pool (x² ≤ x → deficit 0.4→0.16, share 66.7%→44.4%, money shifts to Redemption $5,556 vs SP $4,444) instead of "dominating."
- [x] Ran `python3 cdp-stablecoin-protocol/sync_check.py` — gate green (0 errors; 5 pre-existing TOC/pointer warnings unrelated). No mirror changes needed (overview/glossary already factual on α).

**Result:** α=2 kept; the sweep (old Phase 3) still decides whether SP should be throttled or prioritized.

---

## Phase 2 — Extend sync_check.py with formula-match guard (DONE 2026-08-23)

- [x] Added **Check G** to `cdp-stablecoin-protocol/sync_check.py`: shape-matches spec §5.3 deficit formulas ↔ `simulator.py` via a symbol map that canonicalizes both notations to a shared shape (`max(0,1-R)^LIN`, `max(0,(K-S)/K)^SP`, `max(0,(C-RR)/C)^LIN`).
- [x] Enforces the α-family separation (PSM+Redemption→linear family; Stability Pool→SP family) — the structural invariant the α=2 fix relies on.
- [x] Added `--selftest` mode proving the guard fires on deliberate mismatches (SP keyed to linear alpha, Red keyed to SP alpha, etc.); gate stays green (0 errors, 5 pre-existing warnings).
- [x] Run: `python3 cdp-stablecoin-protocol/sync_check.py [--selftest]`.

**Note:** because the sweep (next phase) re-points α in both files, Check G keeps spec and simulator forced in lockstep while you explore the alpha family.

---

## Phase 3 — Alpha-family sweep (data-driven exponent decision)

- [ ] Move `alpha_sp`, `alpha_psm`, `alpha_red` from `config.json` `protocol_constants` into `parameters` as swept lists (e.g. `[0.5, 0.7, 1.0, 1.5, 2.0]` each).
- [ ] Wire through `simulator.py`: `run_scenario` applies alpha overrides like `k_sp`/`k_red`; include alphas in run labels + summary rows.
- [ ] Add switchable guard overrides (off by default behind config flags): (a) per-crank revenue cap per pool (e.g. ~70%); (b) hard minimum share for a pool < 50% of ceiling; (c) time-escalation (weight rises each hour a pool stays below ceiling). Baseline (guards off) stays comparable.
- [ ] Smoke test `--limit`, then full grid run.
- [ ] Decide exponent set + guard adoption from insolvency rate, `hours_in_triage`, and the three App-D bug patterns.

**Parked sub-decisions (resolve before grid):**
1. Guard defaults — cap %, floor %, time-escalation ramp linear vs squared.
2. Full-grid-run vs capped smoke first (recommend capped).

**Continue-from:** sweep question answered conceptually — full family (all three alphas) is the agreed target for the honest trade-off, isolated single-alpha was the cleaner first experiment. Doc bug (α=2) is fixed in Phase 1 first, so the swept grid re-matches.

---

## Phase 4 — Doc cleanup + readability pass (after data lands)

- [ ] Recalc §5.3 worked example with winning parameters from the sweep.
- [ ] Update Appendix A #15 (record sweep results), decision digest, and glossary/overview/README mirrors; run sync_check gate.
- [ ] Apply readability devices to `cdp-stablecoin-spec-v3.md` — plain-English formula word-readings (validated device: "R_psm = Price of INF × Quantity held ÷ Supply printed"), symbol cheat-sheet table, abbreviation decoder (R=Ratio, Q=Quantity, S=Supply, P=Price, C=Ceiling, K=Coefficient), uniform deficit template, `W_Total` intuition line, unit/`∈ [0,1]` tags for percentages.
- [ ] Manual math review of the final spec — with the Phase 2 guard installed, sync passing means evaluating the spec alone covers every mirror; correctness review is the human judgment step.

**Continue-from:** devices were *validated on-screen* in the tutorial (word-readings + rule + concrete example). Naming complaints logged: C/K/D/S/Q reading unclear, `D_non-PSM` should be `Debt_`-prefixed, `_psm/_sp/_red` suffixes ambiguous vs "debt," percentages lack unit tags. Abbreviation-decoder request came from the user mid-read.

---

## Phase 5 — Workflow & documentation state (LOCKED DECISIONS 2026-08-23)

Housekeeping + stand up the iteration state machine so the optimization loop survives across sessions. User-approved.

- [ ] Delete the nested duplicate folder `cdp-stablecoin-protocol/cdp-stablecoin-protocol/` (untracked stale copy; top-level is canonical). Loses nothing.
- [ ] Drop the stale `MIGRATION-AND-SYNC-PLAN.md` line from `sync_check.py` docstring (file is gone; reference is dead).
- [ ] Fold the fixed framework diagram into `cdp-stablecoin-overview.md`: revenue inputs R1–R3 → Protocol Treasury → SYR → 4 pools (PSM Reserve / Redemption / Stability / Borrower Overflow) → drains (redemptions, liquidations, PSM de-peg); overlay W_Total / Path A-B / circuit breaker. Mark INVARIANT: "changes only if the model changes."
- [ ] Create `OPTIMIZATION-LOG.md` state file: one table, one row per experiment (`type`: range vs formula; # / date / param-metrics / range-tried / why / result / accept-reject / notes) + pinned "current-recommended" sheet at top.
- [ ] Bake the session ritual into `AGENTS.md`: read `OPTIMIZATION-LOG.md` + overview + `TODO.md` at CDP session start; *model intact / last decision / where are we*; then iterate.

---

## Phase 6 — Revenue model framework fix + retune (LOCKED DECISIONS)

A **framework** correction (not a knob), then re-run the sweep.

### Locked decisions

**Revenue = 3 always-on sources; no panic-fee bump; no stress uplift:**
- R1 INF staking yield — floor, `vault_debt × staking_apy ÷ 8760`.
- R2 pINF curve swap fees — real fee term `swap_volume × 0.3%` (config `entry_exit_fee_pct 0.003`). Per-trade fee constant; total rises because trade count rises in panic. Not a scalar on yield.
- R3 Recycled vault interest — `vault_debt × borrow_rate ÷ 8760` (net of +1.50%). Always on.
- R4 (50% PSM entry fees), R5 (Automation Premium excess) — deferred / documented-only.

**Rate model:** `market_rate` = oracle baseline that varies over the run (scenario, not a knob). `spread` = swept knob to optimize (too high → borrower cost; too low → weak buffer). Unused spread → overflows to borrowers via §6 / §7.4.

**Overflow mechanics:** immediate debt-erosion via §7.4 Lazy Global Reward Index (accrued hourly to `I_G`, applied when vault next interacts). No payable, no user tx.

**Metrics per run:** defense held (`insolvent`, `final_w_total`, `max_w_total`) AND borrower cost (net-rate / LTV drift, per §6.4 — must become a recorded grid output).

### Work items
- [x] Rewrite `hourly_revenue_for` → `R1 + R2(volume) + R3(market_rate + spread)`. Do NOT touch deficit shapes (Check G).
- [x] Add `borrow_rate = market_rate + spread`; market_rate path (oscillating/crisis-rise) as scenario; `spread` as swept param.
- [x] Add per-run outputs: net-effective-rate (`net_effective_rate`) / LTV-drift proxy (`ltv_drift_proxy`) beside defense metrics.
- [x] Update `config.json`: `spread` in `parameters`; market-rate path + `volume_behavior` in scenario; `volume_multiplier` → real $-volume band `volume_base`.
- [x] Post-sync docs: reframed `+1.5%` → swept crisis-buffer `spread` across overview (lines 6/75/77/100), glossary, spec §4.1 + App D, README. Gate green (0 errors).
- [ ] Smoke `--limit 200`, then full grid under `freeze`, then decide spread + revisit α.

**Open sub-decision (RESOLVED in implementation):**
1. Swept `spread` set → **`[0.005, 0.010, 0.015, 0.020, 0.025]`** (brackets the +1.5% buffer).
2. Market-rate path → **crisis-rise profile**: base `market_base_rate` + `market_crisis_rise` (rises over the crash window, then settles). **Not a random walk.**
3. `volume_base` → **real swap $/day `[$0.5M, $2M, $8M, $30M]`**; `volume_behavior` = `spike | flat | freeze` scenario — **judge results under `freeze`** (most conservative).

---

## Phase 7 — Dynamic risk-priced defense fee (LATER, downstream / Component B)

Deferred from the §6.6 mint-fee refund work (2026-08-28). The refund method is the
self-contained change; this is the downstream follow-on for defense incentives.

- [ ] Revisit: a fully-reimbursed, idle loan is a standing defense liability with no
      ongoing payment → inter-generational free-rider risk ("sitting inside not
      paying, defense fees creep up").
- [ ] Consider making the one-time mint fee *per-loan risk-priced*: EVT base +
      adjustment by loan security/defense state (LTV, size, current shield state),
      so defense is properly incentivized and freeloading loans are repriced.
- [ ] Evaluate interaction with the "fluid dynamic fee" concept (fees drop as the
      vault fills); decide whether it folds into this or stays separate.
- [ ] Model ready only after the mint-fee refund model (§6.6) is validated by sim.

---

## Phase 8 — Model v4 fresh start (recreation)

Fresh start: abandon the current CDP design line (spec-v3, simulator, tuning loop) and rebuild from new ideas.

- [ ] Phase 8-A: Collect ideas/discussions into `cdp-ideas/` .md files
- [ ] Phase 8-B: Inconsistency sweep across the ideas (contradictions, gaps, open questions) — findings before any spec writing
- [ ] Phase 8-C: Archive the current design lineage (`cdp-stablecoin-spec-v3.md`, overview, glossary, OPTIMIZATION-LOG → `cdp-stablecoin-protocol/archive/`). Keep process scaffolding (sync_check, SYNC.md, AGENTS.md rituals), not the old model.
- [ ] Phase 8-D: Draft `cdp-stablecoin-spec-v4.md` from the reviewed ideas with same rigorous documentation discipline (plain-English walkthrough, formula word-reading + rule + concrete numbers)
- [ ] Phase 8-E: Rebuild mirrors to the new model: overview, glossary, README, simulator.py, config.json
- [ ] Phase 8-F: Re-point sync_check.py + SYNC.md to v4; run gate (0 errors)
- [ ] Phase 8-G: Update AGENTS.md session ritual to point at new state files; re-phase TODO.md for post-v4 work

---

## References / context for any session

- Walkthrough method that clicks for the user: plain-English formula reading + one-line rule + pretend-numbers example + "when does x = y" trigger context. Symbols overwhelm; abbreviations must be decoded (R=Ratio, not Reserve).
- Bug: §5.3 rationale "squaring dominates" is false (x² ≤ x). Decision made: fix prose now (approved path).
- Docs: spec `cdp-stablecoin-protocol/cdp-stablecoin-spec-v3.md` is canonical; mirrors = overview, glossary, README, simulator.py, config.json; gate = `sync_check.py` (A–G). Do not run `anchor build`/`anchor test`. Use `python3` in Bash, not `python`.