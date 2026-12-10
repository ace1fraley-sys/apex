import json
from pathlib import Path
from learner import load_policy
from run_cycle import balances, is_live_enabled

LEDGER_PATH = Path.home() / ".apex_ledger.jsonl"

def show_status(tail_n: int = 5) -> None:
    print("Live mode:", is_live_enabled())
    print("Balances:", balances())
    print("Policy:", load_policy())
    if LEDGER_PATH.exists():
        lines = [l for l in LEDGER_PATH.read_text(encoding="utf-8").splitlines() if l.strip()]
        print(f"Last {min(tail_n, len(lines))} ledger events:")
        for line in lines[-tail_n:]:
            print(" ", json.loads(line))

if __name__ == "__main__":
    show_status()
