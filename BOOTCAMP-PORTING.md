# Bootcamp Porting

## Context

The Solana bootcamp tutorials at
https://github.com/solana-foundation/solana-bootcamp-2026 target Anchor
1.0.0-rc.2. Our environment is pinned to Anchor 1.1.2 + Solana 3.1.10.

The vault at `/workspace/vault/` holds the original (unmodified) source from
the bootcamp repo. We are porting each project to work with Anchor 1.1.2.

## Target Versions

| Tool | Version |
|------|---------|
| Solana CLI | 3.1.10 |
| Anchor CLI | 1.1.2 |
| anchor-lang crate | 1.1.2 |

## Directory Structure

```
/workspace/
  vault/                    ← original source (unchanged, reference only)
    voting/
    escrow/
    stablecoin/
    stableswap/
    x402-demo/
    rwa-labubu/
    prediction-market/
    private-transfers-starter/
    private-transfers-main/
    private-transfers-step-1-hiding-deposits/
    private-transfers-step-2-proving-deposit/
    private-transfers-step-3-prevent-double-spend/
    private-transfers-step-4-zk/
  adapted/                  ← ported, working per-project scaffolds
    ...                     (to be re-created for Anchor 1.1.2)
```

`adapted/` projects are created with `anchor init <name>` then ported. Each is
its own independent Anchor project — can be built, tested, and deployed
separately.

## Porting Workflow (per project)

1. **Create scaffold:** `anchor init adapted/<name>` inside /workspace
2. **Copy program source:** Replace scaffold program files with vault source
   (lib.rs, etc.), keeping scaffold's Cargo.toml as base
3. **Fix Cargo.toml:** Update `package.name`, add needed dependencies.
   Use `anchor-lang = "1.1.2"` and `anchor-spl = "1.1.2"` where applicable.
4. **Fix lib.rs:** Rewrite 1.0.0-rc.2 API patterns to 1.1.2 equivalents.
   Key changes to check:
   - CPI context: `CpiContext::new(program.to_account_info(), ...)` ->
     `CpiContext::new(Program::id(), ...)` (program field removed in 1.0.0)
   - Context lifetimes: remove extra lifetimes, use `Context<'info, ...>` or `Context<...>`
   - `@coral-xyz/anchor` imports -> `@anchor-lang/core` in test files
   - Anchor.toml: remove `[registry]` section if present
5. **Copy test files:** From vault or write new ones for 1.1.2
6. **Fix test imports:** Update to `@anchor-lang/core` and 1.1.2 patterns
7. **Request build:** Tell user: "Run `anchor build` inside
   `/workspace/adapted/<name>` and report any errors." Do NOT run it yourself.
8. **Fix build errors:** Repeat step 7 as needed until green.
9. **Request test:** Tell user: "Run `anchor test` inside
   `/workspace/adapted/<name>` and report any errors." Do NOT run it yourself.
10. **Fix test errors:** Repeat step 9 as needed until green.
11. **Mark complete** in the checklist below

## Progress Tracker

| Project | Anchor Ver | Frontend | Status | Notes |
|---------|-----------|----------|--------|-------|
| voting | 1.1.2 | No | DONE | Ported from vault, 5 tests pass |
| escrow | 1.1.2 | No | DONE | Ported from vault, make/take/refund, 1 test passes |
| stablecoin | 1.1.2 | No | DONE | Ported to 1.1.2, 18 tests pass |
| stableswap | 1.1.2 | No | DONE | Ported from vault, 12 inline tests pass |
| x402-demo | N/A | Yes | DONE | Frontend only (Next.js + x402), ported from vault, missing CatsComponent added |
| rwa-labubu | 1.1.2 | Yes | DONE | Program ported to 1.1.2, frontend copied, 3 inline litesvm tests pass. Token-2022 CPI tests pending (needs spl-token-2022.so). |
| prediction-market | 1.1.2 | Yes | DONE | Program ported to 1.1.2, frontend copied, 8 anchor-litesvm tests pass. |
| private-transfers-starter | 1.1.2 | No | DONE | Starter skeleton ported to 1.1.2, 5 litesvm tests pass |
| private-transfers-main | 1.0.0-rc.2 | Yes | OPEN | |
| private-transfers-step-1 | 1.0.0-rc.2 | Yes | OPEN | |
| private-transfers-step-2 | 1.0.0-rc.2 | Yes | OPEN | |
| private-transfers-step-3 | 1.0.0-rc.2 | Yes | OPEN | |
| private-transfers-step-4 | 1.0.0-rc.2 | Yes | OPEN | |

Statuses: OPEN, IN PROGRESS, DONE, BLOCKED