# Bootcamp Porting

## Context

The Solana bootcamp tutorials at
https://github.com/solana-foundation/solana-bootcamp-2026 target Anchor
1.0.0-rc.2. Our environment is pinned to Anchor 0.32.1 + Solana 4.1.1.

The vault at `/workspace/vault/` holds the original (unmodified) source from
the bootcamp repo. We are porting each project to work with Anchor 0.32.1.

## Target Versions

| Tool | Version |
|------|---------|
| Solana CLI | 4.1.1 |
| Anchor CLI | 0.32.1 |
| anchor-lang crate | 0.32.1 |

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
    voting/                 (example — each gets its own anchor init)
    escrow/
    ...
```

`adapted/` projects are created with `anchor init <name>` then ported. Each is
its own independent Anchor project — can be built, tested, and deployed
separately.

## Porting Workflow (per project)

1. **Create scaffold:** `anchor init adapted/<name>` inside /workspace
2. **Copy program source:** Replace scaffold program files with vault source
   (lib.rs, etc.), keeping scaffold's Cargo.toml as base
3. **Fix Cargo.toml:** Update `package.name`, add needed dependencies
4. **Fix lib.rs:** Rewrite 1.x API patterns to 0.32.1 equivalents
5. **Copy test files:** From vault or write new ones for 0.32.1
6. **Fix test imports:** Update to `@coral-xyz/anchor` and 0.32.1 patterns
7. **Build:** `anchor build` — fix until green
8. **Test:** `anchor test` — fix until green
9. **Mark complete** in the checklist below

## Progress Tracker

| Project | Anchor Ver | Frontend | Status | Notes |
|---------|-----------|----------|--------|-------|
| voting | 1.0.0-rc.2 | No | OPEN | First project to port |
| escrow | 1.0.0-rc.2 | No | OPEN | |
| stablecoin | 1.0.0-rc.2 | No | OPEN | |
| stableswap | 1.0.0-rc.2 | No | OPEN | Has vendor/ deps |
| x402-demo | N/A | Yes | OPEN | Frontend only, no Anchor |
| rwa-labubu | 0.31.1 | Yes | OPEN | Close to 0.32.1 |
| prediction-market | 0.31.1 | Yes | OPEN | Close to 0.32.1 |
| private-transfers-starter | 1.0.0-rc.2 | Yes | OPEN | Multi-step, complex |
| private-transfers-main | 1.0.0-rc.2 | Yes | OPEN | |
| private-transfers-step-1 | 1.0.0-rc.2 | Yes | OPEN | |
| private-transfers-step-2 | 1.0.0-rc.2 | Yes | OPEN | |
| private-transfers-step-3 | 1.0.0-rc.2 | Yes | OPEN | |
| private-transfers-step-4 | 1.0.0-rc.2 | Yes | OPEN | |

Statuses: OPEN, IN PROGRESS, DONE, BLOCKED