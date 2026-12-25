"""
Flaky Test Detection Engine.
Identifies non-deterministic test outcomes by analyzing execution sequences,
transition frequency, and distinguishes transient flakiness from deterministic stable regressions.
"""
from typing import List, Dict, Any

def count_transitions(outcomes: List[str]) -> int:
    """Calculates the number of times an outcome sequence flips between PASS and FAIL."""
    if len(outcomes) < 2:
        return 0
    transitions = 0
    for i in range(len(outcomes) - 1):
        if outcomes[i] != outcomes[i + 1]:
            transitions += 1
    return transitions

def calculate_flakiness_score(total: int, passes: int, fails: int, transitions: int) -> float:
    """
    Computes a normalized flakiness metric (0.0 to 1.0) based on transition density
    and outcome entropy/variance.
    """
    if total < 2 or passes == 0 or fails == 0:
        return 0.0

    max_possible_transitions = total - 1
    transition_density = transitions / max_possible_transitions

    failure_rate = fails / total
    # Entropy factor peaks at failure_rate = 0.5 (maximum uncertainty)
    entropy_factor = 1.0 - 2.0 * abs(0.5 - failure_rate)

    # Combined score
    score = transition_density * (0.6 + 0.4 * entropy_factor)
    return round(min(1.0, max(0.0, score)), 4)

def detect_flaky_tests(
    records: List[Dict[str, Any]],
    min_executions: int = 3,
    min_failure_rate: float = 0.05,
    min_transitions: int = 1
) -> List[Dict[str, Any]]:
    """
    Analyzes preprocessed test records and detects flaky tests vs stable failures vs stable passes.
    """
    if not records:
        return []

    # Group records by (repository, test_name)
    grouped: Dict[tuple, List[Dict[str, Any]]] = {}
    for r in records:
        key = (r["repository"], r["test_name"])
        if key not in grouped:
            grouped[key] = []
        grouped[key].append(r)

    results = []

    for (repo, test_name), execs in grouped.items():
        total = len(execs)
        # Sequence of outcomes
        outcomes = [e["status"] for e in execs]
        passes = outcomes.count("PASS")
        fails = outcomes.count("FAIL")
        transitions = count_transitions(outcomes)
        
        failure_rate = round(fails / total, 4) if total > 0 else 0.0
        pass_rate = round(passes / total, 4) if total > 0 else 0.0
        
        # Primary metadata from first record
        sample = execs[0]
        platform = sample.get("platform", "github_actions")
        workflow = sample.get("workflow", "ci.yml")

        # Flakiness criteria:
        # 1. Total executions meets minimum threshold
        # 2. Both PASS and FAIL are observed (non-deterministic)
        # 3. Transitions >= min_transitions
        # 4. Failure rate >= min_failure_rate
        is_flaky = (
            total >= min_executions and
            passes > 0 and
            fails > 0 and
            transitions >= min_transitions and
            failure_rate >= min_failure_rate
        )

        # Stable Failure criteria:
        # Test failed consistently across all runs (or >= threshold runs with 100% failure rate)
        is_stable_fail = (
            total >= 2 and
            passes == 0 and
            fails == total
        )

        flakiness_score = calculate_flakiness_score(total, passes, fails, transitions) if is_flaky else 0.0

        # Collect error messages from failed runs
        error_messages = [e.get("error_message", "") for e in execs if e.get("status") == "FAIL" and e.get("error_message")]

        results.append({
            "repository": repo,
            "platform": platform,
            "workflow": workflow,
            "test_name": test_name,
            "total_executions": total,
            "pass_count": passes,
            "fail_count": fails,
            "pass_rate": pass_rate,
            "failure_rate": failure_rate,
            "transitions": transitions,
            "flakiness_score": flakiness_score,
            "is_flaky": is_flaky,
            "is_stable_fail": is_stable_fail,
            "error_messages": error_messages,
            "affected_runs": list(set(e["run_id"] for e in execs if e["status"] == "FAIL"))
        })

    # Sort so top flaky tests (highest flakiness score, then failure count) come first
    results.sort(key=lambda x: (x["is_flaky"], x["flakiness_score"], x["fail_count"]), reverse=True)
    return results
