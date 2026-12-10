from learner import load_policy, record_and_adapt

def should_execute(score: float, strategy: str = "default") -> tuple[bool, dict]:
    policy = load_policy()
    weight = float(policy.get("strategy_weights", {}).get(strategy, 1.0))
    threshold = float(policy.get("min_score_threshold", 0.50))
    max_risk = float(policy.get("max_risk_fraction", 0.05))
    effective_score = score * weight
    allowed = effective_score >= threshold
    return allowed, {
        "effective_score": round(effective_score, 6),
        "threshold": threshold,
        "max_risk_fraction": max_risk,
    }

if __name__ == "__main__":
    ok, info = should_execute(score=0.52, strategy="rule_a")
    print("Allowed:", ok, info)
    if ok:
        updated = record_and_adapt("rule_a", reward=0.15)
        print("Post-run threshold:", updated["min_score_threshold"])
