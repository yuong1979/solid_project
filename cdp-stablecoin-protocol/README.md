# CDP Stablecoin Protocol — Simulation Suite

Pro-rata deficit-weighted simulator + parametric grid-search framework for the
CDP stablecoin protocol's Sovereign Yield Router (SYR). Implements the model in
`cdp-stablecoin-spec-v3.md`, §5.3 (allocation math) and Appendix D
(grid-search framework).

## Files

| File | Purpose |
|---|---|
| `cdp-stablecoin-spec-v3.md` | Full design spec (body §1–§7 + Appendices A–D). Appendix D documents the simulation framework. |
| `cdp-stablecoin-overview.md` | One-page protocol overview. |
| `simulator.py` | Core `SovereignCDPSimulator` class + grid-search orchestrator + 3 run modes. |
| `config.json` | Parameter matrix (ranges + defaults) read by `simulator.py`. Edit this to tune the grid. |
| `requirements.txt` | Python deps (`pandas`). |
| `.venv/` | Project virtualenv (created below; git-ignored). |

## Setup (one-time)

The simulator runs inside a project venv. Create it and install deps:

```bash
cd cdp-stablecoin-protocol
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

> pandas is the only dependency. It is used only for pretty-printing the demo
> table; the core engine and grid search use only the stdlib, so the simulator
> still runs (with plainer tabular output) if pandas is absent.

## Running

All commands use the venv's interpreter (`.venv/bin/python3`). Three modes:

```bash
# 1. demo — reproduces the doc's 3-hour crash example, prints a table.
.venv/bin/python3 simulator.py demo

# 2. single — one full 72-hour (72-iteration) scenario with defaults, prints per-iteration table + summary.
.venv/bin/python3 simulator.py single

# 3. grid — full parametric grid search over every parameter combination in config.json.
#    Writes simulation_results.sqlite3 (per-hour + per-run tables) and simulation_results.csv (run summaries).
cd <project> && python3 simulator.py grid

#    grid smoke test (cap at N permutations):
cd <project> && python3 simulator.py grid --limit 20
```

(Inside the Docker sandbox use `.venv/bin/python3`; on the host the `.venv` is not
synced, so use plain `python3` — deps are stdlib + optional pandas.)

## What the grid search does

The simulator is a **time-lapse of the protocol**. It takes one set of parameter
values (e.g. `alpha_sp=2.0`, `spread=1.5%`) and plays out what happens hour by hour
over **72 hours (3 days)**. Each hour is one **iteration** — the simulator runs its
full sequence for that hour: apply price changes, collect revenue, check pool
health, split revenue, record the results.

- **One test (one "run")** = one set of parameter values, played across 72 iterations (= 72 hours = 3 days).
- **Grid search (or "test-every-value")** = running that same 72-hour test once for *every* combination of every parameter value in `config.json`.

Example: if `alpha_sp` has `[0.5, 1.0]` and `spread` has `[0.5%, 1.5%]`, the grid runs 4 tests total, each 72 iterations long:

```
Test 1: alpha_sp=0.5, spread=0.5%  → 72 hours of simulation
Test 2: alpha_sp=0.5, spread=1.5%  → 72 hours of simulation
Test 3: alpha_sp=1.0, spread=0.5%  → 72 hours of simulation
Test 4: alpha_sp=1.0, spread=1.5%  → 72 hours of simulation
```

For every combination in `config.json` → `parameters` (an 8-dimensional grid:
staking_apy, volume_base, spread, arb_threshold, liquidation_delay_steps,
k_sp, k_red, alpha_sp), `simulator.py`:

1. Builds a 72-hour crash scenario: a ~35% SOL drawdown spread over the first 6
   hours, with decaying panic redemptions over 12 hours, a market-rate path (rises
   during the crisis), and a volume behavior (`spike | flat | freeze`).
2. Computes hourly revenue as **R1 + R2 + R3** — staking yield + swap fees
   (`volume × 0.3%`) + thin maintenance stream (`debt × 0.1%`). Defense is
   pre-stocked by the **one-time mint fee** (already in the Treasury at start).
   Runs the SYR each hour: computes the PSM/Stability/Redemption deficit weights
   and `W_Total`, routes hourly revenue via Path A (peacetime → **first fills the
    Treasury LST over-provisioning buffer**, then overflow, metered on a paced 3-day
    release window) or Path B (triage → pro-rata split, overflow release frozen),
    evaluates the circuit breaker.
3. Records every hour and a per-run summary **streaming to SQLite as it goes**,
   so the process never buffers all rows in memory and a partial run (killed /
   OOM) still leaves the completed rows in the DB.

### Example timeline (first 12 hours of a run)

```
Hour 0:  SOL price drops $100 → $93.10.   $180,000 panic redemption drains
         Redemption Reserve.  ~$345,000 bad debt liquidated from Stability Pool.
         Revenue collected (~$120/hr) and split across impaired pools.
Hour 1:  SOL price drops $93.10 → $86.73.  $165,000 redemption drain (decaying).
           ~$333,000 bad debt liquidated.
Hour 2–5: price keeps falling toward $65.00; redemptions and bad debt continue
           shrinking each hour.
Hour 6:   price stops falling at $65.00.  Redemptions continue decaying.
Hour 12:  redemptions reach $0.  Pure healing phase begins — for the remaining
           60 hours there are no new shocks, only revenue collection and pool healing.
```

Each run is a permutation of the ranges. Use `--limit` for a quick smoke test.

## Output schema

**`simulation_results.sqlite3`** — two tables:

- `steps` — one row per simulated step per run. Key columns: `run_label`,
  `step`, `sol_price`, `vault_debt`, `psm_debt`, `stability_pool`,
  `redemption_reserve`, `psm_reserve_usd`, `r_psm`, `s_ratio`, `w_total`,
  `path` (`peacetime`/`triage`), `borrower_overflow_step` (what was actually
  released that hour), `pending_overflow` (surplus accrued but not yet released),
  `release_window_hours`, `release_frozen` (1 during alert),
  `treasury_lst_usd` (current Treasury LST buffer value),
  `treasury_lst_build_step` (revenue diverted to the buffer that hour),
  `distress_hours_accum` (hours the shield was bleeding so far),
  `circuit_breaker_active`, `system_insolvent`, plus the parameter columns.
- `run_summaries` — one row per run. Key columns: `run_label`, `insolvent`,
  `max_w_total`, `final_w_total`, `hours_in_triage`, `circuit_breaker_ever_active`,
  `borrower_overflow_total`, `pending_overflow_final` (surplus still unreleased at
  the end — capital drag), `release_freeze_ever_active`,
  `final_treasury_lst_usd` (buffer end value), `hours_treasury_building`
  (hours revenue was diverted to filling the buffer),
  `mint_fee_collected` (one-time upfront fee on the loan book),
  `distress_hours` (total bleeding hours), `mint_fee_refund_rate`
  (fraction of the mint-fee deposit the borrowers recover), plus the parameter
  columns.

**`simulation_results.csv`** — the `run_summaries` table in flat CSV form.

## Spotting failure patterns (query the DB)

These are the three classic DeFi failure modes from Appendix D. Run them against
`simulation_results.sqlite3` after a grid run:

```bash
.venv/bin/python3 - <<'PY'
import sqlite3
conn = sqlite3.connect("simulation_results.sqlite3")

# 1. "Too-Slow-to-Heal" Loop: not insolvent, but W_Total > 0 for > 48 straight hours.
#    (tune k_sp / k_red UP — caps too low to gain defensive traction)
print("--- Too-Slow-to-Heal candidates ---")
print(conn.execute("""
    SELECT run_label, hours_in_triage, total_steps, max_w_total
    FROM run_summaries
    WHERE insolvent = 0 AND hours_in_triage > 48
    ORDER BY hours_in_triage DESC LIMIT 20
""").fetchall())

# 2. "Front-Running" Leak: Redemption Reserve empties before first liquidation.
#    (α weighting is off — over-defends liquidations, floor peg collapses)
print("--- Front-Running Leak candidates ---")
print(conn.execute("""
    SELECT s.run_label, MIN(s.step) AS first_zero_red
    FROM steps s
    WHERE s.redemption_reserve <= 0
    GROUP BY s.run_label
    ORDER BY first_zero_red LIMIT 20
""").fetchall())

# 3. "LTV Trap": breaks despite a SLOW price drop (slow step + high liq latency).
print("--- LTV Trap candidates ---")
print(conn.execute("""
    SELECT run_label, insolvent, max_w_total, liquidation_delay_steps, time_step_minutes
    FROM run_summaries
    WHERE insolvent = 1 AND liquidation_delay_steps >= 3 AND time_step_minutes >= 30
    LIMIT 20
""").fetchall())
PY
```

## Tuning

Edit `config.json`:

- `parameters` — the grid ranges (the values permutated in `grid` mode; incl. `volume_base` $/day and the `mint_fee_pct` one-time defense fee).
- `protocol_constants` — α exponents, circuit-breaker threshold, fee %s (`entry_exit_fee_pct`), release-window hours, the Treasury over-provisioning buffer multiplier (`treasury_buffer_multiplier`, v1 = 3.0), the one-time mint fee (`mint_fee_pct`), the thin maintenance stream (`maintenance_rate_pct`, 0.1%), and the distress-refund window (`distress_refund_window_hours`).
- `simulation_defaults` — starting pool balances, debt, revenue, k_sp/k_red
  defaults used by `demo`/`single`.
- `scenario_defaults` — crash shape (total steps, crash steps, total drop %,
  peak redemption), plus the market-rate path (`market_base_rate`,
  `market_crisis_rise`) and `volume_behavior` (`spike | flat | freeze`).
  peak panic redemption, decay).

The doc lists every range's DeFi rationale in Appendix D ("Parameter matrix —
what to test & why"). All hard-coded values are **v1 candidates, TBD pending
simulation** — the point of the grid search is to find where they break.

## For the next agent

- Run `python3 sync_check.py` after any doc/parameter change to verify linked-doc consistency. Fix all errors before proceeding.
- The simulator is a *reference* model, not the production Rust/Anchor program.
  Its job is to find the breaking points of the v1 candidate parameters before
  audit.
- Core math to keep faithful: the three deficit formulas, the Path A / Path B
  split in `run_crank_turn` (these mirror §5.3 of the design doc exactly), the
  paced-overflow release in `run_crank_turn` (peacetime trickle at 1/72 of `pending_overflow`
  per hour; literal freeze in triage — mirrors §6.5), and the mint-fee refund
  accounting (distress-hour consumption — mirrors §6.6). If you change the
  allocation logic, update both the code and the doc together.
- `simulate_market_event` applies liquidations immediately when
  `liquidation_delay <= 0` (faithful to the doc's worked example) and queues them
  otherwise (to support the `liquidation_delay_steps` parameter).
- `process_pending_liquidations` must be called each step when delay > 0; it is
  invoked inside `run_scenario` (used by `single`/`grid`), not the bare `demo`.
