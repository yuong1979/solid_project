# Context Dump: Stablecoin Tests Fixed, Next Up Stableswap

**Date**: 2026-07-31
**Working Directory**: /workspace
**Session Type**: Troubleshooting / Porting

---

## Goal

Port all Solana bootcamp tutorials from Anchor 1.0.0-rc.2 to Anchor 0.32.1 + Solana 4.1.1.

## Current State

- voting: DONE (ported, builds clean)
- escrow: DONE (fixed mintTo authority, vaultPda TDZ, all tests pass)
- stablecoin: DONE (fixed mintTo InvalidAccountData, all 9 tests pass)
- stableswap: OPEN (next up)

## What Was Done This Session

Fixed stablecoin test failures: "Mints tokens to a user" and "Burns tokens" were failing with Token 2022 `InvalidAccountData` error. Root cause: `mint_to` CPI requires the destination token account to exist on-chain. The tests derived ATA addresses with `getAssociatedTokenAddressSync` but never created them. Fixed by adding `getOrCreateAssociatedTokenAccount` calls with `TOKEN_2022_PROGRAM_ID` before each `mintTokens` invocation.

Also fixed the context-dump skill: added step 0 to Dump Mode that clears any existing dump before writing a new one, preventing stale artifacts.

## Files Involved

- `adapted/stablecoin/tests/stablecoin.ts` -- Added getOrCreateAssociatedTokenAccount calls
- `adapted/stablecoin/README.md` -- Added section 8 documenting the fix
- `BOOTCAMP-PORTING.md` -- Updated stablecoin status from IN PROGRESS to DONE
- `/home/user/.claude/skills/context-dump/SKILL.md` -- Added step 0 (clear before dump)

## Key Context

- Anchor 0.32.1, Solana CLI 4.1.1
- Token 2022 ATAs must be created on-chain before mintTo CPI
- stableswap has a `vendor/` directory with extra deps
- Original vault source at `/workspace/vault/stableswap/`

## Next Steps

1. [ ] Port stableswap from /workspace/vault/stableswap/ to /workspace/adapted/stableswap/
2. [ ] Handle vendor/ dependencies in the port
3. [ ] Build and test

## Continue with:

You said you wanted to start stableswap in the next session. The vault source is at `/workspace/vault/stableswap/`.