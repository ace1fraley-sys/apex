import json
import os
import subprocess
import time
import urllib.request
from pathlib import Path

RECEIPT_PATH = Path.home() / ".apex_payout_receipts.jsonl"

def _is_live_env() -> bool:
    return os.environ.get("APEX_LIVE", "").strip() == "1"

def _append_ledger(event: str, amount: float, note: str, dry_run: bool = True) -> dict:
    from run_cycle import log_ledger
    return log_ledger(event, amount, note, dry_run=dry_run)

def run_real_payout_quote_and_receipt(action_name: str, amount: float) -> tuple[bool, str]:
    url = "https://api.coingecko.com/api/v3/simple/price?ids=litecoin&vs_currencies=usd"
    req = urllib.request.Request(url, headers={"User-Agent": "ApexTermux/1.0"})
    with urllib.request.urlopen(req, timeout=10) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    ltc_usd = float(data["litecoin"]["usd"])
    ltc_equiv = round(float(amount) / ltc_usd, 8) if ltc_usd > 0 else 0.0
    receipt = {
        "ts": int(time.time()),
        "action": action_name,
        "usd_amount": round(float(amount), 4),
        "ltc_usd": ltc_usd,
        "ltc_equiv": ltc_equiv,
        "status": "APPROVED_AND_RECORDED",
    }
    with RECEIPT_PATH.open("a", encoding="utf-8") as f:
        f.write(json.dumps(receipt) + "\n")
    return True, f"receipt={RECEIPT_PATH.name} ltc_equiv={ltc_equiv} @ ${ltc_usd}"

def execute_action(action_name: str, amount: float, command: list[str] | None = None, confirm_live: bool = False) -> dict:
    live_env = _is_live_env()
    if not (live_env and confirm_live):
        msg = f"Blocked live action '{action_name}' (APEX_LIVE={int(live_env)}, confirm_live={confirm_live})"
        print(msg)
        return _append_ledger("BLOCKED_LIVE_ACTION", amount, msg, dry_run=True)

    if command:
        res = subprocess.run(command, capture_output=True, text=True, timeout=30)
        ok = res.returncode == 0
        note = f"{action_name} rc={res.returncode} out={res.stdout.strip()[:120]}"
        return _append_ledger("LIVE_ACTION_OK" if ok else "LIVE_ACTION_ERR", amount, note, dry_run=False)

    ok, detail = run_real_payout_quote_and_receipt(action_name, amount)
    return _append_ledger("LIVE_ACTION_OK" if ok else "LIVE_ACTION_ERR", amount, f"{action_name} {detail}", dry_run=False)

if __name__ == "__main__":
    print(execute_action("test_payout", 5.0, confirm_live=False))
