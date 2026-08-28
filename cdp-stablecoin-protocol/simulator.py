#!/usr/bin/env python3
"""CDP Stablecoin pro-rata deficit-weighted simulator + grid-search orchestrator.

Faithful implementation of the Sovereign Yield Router (SYR) allocation model
described in cdp-stablecoin-spec-v3.md, §5.3 (pro-rata deficit
weighting) and Appendix D (grid-search framework). Reads parameters from
config.json in the same directory.

Usage:
    python3 simulator.py demo          # single 3-hour crash example (prints table)
    python3 simulator.py grid          # full grid search over config.json parameters
    python3 simulator.py grid --limit N# cap grid at N permutations (smoke test)
    python3 simulator.py single        # one run with defaults, prints per-step table
"""

import csv
import itertools
import json
import sqlite3
import sys
from pathlib import Path

pd = None
HERE = Path(__file__).resolve().parent
DEFAULT_CONFIG_PATH = HERE / "config.json"
DEFAULT_OUTPUT_DB = HERE / "simulation_results.sqlite3"
DEFAULT_OUTPUT_CSV = HERE / "simulation_results.csv"

HOURS_PER_YEAR = 8760


def load_config(path=DEFAULT_CONFIG_PATH):
    with open(path) as fh:
        return json.load(fh)


class SovereignCDPSimulator:
    """Core protocol engine. Deficit formulas mirror §5.3 exactly."""

    def __init__(self, config=None, overrides=None):
        cfg = config or load_config()
        consts = cfg["protocol_constants"]
        sims = cfg["simulation_defaults"]

        self.alpha_sp = consts["alpha_sp"]
        self.alpha_linear = consts["alpha_linear"]
        self.circuit_breaker_threshold = consts["circuit_breaker_w_total_threshold"]
        self.bad_debt_fraction = consts["liquidation_bad_debt_fraction_of_drop"]

        self.k_sp = sims.get("k_sp", 0.25)
        self.k_red = sims.get("k_red", 0.20)

        self.release_window_peacetime_hours = consts.get(
            "release_window_peacetime_hours", 72
        )
        self.release_window_alert_hours = consts.get("release_window_alert_hours", 336)
        self.treasury_buffer_multiplier = consts.get("treasury_buffer_multiplier", 3.0)
        self.mint_fee_pct = consts.get("mint_fee_pct", 0.01)
        self.maintenance_rate_pct = consts.get("maintenance_rate_pct", 0.001)
        self.distress_refund_window_hours = consts.get(
            "distress_refund_window_hours", 336
        )

        self.sol_price = sims["starting_sol_price"]
        self.treasury_lst_units = sims.get("starting_treasury_lst_units", 0.0)
        self.vault_debt = sims["starting_vault_debt"]
        # One-time upfront mint fee (§4.1) pre-stocks the defense shield: the
        # outstanding loan book already paid mint_fee_pct at origination.
        self.mint_fee_collected = self.vault_debt * self.mint_fee_pct
        self.treasury_lst_units += self.mint_fee_collected / self.sol_price
        self.distress_hours = 0
        self.psm_debt = sims["starting_psm_debt"]
        self.stability_pool = sims["starting_stability_pool"]
        self.redemption_reserve = sims["starting_redemption_reserve"]
        self.psm_reserve_inf = sims["starting_psm_reserve_inf"]

        self.borrower_overflow_distributed = 0.0
        self.pending_overflow = 0.0
        self.system_insolvent = False
        self.liquidation_queue = []

        if overrides:
            for key, val in overrides.items():
                setattr(self, key, val)

    def get_psm_solvency_ratio(self):
        current_asset_value = self.psm_reserve_inf * self.sol_price
        if self.psm_debt == 0:
            return 1.0
        return current_asset_value / self.psm_debt

    def get_s_ratio(self):
        if self.vault_debt == 0:
            return 1.0
        return self.stability_pool / self.vault_debt

    def get_deficits_and_w_total(self):
        c_red = self.vault_debt * self.k_red
        r_psm = self.get_psm_solvency_ratio()
        d_psm = max(0.0, 1.0 - r_psm) ** self.alpha_linear
        s_ratio = self.get_s_ratio()
        d_sp = max(0.0, (self.k_sp - s_ratio) / self.k_sp) ** self.alpha_sp
        d_red = max(0.0, (c_red - self.redemption_reserve) / c_red) ** self.alpha_linear
        w_total = d_psm + d_sp + d_red
        return d_psm, d_sp, d_red, w_total

    def run_crank_turn(self, hourly_revenue):
        d_psm, d_sp, d_red, w_total = self.get_deficits_and_w_total()
        if w_total > 0:
            self.distress_hours += 1
            share_psm = d_psm / w_total
            share_sp = d_sp / w_total
            share_red = d_red / w_total
            if self.sol_price > 0:
                self.psm_reserve_inf += (hourly_revenue * share_psm) / self.sol_price
            self.stability_pool += hourly_revenue * share_sp
            self.redemption_reserve += hourly_revenue * share_red
            return {
                "w_total": w_total,
                "path": "triage",
                "share_psm": share_psm,
                "share_sp": share_sp,
                "share_red": share_red,
                "borrower_overflow": 0.0,
                "borrower_overflow_released": 0.0,
                "pending_overflow": self.pending_overflow,
                "release_window_hours": self.release_window_alert_hours,
                "release_frozen": True,
                "treasury_lst_build": 0.0,
            }
        # Peacetime: first fill the over-provisioning Treasury LST buffer (§4.1).
        # Overflow to borrowers only once the buffer reaches its target.
        buffer_value = self.treasury_lst_units * self.sol_price
        buffer_target = self.vault_debt * self.treasury_buffer_multiplier
        shortfall = max(0.0, buffer_target - buffer_value)
        build = min(hourly_revenue, shortfall)
        self.treasury_lst_units += build / self.sol_price if self.sol_price > 0 else 0.0
        surplus = hourly_revenue - build
        self.pending_overflow += surplus
        released = self.pending_overflow / self.release_window_peacetime_hours
        self.pending_overflow -= released
        self.borrower_overflow_distributed += released
        return {
            "w_total": 0.0,
            "path": "peacetime",
            "share_psm": 0.0,
            "share_sp": 0.0,
            "share_red": 0.0,
            "borrower_overflow": released,
            "borrower_overflow_released": released,
            "pending_overflow": self.pending_overflow,
            "release_window_hours": self.release_window_peacetime_hours,
            "release_frozen": False,
            "treasury_lst_build": build,
        }

    def process_pending_liquidations(self, current_step):
        pending = []
        applied = 0.0
        for amount, process_at in self.liquidation_queue:
            if process_at <= current_step:
                self.stability_pool -= amount
                self.vault_debt -= amount
                applied += amount
                if self.stability_pool < 0:
                    self.system_insolvent = True
                    self.stability_pool = 0
            else:
                pending.append((amount, process_at))
        self.liquidation_queue = pending
        return applied

    def simulate_market_event(
        self, price_drop_pct, panic_redemptions_usd, current_step=0, liquidation_delay=0
    ):
        self.sol_price *= 1.0 - price_drop_pct
        self.redemption_reserve -= panic_redemptions_usd
        if self.redemption_reserve < 0:
            self.system_insolvent = True
            self.redemption_reserve = 0
        if price_drop_pct > 0.05:
            bad_debt_to_clear = self.vault_debt * (
                price_drop_pct * self.bad_debt_fraction
            )
            if liquidation_delay <= 0:
                self.stability_pool -= bad_debt_to_clear
                self.vault_debt -= bad_debt_to_clear
                if self.stability_pool < 0:
                    self.system_insolvent = True
                    self.stability_pool = 0
            else:
                process_at = current_step + liquidation_delay
                self.liquidation_queue.append((bad_debt_to_clear, process_at))

    def snapshot(self, step, crank_result):
        d_psm, d_sp, d_red, w_total = self.get_deficits_and_w_total()
        return {
            "step": step,
            "sol_price": round(self.sol_price, 4),
            "vault_debt": round(self.vault_debt, 2),
            "psm_debt": round(self.psm_debt, 2),
            "stability_pool": round(self.stability_pool, 2),
            "redemption_reserve": round(self.redemption_reserve, 2),
            "psm_reserve_usd": round(self.psm_reserve_inf * self.sol_price, 2),
            "treasury_lst_usd": round(self.treasury_lst_units * self.sol_price, 2),
            "treasury_lst_build_step": round(crank_result["treasury_lst_build"], 2),
            "distress_hours_accum": self.distress_hours,
            "r_psm": round(self.get_psm_solvency_ratio(), 4),
            "s_ratio": round(self.get_s_ratio(), 4),
            "w_total": round(w_total, 4),
            "path": crank_result["path"],
            "borrower_overflow_step": round(crank_result["borrower_overflow"], 2),
            "pending_overflow": round(crank_result["pending_overflow"], 2),
            "release_window_hours": crank_result["release_window_hours"],
            "release_frozen": 1 if crank_result["release_frozen"] else 0,
            "circuit_breaker_active": 1
            if w_total > self.circuit_breaker_threshold
            else 0,
            "system_insolvent": 1 if self.system_insolvent else 0,
        }


def build_crash_scenario(scenario_cfg):
    total_steps = scenario_cfg["total_steps"]
    crash_steps = max(1, scenario_cfg["crash_steps"])
    total_drop = scenario_cfg["total_price_drop_pct"]
    peak_redemption = scenario_cfg["peak_panic_redemption_usd"]
    decay_steps = max(1, scenario_cfg["redemption_decay_steps"])

    per_step_drop = 1.0 - (1.0 - total_drop) ** (1.0 / crash_steps)
    schedule = []
    for step in range(total_steps):
        if step < crash_steps:
            drop = per_step_drop
            redemption = peak_redemption * max(0.0, 1.0 - step / decay_steps)
        else:
            drop = 0.0
            redemption = 0.0
        schedule.append((drop, redemption))
    return schedule


def hourly_revenue_for(sim, staking_apy, fee_rate, swap_volume_hourly, borrow_rate):
    """Framework revenue model — R1 + R2 + R3 (per §4.1, mint-fee era).

    R1 = staking yield on the debt base (bear-market floor).
    R2 = pINF curve swap fees = hourly swap volume × fee rate (per-trade fee constant).
    R3 = thin maintenance stream = debt × maintenance_rate_pct ÷ HOURS_PER_YEAR
         (0.1% — covers long/forever-loan operating costs only).
    Defense pre-stocking is NOT streamed: it comes from the one-time mint fee
    (mint_fee_pct × debt) collected at origination and already in the Treasury.
    Returns (total_hourly, components_dict).
    """
    staking = sim.vault_debt * staking_apy / HOURS_PER_YEAR
    swap_fees = swap_volume_hourly * fee_rate
    maintenance = sim.vault_debt * sim.maintenance_rate_pct / HOURS_PER_YEAR
    total = staking + swap_fees + maintenance
    return total, {
        "staking": staking,
        "swap_fees": swap_fees,
        "maintenance": maintenance,
    }


def market_rate_at_step(step, crash_steps, base_rate, crisis_rise):
    """Market-rate path: oscillates up to `crisis_rise` over the crash window, else base."""
    if step < crash_steps:
        frac = (step + 1) / max(1, crash_steps)
        return base_rate + crisis_rise * frac
    return base_rate


def swap_volume_hourly(base_volume_daily, behavior, step, crash_steps):
    """Effective hourly swap volume ($/hr) given the base daily volume + behavior.

    behavior: 'spike' → volume rises ~4x during crash span (panic churn).
              'flat'   → volume constant.
              'freeze' → volume collapses toward ~5% (liquidity dries).
    """
    daily = base_volume_daily
    if behavior == "spike":
        frac = min(1.0, (step + 1) / max(1, crash_steps))
        daily = base_volume_daily * (1.0 + 3.0 * frac)
    elif behavior == "freeze":
        frac = min(1.0, (step + 1) / max(1, crash_steps))
        daily = base_volume_daily * max(0.05, 1.0 - 0.95 * frac)
    return daily / 24.0


def run_scenario(config, run_label, param_values, scenario_cfg=None):
    scenario_cfg = scenario_cfg or config["scenario_defaults"]
    schedule = build_crash_scenario(scenario_cfg)

    defaults = config["simulation_defaults"].copy()
    for key in ("k_sp", "k_red", "alpha_sp"):
        if key in param_values:
            defaults[key] = param_values[key]

    sim = SovereignCDPSimulator(config, overrides=defaults)
    staking_apy = param_values.get(
        "staking_apy", config["simulation_defaults"].get("staking_apy", 0.065)
    )
    fee_rate = config["protocol_constants"].get("entry_exit_fee_pct", 0.003)
    volume_base = param_values.get("volume_base", 8000000.0)  # $ swap/day (base level)
    volume_behavior = scenario_cfg.get("volume_behavior", "flat")
    market_base_rate = scenario_cfg.get("market_base_rate", 0.03)
    crisis_rise = scenario_cfg.get("market_crisis_rise", 0.02)
    spread = param_values.get("spread", 0.015)
    crash_steps = scenario_cfg.get("crash_steps", 6)
    liq_delay = param_values.get("liquidation_delay_steps", 0)
    arb_threshold = param_values.get("arb_threshold", 0.01)

    history = []
    for step, (drop, redemption) in enumerate(schedule):
        sim.process_pending_liquidations(step)
        effective_redemption = redemption if redemption > 0 else 0.0
        sim.simulate_market_event(
            drop, effective_redemption, current_step=step, liquidation_delay=liq_delay
        )
        mrate = market_rate_at_step(step, crash_steps, market_base_rate, crisis_rise)
        borrow_rate = mrate + spread
        swap_vol = swap_volume_hourly(volume_base, volume_behavior, step, crash_steps)
        rev, rev_parts = hourly_revenue_for(
            sim, staking_apy, fee_rate, swap_vol, borrow_rate
        )
        crank = sim.run_crank_turn(rev)
        snap = sim.snapshot(step, crank)
        snap["run_label"] = run_label
        snap["arb_threshold"] = arb_threshold
        snap["staking_apy"] = staking_apy
        snap["volume_base"] = volume_base
        snap["volume_behavior"] = volume_behavior
        snap["spread"] = spread
        snap["market_rate"] = round(mrate, 4)
        snap["borrow_rate"] = round(borrow_rate, 4)
        snap["revenue_staking"] = round(rev_parts["staking"], 2)
        snap["revenue_swap"] = round(rev_parts["swap_fees"], 2)
        snap["revenue_maintenance"] = round(rev_parts["maintenance"], 2)
        snap["liquidation_delay_steps"] = liq_delay
        snap["k_sp"] = sim.k_sp
        snap["k_red"] = sim.k_red
        snap["alpha_sp"] = sim.alpha_sp
        snap["time_step_minutes"] = param_values.get("time_step_minutes", 60)
        history.append(snap)

    w_total_final = history[-1]["w_total"]
    insolvent = 1 if sim.system_insolvent else 0
    max_w_total = max(h["w_total"] for h in history)
    hours_in_triage = sum(1 for h in history if h["path"] == "triage")
    borrower_overflow_total = round(sim.borrower_overflow_distributed, 2)
    # borrower-cost metrics (§6.4): net effective rate proxy + LTV-strain proxy
    # LTV strain = how much the gross rate would push debt toward the 90% ceiling
    gross_rate = min(market_base_rate + spread, 1.0)  # annualized
    ltv_drift_proxy = (
        gross_rate * max(s["w_total"] for s in history) if history else 0.0
    )
    summary = {
        "run_label": run_label,
        "insolvent": insolvent,
        "max_w_total": round(max_w_total, 4),
        "final_w_total": round(w_total_final, 4),
        "hours_in_triage": hours_in_triage,
        "total_steps": len(history),
        "circuit_breaker_ever_active": 1
        if any(h["circuit_breaker_active"] for h in history)
        else 0,
        "final_sol_price": history[-1]["sol_price"],
        "final_stability_pool": history[-1]["stability_pool"],
        "final_redemption_reserve": history[-1]["redemption_reserve"],
        "final_r_psm": history[-1]["r_psm"],
        "final_s_ratio": history[-1]["s_ratio"],
        "borrower_overflow_total": borrower_overflow_total,
        "pending_overflow_final": round(sim.pending_overflow, 2),
        "final_treasury_lst_usd": round(
            sim.treasury_lst_units * history[-1]["sol_price"], 2
        ),
        "hours_treasury_building": sum(
            1 for h in history if h["treasury_lst_build_step"] > 0
        ),
        "mint_fee_collected": round(sim.mint_fee_collected, 2),
        "distress_hours": sim.distress_hours,
        "mint_fee_refund_rate": round(
            max(
                0.0,
                1.0 - sim.distress_hours / max(sim.distress_refund_window_hours, 1),
            ),
            4,
        ),
        "release_freeze_ever_active": 1
        if any(h["release_frozen"] for h in history)
        else 0,
        "net_effective_rate": round(
            gross_rate
            - (
                borrower_overflow_total
                / max(sim.vault_debt, 1)
                * HOURS_PER_YEAR
                / max(len(history), 1)
            ),
            4,
        ),
        "ltv_drift_proxy": round(ltv_drift_proxy, 4),
        "time_step_minutes": param_values.get("time_step_minutes", 60),
        "staking_apy": staking_apy,
        "volume_base": volume_base,
        "volume_behavior": volume_behavior,
        "spread": spread,
        "market_rate": round(market_base_rate + crisis_rise, 4),
        "borrow_rate": round(market_base_rate + crisis_rise + spread, 4),
        "arb_threshold": arb_threshold,
        "liquidation_delay_steps": liq_delay,
        "k_sp": sim.k_sp,
        "k_red": sim.k_red,
        "alpha_sp": sim.alpha_sp,
    }
    return history, summary


def _db_schema_for(conn, sample, table):
    """Create/clear one SQLite table from a sample dict's keys. Returns insert stmt + cols."""
    cur = conn.cursor()
    cur.execute(f"DROP TABLE IF EXISTS {table}")
    cols = list(sample.keys())
    defs = ", ".join(
        f'"{c}" REAL' if isinstance(sample[c], (int, float)) else f'"{c}" TEXT'
        for c in cols
    )
    cur.execute(f"CREATE TABLE {table} ({defs})")
    placeholders = ", ".join("?" for _ in cols)
    col_list = ", ".join('"' + c + '"' for c in cols)
    stmt = f"INSERT INTO {table} ({col_list}) VALUES ({placeholders})"
    conn.commit()
    return stmt, cols


def grid_search(
    config, output_db=DEFAULT_OUTPUT_DB, output_csv=DEFAULT_OUTPUT_CSV, limit=None
):
    """Streaming grid search: writes each run's steps + summary to SQLite as it goes,
    so the process never holds all rows in memory and survives OOM/> interrupt
    with a partially-populated DB rather than losing everything."""
    params = config["parameters"]
    keys = list(params.keys())
    value_lists = [params[k] for k in keys]
    combos = list(itertools.product(*value_lists))
    if limit:
        combos = combos[:limit]
    if not combos:
        print("[grid] no parameter combinations to run")
        return []

    conn = sqlite3.connect(str(output_db))
    cur = conn.cursor()

    combos_iter = iter(combos)
    first_combo = next(combos_iter)
    first_pv = dict(zip(keys, first_combo))
    first_label = "run_" + "_".join(f"{k}{v}" for k, v in first_pv.items())
    first_history, first_summary = run_scenario(config, first_label, first_pv)

    step_sql, step_cols = _db_schema_for(conn, first_history[0], "steps")
    sum_sql, sum_cols = _db_schema_for(conn, first_summary, "run_summaries")

    def insert_steps(history):
        cur.executemany(step_sql, [[row[c] for c in step_cols] for row in history])

    def insert_summary(summary):
        cur.execute(sum_sql, [summary[c] for c in sum_cols])

    insert_steps(first_history)
    insert_summary(first_summary)
    total_gap = len(combos) - 1
    insolvent = first_summary["insolvent"]
    all_summaries = [first_summary]
    idx = 1

    for combo in combos_iter:
        pv = dict(zip(keys, combo))
        label = "run_" + "_".join(f"{k}{v}" for k, v in pv.items())
        history, summary = run_scenario(config, label, pv)
        insert_steps(history)
        insert_summary(summary)
        insolvent += summary["insolvent"]
        all_summaries.append(summary)
        if idx % 50 == 0 or idx == total_gap:
            conn.commit()
            print(
                f"[grid] {idx}/{len(combos)} runs complete "
                f"(insolvent so far: {insolvent})"
            )
        idx += 1

    conn.commit()
    conn.close()

    with open(output_csv, "w", newline="") as fh:
        if all_summaries:
            writer = csv.DictWriter(fh, fieldnames=list(all_summaries[0].keys()))
            writer.writeheader()
            writer.writerows(all_summaries)

    print(
        f"[grid] done. {len(combos)} runs, {insolvent} insolvent. "
        f"DB -> {output_db}\n     CSV summaries -> {output_csv}"
    )
    return all_summaries


def demo():
    config = load_config()
    sim = SovereignCDPSimulator(config)
    hourly_rev = config["simulation_defaults"]["hourly_revenue_usd"]
    history = []
    for step, (drop, redemption) in enumerate(
        [(0.0, 0.0), (0.25, 500000.0), (0.0, 0.0)]
    ):
        sim.simulate_market_event(drop, redemption, current_step=step)
        crank = sim.run_crank_turn(hourly_rev)
        history.append(sim.snapshot(step + 1, crank))
    print_table(history)
    return history


def single():
    config = load_config()
    history, summary = run_scenario(
        config,
        "default_single",
        {
            "staking_apy": 0.065,
            "volume_base": 8000000.0,
            "spread": 0.015,
            "arb_threshold": 0.01,
            "liquidation_delay_steps": 1,
            "k_sp": 0.25,
            "k_red": 0.20,
            "time_step_minutes": 60,
        },
    )
    print_table(history)
    print("\n[summary]", json.dumps(summary, indent=2))
    return history, summary


def print_table(history):
    if not history:
        print("(no history)")
        return
    cols = [
        "step",
        "sol_price",
        "r_psm",
        "s_ratio",
        "w_total",
        "path",
        "stability_pool",
        "redemption_reserve",
        "circuit_breaker_active",
        "system_insolvent",
    ]
    try:
        import pandas as pd_local

        df = pd_local.DataFrame(history)[cols]
        print(df.to_string(index=False))
        return
    except ImportError:
        pass
    print("\t".join(cols))
    for h in history:
        print("\t".join(str(h.get(c, "")) for c in cols))


def main(argv):
    if not argv:
        print(__doc__)
        return 0
    mode = argv[0]
    if mode == "demo":
        demo()
    elif mode == "single":
        single()
    elif mode == "grid":
        config = load_config()
        limit = None
        if "--limit" in argv:
            i = argv.index("--limit")
            limit = int(argv[i + 1])
        grid_search(config, limit=limit)
    else:
        print(__doc__)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
