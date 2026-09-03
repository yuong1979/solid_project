# Context Dump: CDP Model v4 — Fresh Start (abandoned v3 line)

**Date:** 2026-08-31
**Working Directory:** /workspace
**Session Type:** Fresh start — old v3 design line (spec + simulator + tuning loop) is abandoned.

---

## Goal

Abandon the current CDP Stablecoin design (spec-v3, simulator, OPTIMIZATION-LOG). Rebuild from scratch as **Model v4** using new ideas collected from a separate AI discussion.

**THIS SUPERSEDES ALL prior context, TODO phases, and optimization work.** The old v3 lineage is archived once v4 is drafted.

---

## What happened this session

1. **Created `/workspace/cdp-ideas/`** — raw scattered-idea dump folder (sibling to `cdp-stablecoin-protocol/`). README + bare template inside. No structure imposed; one `.md` per thread/idea, freeform.
2. **Added Phase 8 to root `TODO.md`** — full recreation checklist: collect ideas → inconsistency sweep → archive v3 → build v4 → rebuild mirrors/sim → run sync gate.
3. The user is in discussion with another AI agent. They will paste those discussion fragments into the session; I will file them into `cdp-ideas/` as `.md` files, verbatim, no editorializing.

---

## What to do first (next session)

0. Read this file first.
1. Read `TODO.md` — Phase 8 is the active plan.
2. Read `/workspace/cdp-ideas/` — if the dump is populated, proceed through Phase 8 checklist:
   - Phase 8-A: collect all idea .md files (may already be done)
   - Phase 8-B: inconsistency sweep — find contradictions, gaps, open questions before any spec writing
   - Phase 8-C: archive old design (spec-v3, overview, glossary, OPTIMIZATION-LOG → `archive/`)
   - Phase 8-D: draft `cdp-stablecoin-spec-v4.md` from swept ideas
   - Phase 8-E: rebuild mirrors (overview, glossary, README, simulator, config)
   - Phase 8-F: re-point sync_check + SYNC.md; run gate (0 errors)
   - Phase 8-G: re-phase TODO for post-v4 work
3. If ideas folder is empty — the user hasn't dumped yet. Pause and ask.

---

## Preserved process (carries over from v3)

The **discipline** survives the fresh start even if the model doesn't:
- sync_check.py gate / SYNC.md dependency map — rebuilt for v4
- Plain-English walkthrough method (word-reading + rule + concrete pretend-numbers) for spec formulas
- Framework changes flagged as findings, never silently tuned
- Overview file with the fixed-model diagram (will change for v4)
- Root TODO.md as the single state-carrier across sessions

---

## What is DEAD / archived

The following v3 model artifacts will be moved to `cdp-stablecoin-protocol/archive/` at Phase 8-C:
- `cdp-stablecoin-spec-v3.md`
- `cdp-stablecoin-overview.md`
- `cdp-stablecoin-glossary.md`
- `OPTIMIZATION-LOG.md` (all tuning rows — abandoned with the model)

Anything below is no longer active:
- Feasibility gate (defense cost vs market rate) — was tied to v3's revenue model
- Phase 7 perpetual defense funding flaw — was tied to v3's mint-fee + maintenance-stream model
- Component A/B/C sequencing
- All v3 parameter tuning / sweep experiments
- The old session ritual (read OPTIMIZATION-LOG + overview + TODO)

---

## Current files

| Path | What |
|---|---|
| `/workspace/cdp-ideas/` | Ideas dump — populated by user pastes from other-AI discussion |
| `/workspace/TODO.md` | Phase 8 checklist (active), older phases informational/abandoned |
| `/workspace/cdp-stablecoin-protocol/` | Old v3 design — to be archived at Phase 8-C; untouched until then |
| `/workspace/AGENTS.md` | Carries assembly rules, session ritual needs update after v4 lands |

## Commands

- Gate: `python3 cdp-stablecoin-protocol/sync_check.py` (still points at v3 — will be rebuilt)
- Rules: no anchor build/test; use `python3` not `python`; framework changes logged, never silent