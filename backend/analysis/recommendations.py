"""
Evidence-Based Recommendations Engine.
Generates targeted, actionable mitigation guidance directly linked to detected flaky failure patterns
and root-cause frequency. Avoids generic advice.
"""
from typing import List, Dict, Any

def generate_recommendations(
    flaky_results: List[Dict[str, Any]],
    root_cause_counts: Dict[str, int]
) -> List[Dict[str, Any]]:
    """
    Evaluates observed root cause distributions and flaky test patterns
    to produce prioritized, evidence-backed mitigation steps.
    """
    recommendations = []
    rec_id = 1

    total_flaky = sum(1 for f in flaky_results if f.get("is_flaky"))
    if total_flaky == 0:
        return [{
            "id": "REC-000",
            "title": "Continuous Test Determinism Monitoring",
            "category": "General",
            "severity": "Low",
            "finding": "No flaky tests currently detected under the configured thresholds.",
            "actionable_mitigation": "Continue monitoring subsequent CI builds to ensure ongoing test determinism.",
            "evidence_count": 0
        }]

    # 1. Concurrency
    c_count = root_cause_counts.get("Concurrency", 0)
    if c_count > 0:
        affected = [f["test_name"] for f in flaky_results if f.get("root_cause") == "Concurrency"]
        recommendations.append({
            "id": f"REC-{rec_id:03d}",
            "title": "Address Concurrent State Contention & Deadlocks",
            "category": "Concurrency",
            "severity": "High" if c_count >= 2 else "Medium",
            "finding": f"Detected {c_count} flaky test(s) showing race conditions, deadlock, or mutex lock contention: {', '.join(affected[:2])}.",
            "actionable_mitigation": "Audit parallel test runner settings (e.g. pytest-xdist or parallel threads). Introduce isolated database transactions or per-worker mock state to eliminate shared resource locking.",
            "evidence_count": c_count
        })
        rec_id += 1

    # 2. Network
    n_count = root_cause_counts.get("Network", 0)
    if n_count > 0:
        affected = [f["test_name"] for f in flaky_results if f.get("root_cause") == "Network"]
        recommendations.append({
            "id": f"REC-{rec_id:03d}",
            "title": "Eliminate Live Network Calls in Test Suites",
            "category": "Network",
            "severity": "High" if n_count >= 2 else "Medium",
            "finding": f"Detected {n_count} test(s) failing due to socket timeouts, connection resets, or HTTP 5xx responses: {', '.join(affected[:2])}.",
            "actionable_mitigation": "Mock external payment, telemetry, or third-party HTTP endpoints with WireMock, VCR, or in-memory stubs. If live calls are unavoidable, configure deterministic retries with exponential backoff and circuit-breaking.",
            "evidence_count": n_count
        })
        rec_id += 1

    # 3. Timing / Async Wait
    t_count = root_cause_counts.get("Timing / Async Wait", 0)
    if t_count > 0:
        affected = [f["test_name"] for f in flaky_results if f.get("root_cause") == "Timing / Async Wait"]
        recommendations.append({
            "id": f"REC-{rec_id:03d}",
            "title": "Replace Arbitrary Sleep Delays with Explicit Polling",
            "category": "Timing / Async Wait",
            "severity": "Medium",
            "finding": f"Detected {t_count} test(s) with async event timeouts or condition-not-ready failures: {', '.join(affected[:2])}.",
            "actionable_mitigation": "Eliminate arbitrary `sleep(5000)` pauses. Migrate to condition-based awaiting (e.g., `waitForCondition(timeout)` or `eventually`) with granular polling intervals to absorb CI runner CPU variations.",
            "evidence_count": t_count
        })
        rec_id += 1

    # 4. Order Dependency
    o_count = root_cause_counts.get("Order Dependency", 0)
    if o_count > 0:
        affected = [f["test_name"] for f in flaky_results if f.get("root_cause") == "Order Dependency"]
        recommendations.append({
            "id": f"REC-{rec_id:03d}",
            "title": "Enforce Test Isolation & State Teardown",
            "category": "Order Dependency",
            "severity": "High",
            "finding": f"Detected {o_count} test(s) suffering from state pollution or uncleared cache from preceding tests: {', '.join(affected[:2])}.",
            "actionable_mitigation": "Execute tests in randomized order (e.g., `pytest-randomly`) to identify order couplings. Ensure all test fixtures and tearDown hooks flush global singletons, caches, and test databases.",
            "evidence_count": o_count
        })
        rec_id += 1

    # 5. Environment
    e_count = root_cause_counts.get("Environment", 0)
    if e_count > 0:
        affected = [f["test_name"] for f in flaky_results if f.get("root_cause") == "Environment"]
        recommendations.append({
            "id": f"REC-{rec_id:03d}",
            "title": "Standardize CI Runner Environment & Matrix Variables",
            "category": "Environment",
            "severity": "Medium",
            "finding": f"Detected {e_count} test(s) failing with missing environment variables or OS platform mismatches: {', '.join(affected[:2])}.",
            "actionable_mitigation": "Verify that all required environment variables (e.g., `CI_ENV_TARGET`) are populated across all workflow matrices and containerized runners.",
            "evidence_count": e_count
        })
        rec_id += 1

    # 6. Randomness
    r_count = root_cause_counts.get("Randomness", 0)
    if r_count > 0:
        affected = [f["test_name"] for f in flaky_results if f.get("root_cause") == "Randomness"]
        recommendations.append({
            "id": f"REC-{rec_id:03d}",
            "title": "Seed Pseudo-Random Generators for Determinism",
            "category": "Randomness",
            "severity": "Medium",
            "finding": f"Detected {r_count} test(s) with random seed collisions or stochastic distribution assertion failures: {', '.join(affected[:2])}.",
            "actionable_mitigation": "Explicitly seed pseudo-random number generators (PRNG) at test start (e.g. `random.seed(42)`). Log the seed on failure to allow 100% reproducible local debugging.",
            "evidence_count": r_count
        })
        rec_id += 1

    # 7. Resource / Infrastructure
    res_count = root_cause_counts.get("Resource / Infrastructure", 0)
    if res_count > 0:
        affected = [f["test_name"] for f in flaky_results if f.get("root_cause") == "Resource / Infrastructure"]
        recommendations.append({
            "id": f"REC-{rec_id:03d}",
            "title": "Tune Runner Memory Quotas & Subprocess Limits",
            "category": "Resource / Infrastructure",
            "severity": "High",
            "finding": f"Detected {res_count} test(s) terminated due to Out of Memory (OOM / exit 137) or runner quota exhaustion: {', '.join(affected[:2])}.",
            "actionable_mitigation": "Increase runner memory allocation or scale container resource limits. Profile memory consumption in test workers to eliminate heap leaks during batch processing.",
            "evidence_count": res_count
        })
        rec_id += 1

    return recommendations
