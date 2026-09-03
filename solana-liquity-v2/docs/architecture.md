# Architecture

## Current Accepted Architecture

**Project:** XUSD — a Liquity V2-style CDP stablecoin on Solana.

Primary objectives:

- strong USD peg;
- crypto-native collateral;
- minimal dependence on centralized stablecoins;
- minimal governance/admin/multisig attack surface;
- censorship resistance;
- permissionless operation;
- ideally immutable core contracts;
- autonomous long-term operation;
- simplicity.

**Design philosophy:** Build the smallest state machine that can safely survive. Every added mechanism must answer:
1. What failure does it prevent?
2. What failure modes does it introduce?
3. Is the added complexity worth it?

**Starting architecture:** Liquity V2 fork, not a blank-sheet stablecoin. The inherited/adapted monetary core includes:

- overcollateralized Troves (CDPs);
- liquidations;
- Stability Pools;
- user-selected borrowing interest rates;
- redemption;
- Liquity V2-style redemption ordering based on borrower interest rates;
- collateral branches where applicable.

**Conceptual separation of roles:**

| Layer | Role |
|---|---|
| Stability Pool / Liquidations | Solvency protection — processes bad debt |
| Redemption | Economic peg arbitrage when XUSD trades below $1 |
| Secondary-Market Liquidity | Continuous trading and price discovery around $1 |

**Failure containment principle:** Failure of secondary liquidity must NOT destroy the monetary core.

Desired failure containment:

```
liquidity mechanism fails
→ spreads/slippage worsen
→ redemption/core mechanisms remain operational
→ CDP accounting and solvency survive
```

Architectures to avoid:

```
liquidity mechanism fails
→ protocol insolvency, global shutdown, frozen collateral, destruction of monetary core
```

## Components

Accepted components are limited to the inherited Liquity V2 monetary core listed above. No additional components have been accepted yet.

## Explicit Non-Goals

- Permanent USDC/USDT dependence as core infrastructure
- Protocol-Owned Liquidity as accepted architecture (KEEP for later research)
- Permanent zero-interest borrowing
- Terra/LUNA-style reflexive endogenous backing
- Arbitrary POL ratios as mathematical safety thresholds
- Fixed permanent dollar-wide LST liquidity ranges
- Naive oracle-following protocol-owned active rebalancing
- Huge exit/redemption/swap fees that suppress genuine price discovery
- Multi-asset pools recreating centralized-stablecoin dependence
- Bridged BOLD as a core dependency
- Mandatory restrictive routers freezing swaps during volatility
- Material changes to Liquity redemption ordering without strong justification