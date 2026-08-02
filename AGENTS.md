# Solana Bootcamp Workspace

Solana/Anchor tutorial workspace inside the opencode-sandbox Docker container.
Active scaffold: `adapted/` — ported per-project scaffolds (Anchor 1.1.2).

## Reference Documents

- **`BOOTCAMP-ENV.md`** — Version pins, install procedure, critical rules.
  READ THIS FIRST before any toolchain operation.

- **`BOOTCAMP-NOTES.md`** — Bootcamp notes, keypair info, wallet
  addresses, deployment targets, and tutorial scratchpad.

- **`BOOTCAMP-PORTING.md`** — Bootcamp tutorial porting context, workflow,
and progress tracker. Read when working on porting a tutorial to Anchor
   1.1.2.

## Common Commands

| Command | What it does |
|---------|-------------|
| `solana address` | Show wallet address |
| `solana airdrop <amount>` | Get test SOL (devnet/localnet) |
| `solana balance` | Check SOL balance |
| `solana config get` | Show current Solana config |
| `anchor deploy` | Deploy program to cluster |
| `solana-test-validator` | Start local validator |

> **`anchor build` / `anchor test`** are always run by the user — see the Anchor Build Rule below.

## Anchor Build Rule

NEVER run `anchor build` or `anchor test` directly. These commands take 3-5+
minutes and will time out in the OpenCode terminal, potentially corrupting the
build cache.

**Instead:** Tell the user which directory to run the command in and ask them to
execute it in their own terminal. Example:
> "Run `anchor build` inside `/workspace/adapted/voting` and report any errors."

## Troubleshooting

When investigating build errors, test failures, or runtime issues, consult
the Solana docs first before guessing:

- **https://solana.com/docs** — official Solana developer documentation
  (SDK reference, Anchor integration, RPC, wallet adapter, etc.)
- **`BOOTCAMP-ENV.md`** — version-specific environment rules
  (this env uses Anchor 1.1.2, Solana 3.1.10 — do NOT suggest older APIs)
- **`BOOTCAMP-NOTES.md`** — when facing a Solana tooling/protocol issue,
  consult the awesome-solana-ai list there for relevant skills

## Version Enforcement

This environment is pinned to Anchor 1.1.2 + Solana 3.1.10.

BEFORE adding any Solana/Anchor-related crate or npm package:
1. Check the existing version in `Cargo.lock` or `yarn.lock` FIRST
2. Match it exactly — do NOT pull "latest"
3. If the package isn't already in the lockfile, ASK the user before
   installing. Do NOT proceed without explicit approval.

VIOLATIONS TO STOP IMMEDIATELY:
- `cargo add solana-program` (use Anchor's re-exports instead)
- `npm install @coral-xyz/anchor` (Anchor 0.x only — use @anchor-lang/core)
- `npm install @solana/kit` or `@solana/react` (Anchor 1.x / Kit v7 stack)
- `cargo install` of any anchor/solana tool (must use pinned v1.1.2 tag)
- `cargo update` or `npm update` (will break pinned deps)
- Copying code from any source that uses `@solana/kit` or `@coral-xyz/anchor`

## Docker

This project runs inside the `opencode-sandbox` Docker container.
Use `oc` from this directory to enter the sandbox.