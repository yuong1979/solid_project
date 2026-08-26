# Context Dump: CDP Stablecoin — Phase 6 done; 460.8k-run freeze grid complete; discussing workflow

**Date:** 2026-08-26
**Working Directory:** /workspace
**Session Type:** Optimization-sweep data analysis + workflow/process discussion (user wants to improve the iteration workflow next)

---

## Goal

Continue the CDP Stablecoin parameter/formula optimization on the Sovereign Yield Router (SYR). Multi-session effort; **`TODO.md` (root) + `cdp-stablecoin-protocol/OPTIMIZATION-LOG.md` are the state files**; `cdp-stablecoin-overview.md` holds the fixed framework diagram (the invariant model).

## Current State (HEAD = f37a1e8, pushed)

Phases 0–2 done (α=2 prose fix, Check G formula guard). **Phase 5 done** (workflow state machine: deleted nested dup folder, folded framework diagram into overview, created OPTIMIZATION-LOG.md, session ritual in AGENTS.md). **Phase 6 done** (revenue model rework + full grid run):
- Revenue now **R1 + R2 + R3**: staking yield + swap fees (`volume × 0.3%`) + recycled vault interest (`debt × (market_rate + spread)`).
- The `+1.5% Automation Premium` was **re-framed as the swept crisis-buffer `spread`** (this was a genuine user-driven correction: it's a buffer to top up R1+R2 during fast pool drains; idle buffer overflows to borrowers).
- Per-run outputs now include `spread`, `volume_base`, `volume_behavior`, `market_rate`, `borrow_rate`, `revenue_staking/swap/interest`, `net_effective_rate`, `ltv_drift_proxy`.

## The grid that just ran (the data awaiting analysis)

User ran the **full grid under `freeze`**: **460,800 runs**, `simulation_results.sqlite3` (12 GB) + `.csv`. These files are **gitignored** — they live only on the host/disk, NOT committable. Working tree is clean post-commit.

### Results summary (freeze regime, all else averaged)
- **0 insolvent across ALL 460,800 runs** — survival is not the discriminator under freeze.
- **`volume_base` has almost NO effect on `max_w_total`** (1.189 → 1.184 across $0.5M–$30M). Suspicious — a swept knob that barely moves the needle.
- **`hours_in_triage` = 72 for every run** (fixed; never heals within horizon). So `hours_in_triage` is useless as currently modeled.
- **`spread` → `net_effective_rate`** moves 4.5% → 6.5% as spread goes 0.5%→2.5% (borrower cost rises), while `max_w_total` stays ~1.187 flat. So spread raises borrower cost but does NOT reduce max_w in this grid.
- **`alpha_sp` → `max_w_total`** is the cleanest signal: α=0.5 → 1.396, α=3.0 → 0.922. Lower α → higher stress, higher α → lower max_w. (This is the soft-throttle effect: higher exponent shrinks SP deficit → lower W.)

So the discriminating dimensions so far: **`alpha_sp` (strong)** and **`net_effective_rate`/`ltv_drift_proxy` via spread (borrower cost)**. `max_w_total` not driven by volume_base or spread. `hours_in_triage` and insolvency don't discriminate under freeze.

## Key open question for next session (data-driven)

- Why doesn't `volume_base` (R2 fee revenue) move `max_w_total`? R2 fee revenue should help heal pools. Investigate whether R2's revenue is too small vs pool deficit, or whether swap fees are being routed away.
- `hours_in_triage` pinned at 72 (never heals) — is the horizon/2-drop too small, or is revenue still too thin vs deficits even after R1–R3? The `final_w_total` varies (0.61–1.06) so pools DO recover partially; but never to 0 within 72 steps.
- Pick the winning `spread` (likely ~0.5–1.0% to minimize borrower cost given it doesn't help defense here) and confirm/revisit `alpha_sp` (data favors higher α for lower max_w, but must weigh borrower/SP effects).

## Files & commands
- State: `cdp-stablecoin-protocol/OPTIMIZATION-LOG.md` (run log + current-recommended sheet) · `cdp-stablecoin-overview.md` (fixed diagram) · `TODO.md` (next boxes — Phase 6's final "smoke→full grid→decide spread/α" is the active box).
- Gate: `python3 cdp-stablecoin-protocol/sync_check.py` (A–G, incl. `--selftest`) — 0 errors.
- Long-running grid: NOT /tmp script (host≠docker /tmp). Give one-liner with host path + plain `python3` (`.venv` is Docker-only). Dev venv: `cdp-stablecoin-protocol/.venv/bin/python3` for in-sandbox runs.
- Default `volume_behavior` in config = `freeze` — **judge results under freeze** (most conservative).

## Next steps (next session)
1. Read this dump + TODO.md + OPTIMIZATION-LOG.md (ritual): state *model intact / last decision / where we are*.
2. Analyze the 460.8k freeze results (spread vs net_effective_rate vs max_w; alpha_sp vs max_w; volume_base null-effect). Decide spread + α story.
3. The user ALSO wants to discuss improving the **iteration workflow** (separate topic, to be raised after the commit/dump).
