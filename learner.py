import json
from pathlib import Path

POLICY_PATH = Path.home() / ".apex_policy.json"
HISTORY_PATH = Path.home() / ".apex_outcomes.jsonl"

DEFAULT_POLICY = {
    "min_score_threshold": 0.50,
    "max_risk_fraction": 0.05,
    "strategy_weights": {
        "default": 1.0
    }
}

def load_policy() -> dict:
    if not POLICY_PATH.exists():
        save_policy(DEFAULT_POLICY)
        return json.loads(json.dumps(DEFAULT_POLICY))
    return json.loads(POLICY_PATH.read_text(encoding="utf-8"))

def save_policy(policy: dict) -> None:
    POLICY_PATH.write_text(json.dumps(policy, indent=2) + "\n", encoding="utf-8")

def record_and_adapt(strategy: str, reward: float, alpha: float = 0.2) -> dict:
    reward = max(-1.0, min(1.0, float(reward)))
    row = {"strategy": strategy, "reward": reward}
    with HISTORY_PATH.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row) + "\n")

    policy = load_policy()
    weights = policy["strategy_weights"]
    current = float(weights.get(strategy, 1.0))

    # Adjust weight gently within [0.1, 3.0] based on observed outcome
    updated = max(0.1, min(3.0, current * (1.0 + alpha * reward)))
    weights[strategy] = round(updated, 6)

    # Slightly tighten threshold after losses, loosen slightly after gains
    thresh = float(policy["min_score_threshold"])
    thresh = max(0.20, min(0.90, round(thresh - 0.02 * reward, 4)))
    policy["min_score_threshold"] = thresh

    save_policy(policy)
    return policy

if __name__ == "__main__":
    p1 = record_and_adapt("rule_a", reward=0.4)
    p2 = record_and_adapt("rule_a", reward=-0.2)
    print("Updated policy:", p2)
