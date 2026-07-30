# Solana Bootcamp Workspace

Solana/Anchor tutorial workspace inside the opencode-sandbox Docker container.
Active scaffold: `testbed/` (Anchor 0.32.1).

## Reference Documents

- **`BOOTCAMP-ENV.md`** — Version pins, install procedure, critical rules.
  READ THIS FIRST before any toolchain operation.

- **`BOOTCAMP-NOTES.md`** — Bootcamp notes, keypair info, wallet
  addresses, deployment targets, and tutorial scratchpad.

- **`BOOTCAMP-PORTING.md`** — Bootcamp tutorial porting context, workflow,
  and progress tracker. Read when working on porting a tutorial to Anchor
  0.32.1.

## Common Commands

| Command | What it does |
|---------|-------------|
| `solana address` | Show wallet address |
| `solana airdrop <amount>` | Get test SOL (devnet/localnet) |
| `solana balance` | Check SOL balance |
| `solana config get` | Show current Solana config |
| `anchor build` | Build the Solana program |
| `anchor test` | Run tests against local validator |
| `anchor deploy` | Deploy program to cluster |
| `solana-test-validator` | Start local validator |

## Troubleshooting

When investigating build errors, test failures, or runtime issues, consult
the Solana docs first before guessing:

- **https://solana.com/docs** — official Solana developer documentation
  (SDK reference, Anchor integration, RPC, wallet adapter, etc.)
- **`BOOTCAMP-ENV.md`** — version-specific environment rules
  (this env uses Anchor 0.32.1, Solana 4.1.1 — do NOT suggest newer APIs)

## Version Enforcement

This environment is pinned to Anchor 0.32.1 + Solana 4.1.1.

BEFORE adding any Solana/Anchor-related crate or npm package:
1. Check the existing version in `Cargo.lock` or `yarn.lock` FIRST
2. Match it exactly — do NOT pull "latest"
3. If the package isn't already in the lockfile, ASK the user before
   installing. Do NOT proceed without explicit approval.

VIOLATIONS TO STOP IMMEDIATELY:
- `cargo add solana-program` (use Anchor's re-exports instead)
- `npm install @anchor-lang/core` (Anchor 1.x only — use @coral-xyz/anchor)
- `npm install @solana/kit` or `@solana/react` (Anchor 1.x / Kit v7 stack)
- `cargo install` of any anchor/solana tool (must use pinned v0.32.1 tag)
- `cargo update` or `npm update` (will break pinned deps)
- Copying code from any source that uses `@solana/kit` or `@anchor-lang/core`

## Docker

This project runs inside the `opencode-sandbox` Docker container.
Use `oc` from this directory to enter the sandbox.