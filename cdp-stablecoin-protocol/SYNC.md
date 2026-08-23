# SYNC — Linked-Doc Dependency Map

## Canonical / Mirror / Deprecated

| Role | File(s) |
|---|---|
| **Canonical design** | `cdp-stablecoin-spec-v2.md` |
| **Mirrors** | `cdp-stablecoin-overview.md`, `cdp-stablecoin-glossary.md`, `README.md`, `simulator.py`, `config.json` |
| **Deprecated** | None — old spec files have been removed |

All doc changes go to the canonical file first, then propagated to every mirror.
`sync_check.py` is the gate that proves nothing was missed.

## Change Buckets → Affected Files

| Bucket | Affected files |
|---|---|
| **Structural** (new/renumbered §) | spec-v2.md (TOC + cross-refs), overview.md, README.md, SYNC.md |
| **Value change** (parameter, constant) | spec-v2.md (body + examples), overview.md (tables), Appendix A rows, config.json, simulator.py |
| **TBD resolved** | spec-v2.md (Appendix A status + inline pointers + Decision digest) |
| **New concept** | glossary.md (+ Symbol row), spec-v2.md (TOC + body), overview.md, Decision digest if applicable |
| **Rename** (term/symbol) | glossary.md (source of truth) → every file using old name |

## Gate

`sync_check.py` must pass with 0 errors after any change. Run from the project root:
`python3 cdp-stablecoin-protocol/sync_check.py`