# CDP Stablecoin Protocol — Rolling TODO Checklist

Master rolling checklist for the CDP Stablecoin Protocol cleanup. Process through in sequence; check boxes off as completed. This carries across sessions — `context-dump` brings the conversation, this file carries the state. Phases are informational groupings, not gates — you may stop anywhere and resume at the next unchecked box.

Last updated: 2026-08-23 (α=2 prose fix committed)

**Session hand-off:** `.claude/context-dump-latest.md` carries the latest session's conversation. Next session: read it first, then resume from the first unchecked box below.

---

## Phase 0 — Finish current walkthrough (IN PROGRESS)

- [x] Teach `W_Total` to user (last formula; anchoring drill completed — W_Total = D_psm + D_sp + D_red = the pro-rata denominator; =0 → Path A peacetime, >0 → Path B triage, >0.80 → circuit breaker).
- [x] Finish error scan of spec §1–§7 + Appendices for more math/prose inconsistencies — DONE (α=2 bug found + fixed in Phase 1; no other math/prose bugs surfaced in scan). Keep the plain-English-walkthrough method while carrying this forward.

**Continue-from:** ceilings 1–3 done, deficits 4–6 done, exponent/alpha lesson done. Formula walkthrough method: plain-English word-reading (e.g. "R_psm = Price of INF × Quantity held ÷ Supply printed") + one-line rule + concrete pretend-numbers example.

---

## Phase 1 — Bug fix: §5.3 α=2 prose (DONE 2026-08-23)

- [x] Reworded `cdp-stablecoin-spec-v2.md` §5.3 rationale (line ~239) + worked-example narration (line ~282) + App C.7 (line ~548): squaring now correctly described as *soft-throttling* the Stability Pool (x² ≤ x → deficit 0.4→0.16, share 66.7%→44.4%, money shifts to Redemption $5,556 vs SP $4,444) instead of "dominating."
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
- [ ] Apply readability devices to `cdp-stablecoin-spec-v2.md` — plain-English formula word-readings (validated device: "R_psm = Price of INF × Quantity held ÷ Supply printed"), symbol cheat-sheet table, abbreviation decoder (R=Ratio, Q=Quantity, S=Supply, P=Price, C=Ceiling, K=Coefficient), uniform deficit template, `W_Total` intuition line, unit/`∈ [0,1]` tags for percentages.
- [ ] Manual math review of the final spec — with the Phase 2 guard installed, sync passing means evaluating the spec alone covers every mirror; correctness review is the human judgment step.

**Continue-from:** devices were *validated on-screen* in the tutorial (word-readings + rule + concrete example). Naming complaints logged: C/K/D/S/Q reading unclear, `D_non-PSM` should be `Debt_`-prefixed, `_psm/_sp/_red` suffixes ambiguous vs "debt," percentages lack unit tags. Abbreviation-decoder request came from the user mid-read.

---

## References / context for any session

- Walkthrough method that clicks for the user: plain-English formula reading + one-line rule + pretend-numbers example + "when does x = y" trigger context. Symbols overwhelm; abbreviations must be decoded (R=Ratio, not Reserve).
- Bug: §5.3 rationale "squaring dominates" is false (x² ≤ x). Decision made: fix prose now (approved path).
- Docs: spec `cdp-stablecoin-protocol/cdp-stablecoin-spec-v2.md` is canonical; mirrors = overview, glossary, README, simulator.py, config.json; gate = `sync_check.py` (A–F). Do not run `anchor build`/`anchor test`. Use `python3` in Bash, not `python`.`