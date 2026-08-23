#!/usr/bin/env python3
"""CDP Stablecoin pro-rata deficit-weighted simulator + grid-search orchestrator.

Faithful implementation of the Sovereign Yield Router (SYR) allocation model
described in cdp-stablecoin-spec-v2.md, §5.3 (pro-rata deficit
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

        self.sol_price = sims["starting_sol_price"]
        self.vault_debt = sims["starting_vault_debt"]
        self.psm_debt = sims["starting_psm_debt"]
        self.stability_pool = sims["starting_stability_pool"]
        self.redemption_reserve = sims["starting_redemption_reserve"]
        self.psm_reserve_inf = sims["starting_psm_reserve_inf"]

        self.borrower_overflow_distributed = 0.0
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
            }
        self.borrower_overflow_distributed += hourly_revenue
        return {
            "w_total": 0.0,
            "path": "peacetime",
            "share_psm": 0.0,
            "share_sp": 0.0,
            "share_red": 0.0,
            "borrower_overflow": hourly_revenue,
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
            "r_psm": round(self.get_psm_solvency_ratio(), 4),
            "s_ratio": round(self.get_s_ratio(), 4),
            "w_total": round(w_total, 4),
            "path": crank_result["path"],
            "borrower_overflow_step": round(crank_result["borrower_overflow"], 2),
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


def hourly_revenue_for(sim, staking_apy, volume_multiplier):
    staking_yield_hourly = sim.vault_debt * staking_apy / HOURS_PER_YEAR
    return staking_yield_hourly * volume_multiplier


def run_scenario(config, run_label, param_values, scenario_cfg=None):
    scenario_cfg = scenario_cfg or config["scenario_defaults"]
    schedule = build_crash_scenario(scenario_cfg)

    defaults = config["simulation_defaults"].copy()
    for key in ("k_sp", "k_red"):
        if key in param_values:
            defaults[key] = param_values[key]

    sim = SovereignCDPSimulator(config, overrides=defaults)
    staking_apy = param_values.get(
        "staking_apy", config["simulation_defaults"].get("staking_apy", 0.065)
    )
    volume_multiplier = param_values.get("volume_multiplier", 1.0)
    liq_delay = param_values.get("liquidation_delay_steps", 0)
    arb_threshold = param_values.get("arb_threshold", 0.01)

    history = []
    for step, (drop, redemption) in enumerate(schedule):
        sim.process_pending_liquidations(step)
        effective_redemption = redemption if redemption > 0 else 0.0
        sim.simulate_market_event(
            drop, effective_redemption, current_step=step, liquidation_delay=liq_delay
        )
        rev = hourly_revenue_for(sim, staking_apy, volume_multiplier)
        crank = sim.run_crank_turn(rev)
        snap = sim.snapshot(step, crank)
        snap["run_label"] = run_label
        snap["arb_threshold"] = arb_threshold
        snap["staking_apy"] = staking_apy
        snap["volume_multiplier"] = volume_multiplier
        snap["liquidation_delay_steps"] = liq_delay
        snap["k_sp"] = sim.k_sp
        snap["k_red"] = sim.k_red
        snap["time_step_minutes"] = param_values.get("time_step_minutes", 60)
        history.append(snap)

    w_total_final = history[-1]["w_total"]
    insolvent = 1 if sim.system_insolvent else 0
    max_w_total = max(h["w_total"] for h in history)
    hours_in_triage = sum(1 for h in history if h["path"] == "triage")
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
        "borrower_overflow_total": round(sim.borrower_overflow_distributed, 2),
        "time_step_minutes": param_values.get("time_step_minutes", 60),
        "staking_apy": staking_apy,
        "volume_multiplier": volume_multiplier,
        "arb_threshold": arb_threshold,
        "liquidation_delay_steps": liq_delay,
        "k_sp": sim.k_sp,
        "k_red": sim.k_red,
    }
    return history, summary


def grid_search(
    config, output_db=DEFAULT_OUTPUT_DB, output_csv=DEFAULT_OUTPUT_CSV, limit=None
):
    params = config["parameters"]
    keys = list(params.keys())
    value_lists = [params[k] for k in keys]
    combos = list(itertools.product(*value_lists))
    if limit:
        combos = combos[:limit]

    all_history = []
    all_summaries = []
    for idx, combo in enumerate(combos):
        pv = dict(zip(keys, combo))
        run_label = "run_" + "_".join(f"{k}{v}" for k, v in pv.items())
        history, summary = run_scenario(config, run_label, pv)
        all_history.extend(history)
        all_summaries.append(summary)
        if (idx + 1) % 50 == 0 or idx == 0:
            print(
                f"[grid] {idx + 1}/{len(combos)} runs complete "
                f"(insolvent so far: {sum(s['insolvent'] for s in all_summaries)})"
            )

    write_outputs(all_history, all_summaries, output_db, output_csv)
    print(
        f"[grid] done. {len(combos)} runs, "
        f"{sum(s['insolvent'] for s in all_summaries)} insolvent. "
        f"DB -> {output_db}\n     CSV summaries -> {output_csv}"
    )
    return all_summaries


def write_outputs(history, summaries, output_db, output_csv):
    conn = sqlite3.connect(str(output_db))
    cur = conn.cursor()
    cur.execute("DROP TABLE IF EXISTS steps")
    cur.execute("DROP TABLE IF EXISTS run_summaries")
    if history:
        cols = list(history[0].keys())
        col_defs = ", ".join(
            f'"{c}" REAL' if isinstance(history[0][c], (int, float)) else f'"{c}" TEXT'
            for c in cols
        )
        cur.execute(f"CREATE TABLE steps ({col_defs})")
        placeholders = ", ".join("?" for _ in cols)
        col_list = ", ".join('"' + c + '"' for c in cols)
        cur.executemany(
            f"INSERT INTO steps ({col_list}) VALUES ({placeholders})",
            [[row[c] for c in cols] for row in history],
        )
    if summaries:
        scols = list(summaries[0].keys())
        sdefs = ", ".join(
            f'"{c}" REAL'
            if isinstance(summaries[0][c], (int, float))
            else f'"{c}" TEXT'
            for c in scols
        )
        cur.execute(f"CREATE TABLE run_summaries ({sdefs})")
        splace = ", ".join("?" for _ in scols)
        scol_list = ", ".join('"' + c + '"' for c in scols)
        cur.executemany(
            f"INSERT INTO run_summaries ({scol_list}) VALUES ({splace})",
            [[s[c] for c in scols] for s in summaries],
        )
    conn.commit()
    conn.close()

    with open(output_csv, "w", newline="") as fh:
        if summaries:
            writer = csv.DictWriter(fh, fieldnames=list(summaries[0].keys()))
            writer.writeheader()
            writer.writerows(summaries)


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
            "volume_multiplier": 3.0,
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
