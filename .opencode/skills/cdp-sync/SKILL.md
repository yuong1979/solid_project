---
name: cdp-sync
description: Sync linked docs after a CDP Stablecoin Protocol design change. Walk the ripple checklist for structural, value, TBD, new-concept, or rename changes, then run sync_check.py. Trigger when user mentions "sync cdp docs", "cdp sync", "ripple checklist", or says they changed "K_red", "K_sp", "spec", "parameter", "TBD", or "Appendix A" in the cdp-stablecoin-protocol context.
---

# CDP Sync — Linked-Doc Ripple Checklist

## Classify the change first

Ask the user which bucket the change falls into, then do the listed steps.

### 1. Structural (new/renumbered section)
- Update TOC in `spec-v2.md`
- Update every `§N` cross-ref in body, decision digest, appendix pointer refs
- Update `cdp-stablecoin-overview.md`
- Update `README.md`
- Update `SYNC.md` map

### 2. Value change (e.g. K_red 20% → 30%)
- Every occurrence in `spec-v2.md` body and worked examples
- Overview tables
- Appendix A rows
- `config.json` + `simulator.py` (code and doc move together)

### 3. TBD resolved
- Flip Appendix A status from OPEN/TBD to RESOLVED
- Remove inline "(TBD — App A #N)" pointers from body
- Add a row to the Decision digest if it's a resolved decision

### 4. New concept
- Add glossary row(s) (+ Symbol row if applicable)
- Update TOC
- Add to decision digest if it's a decision
- Update overview if user-facing

### 5. Rename (term/symbol)
- Glossary is the source of truth
- Update every file that uses the old name

## After the ripple walk

Run `python3 sync_check.py` and fix all errors before continuing.
Report the diff summary to the user.