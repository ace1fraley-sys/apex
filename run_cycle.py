import json
import time
from pathlib import Path
from policy_gate import should_execute
from learner import record_and_adapt

LEDGER_PATH = Path.home() / ".apex_ledger.jsonl"

def log_ledger(event: str, amount: float, note: str, dry_run: bool = True) -> dict:
    entry = {
        "ts": int(time.time()),
        "mode": "DRY_RUN" if dry_run else "LIVE",
        "event": event,
        "amount": round(float(amount), 8),
        "note": note,
    }
    with LEDGER_PATH.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")
    return entry

def balances() -> dict:
    op = 0.0
    vault = 0.0
    if LEDGER_PATH.exists():
        for line in LEDGER_PATH.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            r = json.loads(line)
            amt = float(r.get("amount", 0.0))
            if r.get("event") == "INFLOW":
                op += amt
            elif r.get("event") == "SWEEP_TO_VAULT":
                op -= amt
                vault += amt
            elif r.get("event") == "WITHDRAW_FROM_VAULT":
                vault -= amt
    return {"operating": round(op, 8), "vault": round(vault, 8)}

def run_step(score: float, strategy: str = "rule_a", sim_pnl: float = 5.0, sweep_min: float = 15.0):
    allowed, info = should_execute(score=score, strategy=strategy)
    print("Gate:", allowed, info)
    if not allowed:
        return balances()
    if sim_pnl != 0:
        log_ledger("INFLOW" if sim_pnl > 0 else "OUTFLOW_LOSS", abs(sim_pnl), f"{strategy} dry-run step", dry_run=True)
    reward = max(-1.0, min(1.0, sim_pnl / 25.0))
    record_and_adapt(strategy, reward=reward)
    bal = balances()
    if bal["operating"] >= sweep_min and bal["operating"] > 0:
        log_ledger("SWEEP_TO_VAULT", bal["operating"], f"Threshold {sweep_min} reached", dry_run=True)
        bal = balances()
    print("Balances:", bal)
    return bal

if __name__ == "__main__":
    run_step(score=0.55, strategy="rule_a", sim_pnl=8.0, sweep_min=15.0)
