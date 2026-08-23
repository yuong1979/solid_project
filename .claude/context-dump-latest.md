# Context Dump — CDP Stablecoin Protocol Setup Complete

## Created: 2026-08-22

## What was built

### AGENTS.md
Updated `/workspace/AGENTS.md` with CDP Stablecoin Protocol section:
- Linked-doc sync rule (canonical: spec-v2.md, mirrors, deprecated removed)
- After any change: `python3 cdp-stablecoin-protocol/sync_check.py`
- Trigger cdp-sync skill for large changes
- Simulator commands

### sync_check.py
At `/workspace/cdp-stablecoin-protocol/sync_check.py`. Stdlib-only verifier with 6 checks (A-F):
- A: Section-reference resolution
- B: Open-item pointers (Appendix A <-> body)
- C: TOC <-> headers
- D: Glossary coverage (both directions)
- E: Value-sentinel consistency
- F: README refs

**First run results:** 6 errors, 5 warnings
- 6 errors are Check D: `P_INF`, `Q_psm`, `S_psm`, `D_psm`, `D_sp`, `D_red` are used in spec/overview but missing from glossary Symbol rows — needs user decision
- 2 warnings: Appendix A rows #6 and #12 (TBD, no inline pointers)
- 3 warnings: TOC false positives (numbers matching header regex)

### cdp-sync skill
At `/workspace/.opencode/skills/cdp-sync/SKILL.md`. Triggered when user mentions doc changes, parameter changes, or sync needs. Contains the 5-bucket ripple checklist.

### SYNC.md
At `/workspace/cdp-stablecoin-protocol/SYNC.md`. Reference map: canonical/mirror roles + change bucket table + gate note.

### README
Updated "For the next agent" section with sync_check.py usage bullet.

### .venv
Created at `/workspace/cdp-stablecoin-protocol/.venv/`. Pandas installed. Simulator demo runs.

### Skills discovered in session
- `/workspace/.opencode/skills/solana-dev/` — verified
- `/workspace/.opencode/skills/test-skill/` — verified (delete if done)
- `/workspace/.opencode/skills/mode-switch/` — created, untested in fresh session
- `/workspace/.opencode/skills/cdp-sync/` — created, untested in fresh session

## Next session: Verification
1. Run `python3 cdp-stablecoin-protocol/sync_check.py` — expect 6 errors (Check D, glossary)
2. Ask user whether to add missing symbols to glossary or trim checker's symbol list
3. Run `.venv/bin/python3 cdp-stablecoin-protocol/simulator.py demo` — should work
4. Optionally test cdp-sync skill in fresh session