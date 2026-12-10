import os
import time
from run_cycle import run_step, is_live_enabled

def run_loop(
    interval_sec: int = 300,
    max_runs: int = 3,
    strategy: str = "rule_a",
    sim_pnl: float = 2.0,
    sweep_min: float = 15.0,
):
    print(f"Starting apex loop | live={is_live_enabled()} | interval={interval_sec}s | max_runs={max_runs}")
    for i in range(1, max_runs + 1):
        print(f"--- Cycle {i}/{max_runs} ---")
        run_step(
            score=None,
            strategy=strategy,
            sim_pnl=sim_pnl,
            sweep_min=sweep_min,
            use_spot_feed=True,
        )
        if i < max_runs:
            time.sleep(interval_sec)

if __name__ == "__main__":
    # Safe 3-run test spaced 5 seconds apart
    run_loop(interval_sec=5, max_runs=3, strategy="rule_a", sim_pnl=2.0, sweep_min=15.0)
