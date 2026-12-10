import os
import subprocess
from run_cycle import is_live_enabled, log_ledger

def execute_action(action_name: str, amount: float, command: list[str] | None = None, confirm_live: bool = False) -> dict:
    live_env = is_live_enabled()
    if not (live_env and confirm_live):
        msg = f"Blocked live action '{action_name}' (APEX_LIVE={int(live_env)}, confirm_live={confirm_live})"
        print(msg)
        return log_ledger("BLOCKED_LIVE_ACTION", amount, msg, dry_run=True)

    if command:
        res = subprocess.run(command, capture_output=True, text=True, timeout=30)
        ok = res.returncode == 0
        note = f"{action_name} rc={res.returncode} out={res.stdout.strip()[:120]}"
        return log_ledger("LIVE_ACTION_OK" if ok else "LIVE_ACTION_ERR", amount, note, dry_run=False)

    return log_ledger("LIVE_ACTION_NOOP", amount, f"{action_name} (no command configured)", dry_run=False)

if __name__ == "__main__":
    # Demonstrates hard safety block when APEX_LIVE is not set
    print(execute_action("test_payout", 1.0, confirm_live=False))
