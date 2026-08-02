# Context Dump: private-transfers Consolidation — All 9 Tests Passing

**Date**: 2026-08-02
**Working Directory**: /workspace
**Session Type**: Feature Development / Troubleshooting

---

## Goal

Consolidate all 6 private-transfers bootcamp projects into a SINGLE Anchor 1.1.2 project at `adapted/private-transfers-starter/` with the full completed implementation matching step-4/zk-main.

## Current State

**DONE** — All 9 tests pass:

- lib.rs: Full 5-step program (commitments, Merkle tree, nullifier set, ZK CPI)
- mock_verifier: Anchor program returning success for CPI test coverage
- litesvm_tests.rs: 9 tests using manual instruction construction (no `declare_program!`)
- 7 other projects (voting, escrow, stablecoin, stableswap, x402-demo, rwa-labubu, prediction-market) were already committed earlier

## Problem / Issue

The `anchor idl build` step crashes when generating IDL for the consolidated `private_transfers` program. The program compiles fine (SBF release build succeeds), but the IDL generator encounters something it can't serialize. The `declare_program!` macro in tests reads stale/absent IDL data.

Tests work around this by constructing instructions manually (pre-computed discriminators + borsh-serialized args).

## Files Involved

- `adapted/private-transfers-starter/programs/private_transfers/src/lib.rs` — Full 5-step program
- `adapted/private-transfers-starter/programs/private_transfers/tests/litesvm_tests.rs` — 9 tests, manual instruction building
- `adapted/private-transfers-starter/programs/private_transfers/Cargo.toml` — dev-deps include borsh = "1.8"
- `adapted/private-transfers-starter/programs/mock_verifier/src/lib.rs` — Minimal Anchor program for CPI testing
- `adapted/private-transfers-starter/programs/mock_verifier/Cargo.toml` — Features include idl-build
- `adapted/private-transfers-starter/Anchor.toml` — Both programs listed under [programs.localnet]
- `adapted/private-transfers-starter/target/deploy/mock_verifier-keypair.json` — Keypair matching declare_id!
- `TODO.md` — Investigation tracker for IDL generation issue

## Decisions Made

- **Decision**: Bypass `declare_program!` in tests
  - **Why**: IDL generation fails, `declare_program!` requires valid IDL. Manual instruction construction works reliably.
- **Decision**: Use raw byte parsing for account deserialization instead of BorshDeserialize derive
  - **Why**: Borsh version mismatch between dev-dep and Anchor's internal borsh caused "Not all bytes read" errors.
- **Decision**: mock_verifier kept as a separate Anchor program instead of raw entrypoint
  - **Why**: Needed `idl-build` feature to prevent anchor build from failing. Raw entrypoint programs cause IDL build errors without it.
- **Decision**: Fee payer signer pattern for withdraw tests
  - **Why**: LiteSVM's Transaction::new_signed_with_payer requires at least one signer matching the fee payer. `ctx.execute_instruction(ix, &[])` fails with NotEnoughSigners because the context's payer keypair is not passed as a signer.

## Rejected Approaches

- **Approach**: `Vec<[u8; 32]>` in NullifierSet
  - **Why rejected**: IDL generator can't serialize this type. Changed to `Vec<Pubkey>`.
- **Approach**: `[[u8; 32]; 10]` in Pool for roots
  - **Why rejected**: Nested fixed-size arrays might cause IDL issues. Changed to `[Pubkey; 10]` (didn't solve IDL problem but was kept).
- **Approach**: Using Anchor's `pubkey!` macro via `anchor_lang::solana_program::pubkey!`
  - **Why rejected**: Macro resolution fails in test context. Use `anchor_lang::prelude::*` for `pubkey!`.
- **Approach**: `ctx.payer().clone()` for fee payer
  - **Why rejected**: `Keypair` doesn't implement Clone (secret key material). Created separate funded keypair instead.

## Next Steps

1. [ ] Investigate IDL generation failure (see TODO.md for detailed isolation plan)

## Key Context

- Anchor 1.1.2, Solana CLI 3.1.10, rustc 1.97.1
- anchor-litesvm 0.4.0 for testing
- mock_verifier keypair: EhC8sQdwFshy1r6fq2QfjpnKzMVu3WHreEN6QDLPtDcz
- Main program ID: E18mjY5Fi5Fbwwxmun3vS65SZc8UoXuQECfdWCijPdav
- Account discriminators: Pool = [241,154,109,4,17,177,109,188], NullifierSet = [251,219,17,100,208,102,127,25]
- Instruction discriminators: initialize = [175,175,109,31,13,152,155,237], deposit = [242,35,198,137,82,225,242,182], withdraw = [183,18,70,156,148,109,161,34]
- Verifier discriminator (global:verify) = [133,161,141,48,120,198,88,150]