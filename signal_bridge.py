import json
import re
from pathlib import Path
from run_cycle import run_step

CASH_STATE_PATH = Path.home() / ".apex_kernel_cash.json"

def parse_kernel_metrics(text: str) -> dict:
    cash_match = re.search(r"Cash\s*[:=]\s*\$?\s*([+-]?\d+(?:\.\d+)?)", text, re.IGNORECASE)
    price_match = re.search(r"LTC/USD\s+Price\s*[:=]\s*\$?\s*([+-]?\d+(?:\.\d+)?)", text, re.IGNORECASE)
    pnl_match = re.search(r"(?:pnl|profit|net)\s*[:=]\s*\$?\s*([+-]?\d+(?:\.\d+)?)", text, re.IGNORECASE)
    guarded = "[GUARD]" in text.upper()
    return {
        "cash": float(cash_match.group(1)) if cash_match else None,
        "price": float(price_match.group(1)) if price_match else None,
        "pnl": float(pnl_match.group(1)) if pnl_match else None,
        "guarded": guarded,
    }

def load_last_cash() -> float | None:
    if not CASH_STATE_PATH.exists():
        return None
    try:
        data = json.loads(CASH_STATE_PATH.read_text(encoding="utf-8"))
        return float(data["cash"]) if data.get("cash") is not None else None
    except Exception:
        return None

def save_last_cash(cash: float | None) -> None:
    if cash is not None:
        CASH_STATE_PATH.write_text(json.dumps({"cash": round(cash, 8)}) + "\n", encoding="utf-8")

def run_from_log(log_path: str, strategy: str = "rule_a", sweep_min: float = 15.0):
    p = Path(log_path).expanduser()
    if not p.exists():
        print("Log file not found:", p)
        return None
    lines = [ln.strip() for ln in p.read_text(encoding="utf-8", errors="ignore").splitlines() if ln.strip()]
    if not lines:
        print("Log file is empty:", p)
        return None

    # Prefer the most recent line with Cash/Price/pnl if the very last line is a standalone [GUARD] note
    target_line = lines[-1]
    for ln in reversed(lines[-5:]):
        m = parse_kernel_metrics(ln)
        if m["cash"] is not None or m["pnl"] is not None:
            target_line = ln
            break

    metrics = parse_kernel_metrics(target_line)
    if metrics["pnl"] is not None:
        delta = metrics["pnl"]
    elif metrics["cash"] is not None:
        prev_cash = load_last_cash()
        delta = 0.0 if prev_cash is None else round(metrics["cash"] - prev_cash, 8)
        save_last_cash(metrics["cash"])
    else:
        delta = 0.0

    guarded = metrics["guarded"] or ("[GUARD]" in lines[-1].upper())
    if guarded:
        score = 0.35
    elif delta > 0:
        score = 0.58
    elif delta < 0:
        score = 0.44
    else:
        score = 0.50

    print("Target log line:", target_line)
    print(f"Metrics={metrics} -> delta={delta}, guarded={guarded}, candidate score={score}")
    return run_step(score=score, strategy=strategy, sim_pnl=delta, sweep_min=sweep_min, use_spot_feed=True)

if __name__ == "__main__":
    run_from_log("~/Master_Hub/Data_And_Logs/trading_kernel.log", strategy="rule_a", sweep_min=15.0)
