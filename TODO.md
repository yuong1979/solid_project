# solid_project TODO

---

## Investigate Anchor 1.1.2 IDL generation failure

**Date added:** 2026-08-02

The `anchor idl build` step crashes when generating IDL for the consolidated `private_transfers` program. The program compiles fine (SBF release build succeeds), but the IDL generator encounters something it can't serialize. The `declare_program!` macro in tests then reads stale/absent IDL data.

Suspects to test (isolate by reverting parts of lib.rs):
1. `use anchor_lang::solana_program::{instruction::Instruction, program::invoke}` — non-Anchor types in instruction logic
2. `#[max_len(32)]` on `Vec<Pubkey>` in NullifierSet — IDL serialization of max_len attribute
3. `impl Pool { fn is_known_root(...) }` — `impl` blocks on `#[account]` types
4. `encode_public_inputs()` — standalone function with raw solana types
5. `[[u8; 32]; 10]` / `[Pubkey; 10]` in Pool — nested fixed-size arrays
6. CPI call to mock_verifier — cross-program invoke in instruction body

Reproduction: `cd adapted/private-transfers-starter && anchor build`

Workaround: Tests now build instructions manually (no `declare_program!`).

### Investigation approach (next session)

Method: start from the working skeleton (which has a known-good IDL), incrementally add features until `anchor idl build` breaks. Use a separate scratch project or branch.

Steps:
1. Copy the original skeleton as a clean baseline. Verify `anchor build` produces a valid IDL.
2. Add Step 1 (commitment param on deposit, DepositEvent change). Build. If IDL breaks, culprit is in Step 1.
3. Add Step 2 (Merkle tree: constants, Pool fields, root logic). Build. Check.
4. Add Step 3 (NullifierSet account + Vec<Pubkey> + max_len). Build. Check.
5. Add the `use` imports + CPI invoke for Step 5. Build. Check.
6. Add the standalone `encode_public_inputs` function. Build. Check.

Within each step, bisect further: comment out half the code, build, repeat.