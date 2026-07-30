# Context Dump: Bootcamp Porting

**Date**: 2026-07-30
**Working Directory**: /workspace
**Session Type**: Planning / Porting

---

## Goal

Port all Solana bootcamp tutorials (https://github.com/solana-foundation/solana-bootcamp-2026) from Anchor 1.0.0-rc.2 / 0.31.1 to Anchor 0.32.1 + Solana 4.1.1. Each ported project gets its own `anchor init` scaffold under `/workspace/adapted/`.

## Current State

- Boilerplate setup done: AGENTS.md, BOOTCAMP-ENV.md, BOOTCAMP-NOTES.md, BOOTCAMP-PORTING.md all in place
- vault/ populated with original (unmodified) source from the bootcamp repo (13 entries)
- adapted/ directory created but empty
- `anchor init voting` and `anchor build` already run but that was just the default scaffold, NOT the bootcamp voting tutorial
- The bootcamp voting code uses Anchor 1.0.0-rc.2 API and needs porting
- Multiple Anchor version mismatch: most projects use 1.0.0-rc.2, some use 0.31.1 (closer to our 0.32.1)

## Decisions Made

- **Rejected**: Multi-program workspace (single Anchor project with programs/ shared) — breaks down because projects have their own frontends and test files
- **Rejected**: Hot-swap vault mechanism (switch command that replaces testbed/ contents) — too fragile when source files are incompatible with target Anchor version
- **Chose**: Per-project scaffolds in adapted/ — each ported tutorial gets its own `anchor init` project. Simple, independent, no machinery to maintain
- **Hot-swap approach from ENV.md** (single-scaffold swap) was the original plan from prior sessions but was superseded by the per-project approach once the version incompatibility was discovered
- **Rejected**: Plan file (IMPL-*.md) per project — too heavy for repeating the same workflow 13 times. Just one reference doc for the whole process
- vault/ is read-only reference — never modify original source
- Discard changes when switching projects (no save-back to vault)
- Simple cp for file operations (no rsync/symlinks)

## Rejected Approaches

- **Hot-swap switch command**: Would work if all source files were compatible, but they're not. Automating version patching is fragile and harder to debug than porting manually per-project
- **Multi-program workspace**: Clean for programs but can't handle different frontends per project. One `app/` per Anchor project

## Files Involved

- `AGENTS.md` — Project-level instructions. Updated to reference BOOTCAMP-PORTING.md
- `BOOTCAMP-ENV.md` — Version pins, install procedure, critical rules for the env
- `BOOTCAMP-NOTES.md` — Wallet addresses, scratchpad, repo link
- `BOOTCAMP-PORTING.md` — Full porting context, workflow, and progress tracker checklist
- `vault/` — Original source (13 entries from bootcamp repo, unmodified)
- `adapted/` — Empty. Target for ported projects
- `testbed/` — Existing scaffold from earlier session (Anchor 0.32.1 default)
- `shared/` — Pre-existing files, not porting-related

## Open Questions

None — fully scoped.

## Next Steps

1. Port voting (first tutorial): `anchor init adapted/voting`, replace source from vault, fix Cargo.toml and lib.rs for 0.32.1, build, test
2. Continue through remaining projects in order from the checklist
3. Update BOOTCAMP-PORTING.md progress tracker as each project completes

## Key Context

- Anchor 0.31.1 projects (prediction-market, rwa-labubu) should be quick wins — close API surface to 0.32.1
- Anchor 1.0.0-rc.2 projects (voting, escrow, stablecoin, stableswap, private-transfers) need actual porting work — different macro syntax, account types, etc.
- x402-demo is frontend-only (Next.js), no Anchor program — just needs npm install
- Committed locally but push failed (`git push` — no GitHub credentials in Docker). User needs to push from host
- User wanted to start with the hard projects first (voting)

## Continue with:

We were about to start porting the first bootcamp tutorial — the voting project. The plan is to `anchor init adapted/voting`, replace the program files with vault/voting source, then fix Cargo.toml and lib.rs until `anchor build` and `anchor test` pass against Anchor 0.32.1.