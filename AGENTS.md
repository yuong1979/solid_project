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
| `sync_check.py` | Linked-doc consistency verifier (7 checks A–G) |
| `OPTIMIZATION-LOG.md` | Tuning state file — run log + current-recommended parameters. **Read on session start.** |
| `cdp-stablecoin-overview.md` | Protocol overview incl. the fixed framework diagram (R1–R3 → Treasury → SYR → pools → drains). **Read on session start.** |
| `SYNC.md` | Change-bucket dependency map |
| `config.json` | Parameter matrix read by simulator |
| `simulator.py` | Core simulator class + 3 run modes (demo/single/grid) |
| `README.md` | Full run guide, output schema, bug-pattern SQL queries |

### Session ritual (MANDATORY at CDP session start)
Before any CDP tuning or doc work, read **all three** in order:
1. `cdp-stablecoin-protocol/OPTIMIZATION-LOG.md` — where the tuning stands, last decisions, current-recommended parameters.
2. `cdp-stablecoin-protocol/cdp-stablecoin-overview.md` — the **fixed framework diagram** (R1–R3 revenue → Treasury → SYR → 4 pools → crisis drains). This is the invariant model.
3. `TODO.md` (root) — next unchecked box.

Then state: *model intact / last decision / where we are.* Any experiment that seems to demand a change to the R1–R3 / pools / drains structure is a **framework finding** — log it in OPTIMIZATION-LOG.md and confirm with the user before changing the model, rather than treating it as a tuning knob.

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
- Simulator: `cdp-stablecoin-protocol/.venv/bin/python3 cdp-stablecoin-protocol/simulator.py demo|single|grid`
- Doc verification: `cdp-stablecoin-protocol/.venv/bin/python3 cdp-stablecoin-protocol/sync_check.py`
- **Project venv:** `cdp-stablecoin-protocol/.venv/` is the project virtual env (Python 3.11). Use it for CDP Python commands **inside the Docker sandbox**. The `.venv` is NOT synced to the host — on the host use plain `python3` (deps are stdlib + optional pandas, so it works either way).

### Long-running commands
`grid` runs can take several minutes and may time out if executed here. DO NOT write `/tmp/claude-ops.sh` for this project — the Docker sandbox `/tmp` and host `/tmp` are different filesystems, so the user never actually runs your script (stale results, no progress).
Instead, give the user a **one-liner** to paste into their host terminal (host paths, plain `python3` — the `.venv` is Docker-only):

    cd /home/yu/main_projs/solid_project/cdp-stablecoin-protocol && python3 simulator.py grid
    cd /home/yu/main_projs/solid_project/cdp-stablecoin-protocol && python3 simulator.py grid --limit 200
    cd /home/yu/main_projs/solid_project/cdp-stablecoin-protocol && python3 sync_check.py

Then read the output files (`simulation_results.csv`, `simulation_results.sqlite3`) with the Read/Grep tools once the user reports back.

The grid search streams to SQLite as it runs (no in-memory buffering), so a full run survives OOM/interrupt and leaves the completed rows in the DB — recoverable even if killed mid-run.

---

## Communication Preferences

Work-in-progress rules for how we interact. Meant to be trimmed, expanded, or deleted as we learn what works.

- **Show the full plan before executing.** Present the complete plan and wait for explicit approval before making changes. Partial confirmation ≠ approval.
- **Dead concepts stay dead.** If I reject an idea, drop it from all future proposals. Do not re-introduce it.
- **Crisp summary before detail.** Answer any question in ≤3 sentences first, then expand only on request.

- **Plain English, stakeholder audience.** You are speaking to someone who understands finance and systems but does NOT live in this codebase. Never lead with code symbols (e.g. `d_sp`, `w_total`, `max_w`, `alpha_sp`). Lead with the business concept first, then optionally show the short name. Example: "the amount of bad debt the Stability Pool has to absorb (the `d_sp` metric)" — NOT "d_sp = 0.70^α".
- **Engineer-filter.** Before making any point, ask: "does this require a code or symbol reference to understand?" If yes, lead with the plain concept and put the symbol in parentheses. Structure: concept sentence first. Then parenthetical symbol if needed. Every time.
- **Decision-first reporting.** Every finding must end with the business decision it enables: "higher X means Y — so we choose Z." If there is no decision change, explicitly say "this metric does not change the current recommendation; it rules out X."
- **Glossary hook.** When a metric or term is defined in the glossary (cdp-stablecoin-glossary.md), either define it inline in plain English or end with "=> glossary" so you know to look it up.