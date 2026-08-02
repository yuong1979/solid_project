# Context Dump: rwa-labubu Cleanup + prediction-market Ported to Anchor 1.1.2

**Date**: 2026-08-01
**Working Directory**: /workspace
**Session Type**: Porting / Commit

---

## Goal

Port all Solana bootcamp tutorials from vault (Anchor 0.31.1) to /workspace/adapted/ for Anchor 1.1.2 + Solana 3.1.10, with all tests passing.

## Current State

- rwa-labubu: DONE and committed. 3 litesvm tests pass. vault-card.tsx deleted. Token-2022 CPI test docs added (needs spl-token-2022.so binary to implement).
- prediction-market: DONE and committed. 8 anchor-litesvm tests pass (all 8). Program ported, IDL created, frontend copied.
- private-transfers-starter: DONE. 5 litesvm tests pass. Starter skeleton ported with step comments intact.
- Previous: voting, escrow, stablecoin, stableswap, x402-demo all DONE and committed.
- Next up: private-transfers-main, then step-1 through step-4.

## Errors Encountered

- **CpiContext::new API change**: Anchor 1.1.2 CpiContext::new takes `Pubkey` as first arg, not `AccountInfo`. Fixed by changing `.to_account_info()` to `.key()`.
- **Signer as type**: Rust 2021 requires `dyn Signer` or concrete type `Keypair` in function signatures. Fixed by using `&Keypair` directly.
- **DeclaredProgramIdMismatch**: anchor init scaffold overwrites declare_id() with random keypair. Must sync lib.rs, Anchor.toml, and idls/*.json to same ID.
- **result.is_err() vs assert_failure()**: ctx.execute_instruction() wraps ALL outcomes in Ok(TransactionResult). Use `result.unwrap().assert_failure()` not `result.is_err()`.
- **Clock advancement**: Must create market BEFORE advancing clock. create_market checks `resolution_time > clock.unix_timestamp`.

## Files Involved

- `adapted/prediction-market/programs/prediction_market/src/lib.rs` — Ported program (create_market, place_bet, resolve_market, claim_winnings)
- `adapted/prediction-market/programs/prediction_market/src/state.rs` — Market + UserPosition accounts
- `adapted/prediction-market/programs/prediction_market/src/errors.rs` — 9 error codes
- `adapted/prediction-market/programs/prediction_market/Cargo.toml` — anchor-lang 1.1.2, anchor-litesvm 0.4.0, solana-clock/sysvar deps
- `adapted/prediction-market/programs/prediction_market/tests/prediction_market.rs` — 8 tests using anchor-litesvm + Clock sysvar manipulation
- `adapted/prediction-market/idls/prediction_market.json` — Manual IDL for declare_program!
- `adapted/prediction-market/Anchor.toml` — Localnet config, test script: cargo test -p prediction_market --test prediction_market
- `adapted/prediction-market/Cargo.toml` — Workspace root
- `adapted/prediction-market/app/` — Frontend copied from vault source
- `adapted/rwa-labubu/app/components/vault-card.tsx` — Deleted (dead deposit/withdraw code)
- `adapted/rwa-labubu/programs/vault/tests/litesvm.rs` — Added Token-2022 CPI test documentation header
- `BOOTCAMP-PORTING.md` — Updated both projects to DONE
- `.gitignore` — Added target, .anchor, node_modules, test-ledger

## Decisions Made

- **Decision**: Use `solana-clock`, `solana-sysvar`, `solana-sysvar-id` as dev-dependencies for Clock sysvar manipulation in tests.
  - **Why**: ctx.svm.get_sysvar::<Clock>() and ctx.svm.set_sysvar() require the Clock type with Sysvar + SysvarId traits. anchor-litesvm does not re-export these.
- **Decision**: Keep anchor init-generated program ID (77Pzv...) rather than original vault ID (33ij...).
  - **Why**: anchor init scaffold overwrites the ID. Keeping it avoids confusion and the IDL/client code can reference either.
- **Decision**: anchor test and cargo test both work — anchor test runs whatever is in Anchor.toml [scripts] test, which is always cargo test for litesvm-based projects.

## Rejected Approaches

- **Approach**: Using `&impl Signer` in test helper functions.
  - **Why rejected**: ctx.execute_instruction() expects &[&Keypair], and generic &impl Signer doesn't satisfy the concrete type.
- **Approach**: Using warp_to_slot for time advancement in tests.
  - **Why rejected**: warp_to_slot only changes clock.slot, not clock.unix_timestamp. The prediction market program checks unix_timestamp. Must use set_sysvar with Clock instead.

## Next Steps

1. [x] Port private-transfers-starter from vault (Anchor 1.0.0-rc.2, has frontend, multi-step complex)
2. [ ] Port private-transfers-main
3. [ ] Port private-transfers-step-1 through step-4

## Key Context

- Anchor 1.1.2, Solana CLI 3.1.10, rustc 1.97.1
- All adapted projects use anchor-litesvm for testing (no solana-test-validator needed)
- Program ID for prediction-market: 77Pzv5mkY3idXagPVio5ie2S2haNpPGyFZ3C2cm4hAhr
- Prediction market tests include time manipulation via Clock sysvar (advance_time helper)
- Commit 44ac96a for this session, previous commit b984e32

## Continue with:

We completed private-transfers-starter port (5 litesvm tests pass). Next: private-transfers-main, then step-1 through step-4.