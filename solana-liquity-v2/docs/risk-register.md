# Risk Register

## Critical Risks

| Risk | Description | Status |
|---|---|---|
| **Liquidity failure contaminating monetary core** | Secondary-liquidity failure leads to protocol insolvency, frozen collateral, or global shutdown instead of merely degraded trading. | Design constraint requires containment; mitigation not yet proven. |
| **Oracle manipulation / staleness** | Moving PIL, directional fees, or other oracle-dependent mechanisms rely on price feeds. Manipulation or staleness could misallocate incentives or trigger wrong fee regimes. | Unmitigated — oracle architecture not selected. |
| **Terra-style reflexivity** | Designing a mechanism where defending XUSD destroys or reflexively inflates its backing asset, creating a death spiral. SOL being larger than LUNA does not eliminate this. | Strongly rejected from architecture; guard against accidental reintroduction. |
| **POL capital drain** | If protocol-owned liquidity follows a structurally loss-making LP strategy (LVR/adverse selection), the protocol itself can be continuously drained. | POL is not accepted architecture; risk applies only if later accepted. |

## Serious Risks

| Risk | Description | Status |
|---|---|---|
| **LP LVR / adverse selection** | Liquidity providers (external or protocol) may lose to informed traders, especially during volatile LST moves. Could make LP participation uneconomical. | Open — a primary modeling question. |
| **One-sided inventory / liquidity exhaustion** | AMM becomes strongly imbalanced; scarce asset disappears from the pool. | Open — inventory-sensitive fees are one TEST response. |
| **LST depeg / failure** | The underlying LST (e.g., JitoSOL) deviates from SOL or experiences a consensus/slashing failure. | Open — LST selection is not finalized. |
| **Centralized stablecoin dependence** | USDC/USDT becomes essential peg infrastructure that cannot be replaced. | Strongly disfavored; may be useful as research comparison only. |
| **Bridge dependency** | Bridged BOLD or other bridged assets become core dependencies, introducing bridge failure risk. | Rejected as core dependency. |
| **Fee mechanisms suppressing price discovery** | High or asymmetric fees prevent arbitrage from correcting a depeg, hiding rather than fixing the problem. | Open — a risk for directional/inventory-sensitive fee TEST items. |
| **Cold-start liquidity** | No adoption → little liquidity → poor trading → difficult adoption cycle. | Open — no bootstrap mechanism accepted yet. |
| **Solana congestion** | Network congestion delays arbitrage transactions, redemptions, or liquidations during volatile periods. | Open — Solana-specific risk. |

## Assumptions Requiring Validation

| Assumption | Related to |
|---|---|
| LP response latency under moving PIL is acceptable | Moving PIL TEST |
| Incentive gaming can be sufficiently prevented | Moving PIL TEST |
| Reward-zone width can be chosen effectively | Moving PIL TEST |
| Oracle remains safe under fast SOL/LST moves | Moving PIL, directional fees TEST |
| Baseline AMM + redemption fails in identifiable, specific ways | Primary modeling question |
| Meteora native dynamic fees address some LP problems without custom machinery | Meteora TEST |

## Mitigations / Status

The primary mitigation strategy is architectural: secondary-liquidity failure must be contained so it degrades trading but does not threaten the monetary core. This is a design constraint, not a proven mitigation. No specific technical mitigations have been accepted yet.