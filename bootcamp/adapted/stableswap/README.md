# StableSwap — Security Audit Findings

## 1. Oracle Feed Identity Exploit (Context Bypass)

**Issue:** In `AddLiquidity` and `Swap`, `oracle_price_feed_a` and `oracle_price_feed_b` are passed as `UncheckedAccount` profiles. While `load_pair_status` runs standard key equivalence validations against the caller's inputs, not all instruction entry gateways fully enforce that these parameters strictly map back to the immutable configuration properties (`pool.oracle_config.oracle_a` and `oracle_b`) stored in state.

**Fix:** Implement strict boundary assertions to prevent fake oracle injection attacks.

---

## 2. Pyth Consensus Timestamp Spoofing (Stale Data Vector)

**Issue:** In `oracle.rs` inside `select_recent_price`, the codebase evaluates price freshness by comparing cluster time against `price_account.timestamp`. In Pyth layouts, this field tracks local account storage slot updates rather than the true consensus aggregate generation time (`price_account.agg.pub_slot` or aggregate status sub-properties).

**Fix:** Refactor age validation to use the actual consensus timestamp, and change the absolute difference `.abs_diff()` safety check to strictly ensure cluster clock time >= publishing time to prevent clock-drift manipulation.

---

## 3. Mismatched Dynamic Fee Stress Metrics (Math Boundary Breach)

**Issue:** In `dynamic_fees.rs`, `imbalance_bps` is mathematically capped at 10,000 basis points (100% of total pool value). However, `oracle_deviation_bps` tracks raw divergence between two asset prices and is structurally unbounded (e.g., if one asset price triples, deviation can skyrocket past 20,000 BPS). Combining these two mismatched metrics using a raw `.max()` comparator creates a flawed comparison when capped against `depeg_threshold_bps`.

**Fix:** Standardize or cap `oracle_deviation_bps` to match the 10,000 basis points scale before resolving stress states.

---

## 4. Duplicate Deserialization Performance Footprint (Compute Unit Bloat)

**Issue:** In `swap.rs`, the program manually parses and deserializes all remaining accounts inside `validate_remaining_accounts`. Immediately afterward, `read_reserves` re-reads the exact same byte slices and deserializes the vaults a second time within the same transaction footprint.

**Fix:** Optimize to pass already-deserialized token account state data directly, cutting down compute unit utilization.