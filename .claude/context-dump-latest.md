# Context Dump: Escrow Ported to Anchor 1.1.2, Next Up Stablecoin

**Date**: 2026-07-31
**Working Directory**: /workspace
**Session Type**: Porting / Commit

---

## Goal

Port all Solana bootcamp tutorials from the vault (Anchor 1.0.0-rc.2) to `/workspace/adapted/` for Anchor 1.1.2 + Solana 3.1.10.

## Current State

- voting: DONE (ported, 5 tests pass, committed at be5444a)
- escrow: DONE (ported, 7 tests pass, committed)
- stablecoin: OPEN (next up)
- All other projects: OPEN

## Files Created/Modified

- `adapted/escrow/programs/anchor_escrow/src/lib.rs` -- Multi-file escrow program (make, take, refund)
- `adapted/escrow/programs/anchor_escrow/src/errors.rs` -- EscrowError: InvalidAmount, InvalidMaker, InvalidMintA, InvalidMintB
- `adapted/escrow/programs/anchor_escrow/src/state.rs` -- Escrow account (seed, maker, mint_a, mint_b, receive, bump)
- `adapted/escrow/programs/anchor_escrow/src/instructions/mod.rs` -- Module re-exports with allow(ambiguous_glob_reexports)
- `adapted/escrow/programs/anchor_escrow/src/instructions/make.rs` -- Escrow creation with token deposit
- `adapted/escrow/programs/anchor_escrow/src/instructions/take.rs` -- Escrow fulfillment (token swap + vault close)
- `adapted/escrow/programs/anchor_escrow/src/instructions/refund.rs` -- Maker reclaims tokens, closes vault
- `adapted/escrow/programs/anchor_escrow/Cargo.toml` -- anchor-lang 1.1.2, anchor-spl 1.1.2, anchor-litesvm 0.4.0 dev-dep
- `adapted/escrow/programs/anchor_escrow/tests/anchor-litesvm-tests.rs` -- 7 tests (make+take, refund, error cases)
- `adapted/escrow/Anchor.toml` -- anchor_version 1.1.2, test via cargo
- `adapted/escrow/idls/anchor_escrow.json` -- Manually written IDL for declare_program! macro
- `BOOTCAMP-PORTING.md` -- Updated escrow status to DONE

## Issues Solved

### Issue 1: IDL Circular Dependency
- Same pattern as voting: manual IDL write to avoid declare_program! / anchor idl build cycle

### Issue 2: `#[account(discriminator = 1)]` removed
- Vault state.rs used custom discriminator; Anchor 1.1.2 doesn't support this
- Replaced with plain `#[account]`

### Issue 3: Ambiguous glob re-exports
- `pub use make::*; pub use take::*; pub use refund::*;` all export `handler`
- Fixed with `#![allow(ambiguous_glob_reexports)]` in instructions/mod.rs
- Re-exports are required by `#[program]` macro for account type resolution

### Issue 4: anchor keys sync ID mismatch
- Keypair at `7nya7Y5mnQeSXxYgUB4kDK37eqXhGR1CAx2xnbj87a5i` vs source at `8F3byNyXVHzfmjKK9J2cxvVbKzRiVYh8icoprMUqSFmb`
- Not fixed (builds with warning), user can run `anchor keys sync` to resolve

## Decisions Made

- **Decision**: Single-file helpers in test (setup(), build_make_ix(), exec_make(), exec_take())
  - **Why**: Reduces duplication across 7 tests
- **Decision**: Use `anchor_spl::associated_token::get_associated_token_address` for ATA derivation
  - **Why**: Already a dependency via anchor-spl, avoids adding spl-associated-token-account dev-dep
- **Decision**: Keep vault's declare_id! keypair
  - **Why**: Consistent with voting approach

## Next Steps

1. [ ] Port stablecoin from `/workspace/vault/stablecoin/` to `/workspace/adapted/stablecoin/`
2. [ ] Repeat the escrow workflow: scaffold, copy source, fix Cargo.toml, fix tests, build, test
3. [ ] Update BOOTCAMP-PORTING.md with progress

## Key Context

- Anchor 1.1.2, Solana CLI 3.1.10, rustc 1.97.1
- `anchor build` and `anchor test` are run by the user, NOT by the AI
- Vault source is at `/workspace/vault/`
- Porting workflow documented in `BOOTCAMP-PORTING.md`
- Current env: `opencode-sandbox` Docker container, `/workspace/` is the project root

## Continue with:

Escrow is done and ready to commit. Next project is stablecoin.