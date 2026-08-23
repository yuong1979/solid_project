# Context Dump: CDP Stablecoin — Phases 0–2 done (α=2 fix + Check G guard), starting Phase 3 alpha sweep

**Date:** 2026-08-23
**Working Directory:** /workspace
**Session Type:** Design review / doc refactor + simulation infrastructure

---

## Goal

Clean up and finalize `cdp-stablecoin-protocol/cdp-stablecoin-spec-v2.md` — a Liquity-V2-style CDP stablecoin design on Solana. Ongoing multi-session effort; the rolling checklist in `TODO.md` (root) is the source of truth for what's next.

## Current State

**Formula walkthrough COMPLETE** — all ceiling/deficit formulas + W_Total + the exponent (α) lesson taught to the user (they're weak on math notation). W_Total anchoring drill completed: W_Total = D_psm + D_sp + D_red = the pro-rata denominator; =0 → Path A peacetime, >0 → Path B triage, >0.80 → circuit breaker.

**α=2 bug FIXED (Phase 1 done):** §5.3 rationale, worked-example narration, and App C.7 all reworded — squaring *soft-throttles* the Stability Pool (x² ≤ x for 0–1, deficit 0.4→0.16, revenue tilts to Redemption $5,556 vs SP $4,444) instead of "dominating." α=2 kept; the sweep decides whether SP should be throttled or prioritized.

**Check G added to sync_check.py (Phase 2 done):** machine guard that shape-parses spec §5.3 ↔ simulator.py deficit formulas via a symbol map into canonical shapes (`max(0,1-R)^LIN`, `max(0,(K-S)/K)^SP`, `max(0,(C-RR)/C)^LIN`). Enforces the α-family separation (PSM + Redemption → linear family; SP → SP family). `--selftest` flag proves it fires on deliberate mismatches. Gate: 0 errors (5 pre-existing warnings).

## Files involved

- `/workspace/cdp-stablecoin-protocol/cdp-stablecoin-spec-v2.md` — canonical design (§5.3 = decisions engine / deficits); mirrors = overview, glossary, README, simulator.py, config.json
- `/workspace/cdp-stablecoin-protocol/sync_check.py` — consistency gate (now A–G), Check G = formula-shape parity
- `/workspace/TODO.md` — rolling 4-phase checklist (Phases 0–2 done)
- `simulator.py` / `config.json` — simulation + grid config; alphas currently hard-coded as constants
- `.claude/context-dump-latest.md` — this file

## Decisions made (this session)

- **Phase 0 done:** error scan found only the α=2 bug (no other math/prose inconsistencies). Error-scan box checked.
- **Phase 1 done:** α=2 prose fixed in spec + App C.7; sync gate kept green (0 errors).
- **Phase 2 done:** Check G added to sync_check.py + `--selftest`; gate green, selftest PASS.
- **Phase 3 scoping agreed with user:**
  - Sweep **only `alpha_sp`** (the contested one) — keep `alpha_psm`/`alpha_red` fixed at 1. User noted the three pools don't all fire together; the real question is just what α_sp should be.
  - **Skip guard overrides** (per-pool revenue cap / hard min share / time-escalation) entirely — speculative, answer nothing about the core question ("we don't even know the exponent is the right shape — could be a floor rule, not an exponent" — user). Pushed to later if ever needed.
  - `alpha_sp` swept as an override exactly like `k_sp`/`k_red` already work.
  - Smoke test with `--limit 50`, then full grid.
- **User directed: commit Phases 0–2 work FIRST** (this exact push).

## Committing

On this branch (`master`), pending commit contains: `.claude/context-dump-latest.md`, `TODO.md`, `cdp-stablecoin-spec-v2.md` (α=2 fix), `sync_check.py` (Check G). User explicitly requested the commit before Phase 3 work.

## Next steps (for the new session)

1. **PHASE 3 — alpha_sp sweep (in progress after this commit):**
   - Move `alpha_sp` from `config.json` `protocol_constants` into `parameters` as a swept list (e.g. `[0.5, 0.7, 1.0, 1.5, 2.0, 3.0]`).
   - Wire through `simulator.py`: `__init__`/`run_scenario` accept `alpha_sp` override like `k_sp`/`k_red`; include in run labels + summary rows.
   - Keep `alpha_psm`/`alpha_red` fixed at 1 (both still map to `alpha_linear`).
   - Smoke test `--limit 50`, then full grid.
   - Decide exponent from insolvency rate, `hours_in_triage`, and the three App-D bug patterns.
   - **Check G constraint:** spec still says α_sp=2. After the sweep picks a winner, update spec §5.3/App C.7 + re-run gate so doc and code stay in lockstep.
2. Phase 4 (doc cleanup + readability pass) comes after data lands.

## Key context

- **User walkthrough method that clicks:** plain-English word-reading + one-line rule + concrete pretend-numbers example. Symbols/abbreviations are the blind spot — decode eagerly (R=Ratio, C=Ceiling, K=Coefficient, S=Supply).
- User is skeptical of speculative features: pushed back on guard overrides and on sweeping all three alphas at once. Prefer minimal, targeted changes.
- Environment: run `python3` not `python`. `sync_check` gate: `cdp-stablecoin-protocol/sync_check.py`.