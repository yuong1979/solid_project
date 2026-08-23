# Solana Workspace

Multi-project Solana development workspace inside the opencode-sandbox Docker
container. Root-level subdirectories each contain their own project or domain.

## Common Rules (all projects)

- **Anchor Build Rule:** NEVER run `anchor build` or `anchor test` directly
  (3-5+ min, times out, corrupts cache). Tell the user to run it in their own
  terminal.
- **Docker:** This project runs inside `opencode-sandbox`. Use `oc` from this
  directory to enter the sandbox.
- **Version Pinning:** Anchor 1.1.2 + Solana 3.1.10. Before adding any
  Solana/Anchor crate or npm package, check existing lockfile versions first
  and match exactly. Do NOT pull "latest".
- **Troubleshooting:** https://solana.com/docs for official docs.
  Bootcamp-specific issues -> `bootcamp/BOOTCAMP-ENV.md` or
  `bootcamp/BOOTCAMP-NOTES.md`.

## Bootcamp (`/workspace/bootcamp/`)

Reference docs:
- `bootcamp/BOOTCAMP-ENV.md` — Version pins, install procedure, critical rules
- `bootcamp/BOOTCAMP-NOTES.md` — Notes, keypair info, wallet addresses, deployment targets
- `bootcamp/ANCHOR-REFERENCE.md` — Anchor Validation Tree reference
- `bootcamp/SOLANA-ARCHAEOLOGIST.md` — Solana codebase analysis reference

Active scaffolds (Anchor 1.1.2): `bootcamp/adapted/`
Original tutorial sources: `bootcamp/vault/`

## CDP Stablecoin Protocol (`/workspace/cdp-stablecoin-protocol/`)

Design simulation for a CDP stablecoin protocol on Solana with Sovereign Yield Router.

### File map
| File | What it is |
|---|---|
| `cdp-stablecoin-spec-v2.md` | Full canonical design: body (§1–7) + appendices (A–D). §5.3 has the deficit-weight allocation engine. Appendix D has the simulation framework. |
| `cdp-stablecoin-overview.md` | One-page protocol overview |
| `cdp-stablecoin-glossary.md` | Term definitions + Symbol table |
| `sync_check.py` | Linked-doc consistency verifier (6 checks A–F) |
| `SYNC.md` | Change-bucket dependency map |
| `config.json` | Parameter matrix read by simulator |
| `simulator.py` | Core simulator class + 3 run modes (demo/single/grid) |
| `README.md` | Full run guide, output schema, bug-pattern SQL queries |

### Linked-document sync rule (MANDATORY)
- **Canonical design:** `cdp-stablecoin-spec-v2.md`
- **Mirrors:** `cdp-stablecoin-overview.md`, `cdp-stablecoin-glossary.md`, `README.md`, `simulator.py`, `config.json`
- **Deprecated files removed** — no deprecated docs remain

For ANY change to a design doc or parameter, run:
    python3 cdp-stablecoin-protocol/sync_check.py
Fix every reported error before considering the task done.
If the change is structural, a value change, a TBD resolution, a new concept, or a rename — the `cdp-sync` skill MUST be loaded first to walk the ripple checklist before editing.

### SYNC.md
The ripple map lives in `cdp-stablecoin-protocol/SYNC.md` — read it before making doc edits.

### Simulation modes
- `demo` — reproduces the 3-hour crash example from the spec
- `single` — one full 72-step scenario with defaults
- `grid` — parametric search over every config.json combination (writes SQLite + CSV)

### Key references
- Open design items: Appendix A in the spec
- Security risk register: Appendix C (C.1–C.8)
- Parameter tuning: `config.json` + Appendix D
- Three deficit formulas: spec §5.3 (must stay faithful between doc and simulator)

### Commands
- Simulator: `python3 cdp-stablecoin-protocol/simulator.py demo|single|grid`
- Doc verification: `python3 cdp-stablecoin-protocol/sync_check.py`