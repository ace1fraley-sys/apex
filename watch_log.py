import time
from signal_bridge import run_from_log
from run_cycle import is_live_enabled

def watch_kernel_log(
    log_path: str = "~/Master_Hub/Data_And_Logs/trading_kernel.log",
    interval_sec: int = 60,
    max_runs: int = 5,
    strategy: str = "rule_a",
    sweep_min: float = 15.0,
):
    print(f"Watching {log_path} | live={is_live_enabled()} | interval={interval_sec}s | max_runs={max_runs}")
    for i in range(1, max_runs + 1):
        print(f"--- Poll {i}/{max_runs} ---")
        run_from_log(log_path=log_path, strategy=strategy, sweep_min=sweep_min)
        if i < max_runs:
            time.sleep(interval_sec)

if __name__ == "__main__":
    watch_kernel_log(interval_sec=3, max_runs=2, strategy="rule_a", sweep_min=15.0)
