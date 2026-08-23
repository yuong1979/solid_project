# solid_project TODO

## BUG — Stability Pool α=2 deficit math contradicts prose (§5.3)
**Date added:** 2026-08-22
**Status:** OPEN
Calligraphy/rationale in `cdp-stablecoin-spec-v2.md` §5.3 says squaring the Stability Pool deficit (α=2) makes it "grow the fastest and dominate the others during severe stress." But for any 0–1 fraction, x² ≤ x, so squaring **shrinks** the score and the SP barely registers until it's nearly drained — the worked example confirms it sends MORE to the Redemption Reserve ($5,556) than to the Stability Pool ($4,444), the opposite of "dominate."
Decision needed: (a) keep α=2 and fix the prose, or (b) flip exponent so the SP genuinely dominates under stress (→ ripples into config.json, simulator.py, glossary, overview, App A #15, re-run grid).

## Readability doc devices — pending confirmation
**Date added:** 2026-08-22
**Status:** OPEN
Candidate additions to `cdp-stablecoin-spec-v2.md`: cheat-sheet table (symbol/plain-English/units), uniform deficit template ("ceiling" perimeter idea for all 3 pools), terminology standardization, and a `W_Total` intuition line. User wants to SEE them in action before confirming. NOT adding yet.

## Formula walkthrough + error scan
**Date added:** 2026-08-22
**Status:** IN PROGRESS
Explaining each formula to the user one at a time (ceilings + PSM/Redemption deficits done; `D_sp` and `W_Total` still pending). While teaching, scan the rest of the doc for more errors like the α=2 bug.

---

## IMPL — Sweep-analyze-patch: alpha-family optimization
**Date added:** 2026-08-22
**Status:** OPEN (do not execute until README of this TODO reviewed)

- [ ] **Always-on bug fix (§5.3 prose):** current claim "α=2 makes the SP dominate" is false for any exponent (x² ≤ x for 0–1). Reword rationale + worked-example narration to describe reality at α=2 ("soft-throttle; shifts money toward Redemption"), regardless of later changes.
- [ ] **Make alphas sweepable:** move `alpha_sp`, `alpha_psm`, `alpha_red` from `config.json` `protocol_constants` into `parameters` as a swept list (e.g. `[0.5, 0.7, 1.0, 1.5, 2.0]` each).
- [ ] **Wire params through simulator.py:** `run_scenario` applies alpha overrides like it already does for `k_sp`/`k_red`; include alphas in run labels + summary rows.
- [ ] **Add switchable guard overrides (optional, off by default):** (a) per-crank revenue cap per pool (e.g. no pool > ~70% of a crank); (b) hard minimum share for a pool < 50% of ceiling; (c) time-escalation — weight rises each additional hour a pool stays below ceiling. Each behind a config flag so the baseline (guards off) stays comparable.
- [ ] **sync_check.py sentinel:** currently asserts `"α = 2"` exists in spec — update/freeze so it doesn't break when α_sp becomes a swept candidate; keep gate green.
- [ ] **Worked example (§5.3):** add a note that the numbers shown assume the then-current α set; recalc if a new α becomes the chosen default.
- [ ] **Appendix A #15:** reword toward "exponent family + optional guards pending simulation" and record the sweep results when available.
- [ ] **Run grid:** compare insolvency rate, `hours_in_triage`, and the three bug-pattern queries (App D) across alpha combos. Decide: keep power-law family, or adopt guards, or both.
- [ ] **Mirrors on change:** glossary + overview + README updated if any default α/parameter changes (sync_check gate).

**Parked sub-decisions (resolved in build mode):**
1. Guard defaults — cap %, floor %, and whether time-escalation uses linear or squared ramp.
2. Whether the swept-matrix rerun should cap at `--limit` first as a smoke test before the full grid.