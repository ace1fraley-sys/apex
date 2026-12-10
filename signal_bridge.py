import json
import re
from pathlib import Path
from run_cycle import run_step

def parse_pnl_from_text(text: str) -> float:
    # Looks for patterns like "pnl=3.5", "profit: -1.2", or "net: +4.0"
    m = re.search(r"(?:pnl|profit|net)\s*[:=]\s*([+-]?\d+(?:\.\d+)?)", text, re.IGNORECASE)
    if m:
        return float(m.group(1))
    return 0.0

def run_from_log(log_path: str, strategy: str = "rule_a", sweep_min: float = 15.0):
    p = Path(log_path).expanduser()
    if not p.exists():
        print("Log file not found:", p)
        return None
    lines = [ln.strip() for ln in p.read_text(encoding="utf-8", errors="ignore").splitlines() if ln.strip()]
    if not lines:
        print("Log file is empty:", p)
        return None
    last_line = lines[-1]
    pnl = parse_pnl_from_text(last_line)
    # Score slightly above threshold when positive pnl is found, slightly lower when negative/zero
    score = 0.56 if pnl > 0 else (0.45 if pnl < 0 else 0.50)
    print("Latest log line:", last_line)
    print(f"Parsed pnl={pnl} -> candidate score={score}")
    return run_step(score=score, strategy=strategy, sim_pnl=pnl, sweep_min=sweep_min, use_spot_feed=True)

if __name__ == "__main__":
    sample_log = Path.home() / ".apex_sample_signal.log"
    sample_log.write_text("cycle_ok pnl=+2.50 pair=LTC-USD\n", encoding="utf-8")
    run_from_log(str(sample_log), strategy="rule_a", sweep_min=15.0)
