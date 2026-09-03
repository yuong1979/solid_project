# Decision Log

## Accepted / KEEP

| Concept | Reasoning | Priority |
|---|---|---|
| Intent / JIT liquidity as future market layer | Capital efficient, less idle liquidity, professional inventory management. Major weakness: fillers may stop quoting during extreme volatility. Not a sole peg mechanism. | Later research |
| Batch / auction / solver execution | Potentially reduces stale-price arbitrage, sandwiching, adverse selection, LVR. | Later research |
| Solana-specific redemption engineering (rate buckets, bitmaps, bucketed account sets) | Liquity V2 redemption ordering may need Solana-specific implementation. Engineering problem separate from current peg-liquidity research. | Later engineering |
| Terra/UST above-peg lesson as research question | AMM does not need to carry entire peg-defense burden. Investigate safe collateralized above-peg arbitrage/supply-expansion mechanism. Do NOT assume it exists. | Parallel research |

## Under Testing / TEST

| Concept | Reasoning | Priority |
|---|---|---|
| XUSD/JitoSOL AMM + existing redemption as baseline | Smallest plausible market architecture. Determine HOW IT FAILS before adding mechanisms. | Highest |
| Moving / oracle-centered PIL | Reward zone moves, not LP capital. Avoids protocol custody. Risks: oracle manipulation, LP latency, incentive gaming, adverse selection. | After baseline failure modes known |
| Directional dynamic fees | Trades worsening peg deviation pay more; peg-restoring trades pay less. Risks: complexity, manipulation, suppressing price discovery. Only if baseline fees prove insufficient. | After Meteora native fees evaluated |
| Inventory-sensitive fees | Trades consuming scarce asset cost more; inventory-restoring trades cost less. Protects scarce inventory. Only if modeling demonstrates meaningful exhaustion problems. | After Meteora native fees evaluated |
| Meteora native dynamic fees | Investigate before designing custom fee machinery. Native volatility-sensitive fees may reduce need for custom mechanisms. Do NOT assume they understand XUSD peg direction. | After moving PIL evaluated |
| Cold-start bootstrap mechanisms | No adoption → little liquidity → poor trading → difficult adoption. Community/LST bootstrap vault considered but carries recursive/leverage risks. Permanent zero-interest borrowing disfavored. | Open |
| Safe collateralized above-peg arbitrage branch | Could XUSD have a genuinely collateralized supply-expansion mechanism without Terra-style reflexivity? Do NOT assume it exists. | Parallel |

## Rejected / REJECT

| Concept | Reasoning |
|---|---|
| Permanent USDC/USDT dependence as final architecture | Strongly disfavored. May be useful as research comparisons only. |
| Permanent USDS/XUSD POL as final architecture | Not accepted; POL changes WHO owns liquidity, not the underlying LP economics. |
| USDS failure triggering CDP system shutdown | Unacceptable dependency on external stablecoin. |
| Pull-only refund ledger as substitute for settlement accounting | Rejected as inadequate accounting. |
| Arbitrary POL ratios (50% circulating, 100% debt) as safety thresholds | No mathematical basis. |
| Permanent zero-interest borrowing | Weakens recurring borrower-interest economics. |
| Borrower subsidy machinery as current core priority | Premature before market architecture is understood. |
| Fixed permanent dollar-wide LST liquidity ranges | Cannot work when LST/USD moves continuously. |
| Naive oracle-following protocol-owned active rebalancing | Capital at risk, oracle-dependent, no demonstrated necessity. |
| Huge exit/redemption/swap fees suppressing genuine price discovery | Hides rather than fixes depegs. |
| Multi-asset pools recreating centralized-stablecoin dependence | Reintroduces the dependence being designed away from. |
| Bridged BOLD as core dependency | Adds bridge dependency. |
| Mandatory restrictive routers freezing swaps during volatility | Prevents arbitrage when most needed. |
| Claims that liquidity bins automatically "teleport" around oracle price without actor repositioning capital | Physically impossible. |
| Materially changing Liquity redemption ordering merely to shield borrowers via Stability Pool without strong justification | Redemption ordering by rate is a core Liquity V2 feature. |
| Terra/LUNA-style reflexive endogenous backing | Death spiral by construction. SOL being larger than LUNA does not eliminate structural problem. |

## Open Questions / Backlog

| Question | Status |
|---|---|
| How to bootstrap XUSD liquidity at cold start? | Open. No solution accepted yet. |
| Does a safe collateralized above-peg arbitrage mechanism exist? | Research question, not assumed. |
| Are redemption subsidies useful, or do they pay arbitrageurs for trades already profitable? | Low priority. Revisit only if redemption insufficient due to execution costs, latency, or capacity. |
| Does baseline AMM + redemption fail in ways that justify additional mechanisms? | This is the primary research question. |

### Current priority ordering

1. Model baseline (AMM + redemption), find failure modes
2. Test moving PIL against failures it can address
3. Evaluate Meteora native dynamic fees
4. Add custom directional/inventory-sensitive fees only if justified
5. Stress-test resulting peg behavior
6. Revisit POL only after market architecture is viable