import json
import os
import time
import urllib.request
from pathlib import Path
from policy_gate import should_execute
from learner import record_and_adapt

LEDGER_PATH = Path.home() / ".apex_ledger.jsonl"
PRICE_HISTORY_PATH = Path.home() / ".apex_prices.jsonl"

def is_live_enabled() -> bool:
    return os.environ.get("APEX_LIVE", "").strip() == "1"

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
            ev = r.get("event")
            if ev == "INFLOW":
                op += amt
            elif ev == "OUTFLOW_LOSS":
                op -= amt
            elif ev == "SWEEP_TO_VAULT":
                op -= amt
                vault += amt
            elif ev == "WITHDRAW_FROM_VAULT":
                vault -= amt
    return {"operating": round(max(0.0, op), 8), "vault": round(max(0.0, vault), 8)}

def fetch_spot_price(coin_id: str = "litecoin", vs_currency: str = "usd") -> float | None:
    url = f"https://api.coingecko.com/api/v3/simple/price?ids={coin_id}&vs_currencies={vs_currency}"
    req = urllib.request.Request(url, headers={"User-Agent": "ApexTermux/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            price = float(data[coin_id][vs_currency])
            row = {"ts": int(time.time()), "asset": coin_id, "price": price}
            with PRICE_HISTORY_PATH.open("a", encoding="utf-8") as f:
                f.write(json.dumps(row) + "\n")
            return price
    except Exception as exc:
        print("Spot fetch warning:", exc)
        return None

def momentum_score_from_history(default_score: float = 0.56) -> float:
    if not PRICE_HISTORY_PATH.exists():
        return default_score
    prices = []
    for line in PRICE_HISTORY_PATH.read_text(encoding="utf-8").splitlines():
        if line.strip():
            prices.append(float(json.loads(line)["price"]))
    if len(prices) < 2 or prices[-2] <= 0:
        return default_score
    pct_change = (prices[-1] - prices[-2]) / prices[-2]
    score = 0.55 + (pct_change * 20.0)
    return round(max(0.25, min(0.85, score)), 4)

def withdraw_vault(amount: float, destination_note: str = "Personal wallet") -> dict | None:
    bal = balances()
    amt = float(amount)
    if amt <= 0 or bal["vault"] < amt:
        print("Withdrawal skipped: insufficient vault balance", bal)
        return None
    live = is_live_enabled()
    entry = log_ledger(
        "WITHDRAW_FROM_VAULT",
        amt,
        f"{destination_note} ({'LIVE' if live else 'DRY_RUN'})",
        dry_run=not live,
    )
    print("Vault balances after withdrawal:", balances())
    return entry

def trigger_live_vault_sweep(amount: float, confirm_live: bool = False) -> dict:
    from executor import execute_action
    return execute_action("vault_sweep", amount, command=None, confirm_live=confirm_live)

def run_step(
    score: float | None = None,
    strategy: str = "rule_a",
    sim_pnl: float = 5.0,
    sweep_min: float = 15.0,
    use_spot_feed: bool = True,
):
    if use_spot_feed:
        spot = fetch_spot_price()
        if spot is not None:
            print("Spot LTC/USD:", spot)
    if score is None:
        score = momentum_score_from_history()

    allowed, info = should_execute(score=score, strategy=strategy)
    print("Gate:", allowed, info)
    if not allowed:
        return balances()

    live = is_live_enabled()
    if sim_pnl != 0:
        ev = "INFLOW" if sim_pnl > 0 else "OUTFLOW_LOSS"
        log_ledger(ev, abs(sim_pnl), f"{strategy} {'live' if live else 'dry-run'} step", dry_run=not live)

    reward = max(-1.0, min(1.0, sim_pnl / 25.0))
    record_and_adapt(strategy, reward=reward)

    bal = balances()
    if bal["operating"] >= sweep_min and bal["operating"] > 0:
        sweep_amt = bal["operating"]
        log_ledger(
            "SWEEP_TO_VAULT",
            sweep_amt,
            f"Threshold {sweep_min} reached ({'LIVE' if live else 'DRY_RUN'})",
            dry_run=not live,
        )
        trigger_live_vault_sweep(sweep_amt, confirm_live=live)
        bal = balances()

    print("Balances:", bal)
    return bal

if __name__ == "__main__":
    run_step(score=None, strategy="rule_a", sim_pnl=4.0, sweep_min=15.0, use_spot_feed=True)
