Adapted Solana Bootcamp Projects

Anchor 1.1.2 + Solana 3.1.10.

Each subdirectory is an independent Anchor project ported from the
solana-foundation/solana-bootcamp-2026 tutorials (originally Anchor 1.0.0-rc.2).

Projects
--------

  voting                — 5 tests via anchor-litesvm
  escrow                — make/take/refund, 1 test
  stablecoin            — 18 tests
  stableswap            — 12 inline tests
  x402-demo             — frontend only (Next.js + x402)
  rwa-labubu            — program + frontend, 3 litesvm tests
  prediction-market     — program + frontend, 8 anchor-litesvm tests
  private-transfers-starter — consolidated 5-step private-transfers program,
                              nullifier set, Merkle tree, ZK CPI.
                              9 litesvm tests.

How to build/test a project
-----------------------------

  cd adapted/<project>
  anchor build
  anchor test

Environment reference: BOOTCAMP-ENV.md at /workspace/BOOTCAMP-ENV.md