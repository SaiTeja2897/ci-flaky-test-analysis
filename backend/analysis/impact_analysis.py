"""
Impact Analysis and CI Pipeline Stability Metrics Engine.
Calculates Build Success/Failure Rates, Flakiness Prevalence, MTTR Recovery Estimations,
Deployment Frequency, and cross-repository/cross-platform comparisons.
"""
import datetime
from typing import List, Dict, Any, Optional
import pandas as pd
import numpy as np

def calculate_pipeline_metrics(
    records: List[Dict[str, Any]],
    flaky_results: List[Dict[str, Any]]
) -> Dict[str, Any]:
    """
    Computes overall CI pipeline stability metrics:
    - Build Success Rate
    - Build Failure Rate
    - Flaky Failure Rate (failures caused by flaky tests)
    - Mean Time to Recovery (MTTR)
    - Deployment Frequency
    - Chronological Time Series
    """
    if not records:
        return {
            "total_runs": 0,
            "successful_runs": 0,
            "failed_runs": 0,
            "build_success_rate": 0.0,
            "build_failure_rate": 0.0,
            "flaky_failure_rate": 0.0,
            "mttr_hours": None,
            "mttr_display": "MTTR unavailable for this dataset",
            "deployment_frequency": "Not available in uploaded dataset",
            "time_series": []
        }

    # Group by unique CI runs: (repository, run_id)
    runs: Dict[tuple, Dict[str, Any]] = {}
    flaky_test_names = {r["test_name"] for r in flaky_results if r.get("is_flaky")}

    for r in records:
        key = (r["repository"], r["run_id"])
        if key not in runs:
            runs[key] = {
                "repository": r["repository"],
                "run_id": r["run_id"],
                "platform": r["platform"],
                "timestamp": r["timestamp"],
                "has_failure": False,
                "has_flaky_failure": False,
                "deployment_status": r.get("deployment_status", "none")
            }
        if r["status"] == "FAIL":
            runs[key]["has_failure"] = True
            if r["test_name"] in flaky_test_names:
                runs[key]["has_flaky_failure"] = True

    total_runs = len(runs)
    failed_runs = sum(1 for run in runs.values() if run["has_failure"])
    successful_runs = total_runs - failed_runs
    flaky_failed_runs = sum(1 for run in runs.values() if run["has_flaky_failure"])

    success_rate = round((successful_runs / total_runs) * 100.0, 2) if total_runs > 0 else 0.0
    failure_rate = round((failed_runs / total_runs) * 100.0, 2) if total_runs > 0 else 0.0
    flaky_failure_rate = round((flaky_failed_runs / failed_runs) * 100.0, 2) if failed_runs > 0 else 0.0

    # Calculate MTTR (Mean Time To Recovery)
    # Sort runs chronologically per repository
    mttr_hours, mttr_display = calculate_mttr(runs)

    # Deployment frequency calculation
    deployment_frequency = calculate_deployment_frequency(runs)

    # Generate Time Series (grouped by date)
    time_series = generate_stability_time_series(runs)

    return {
        "total_runs": total_runs,
        "successful_runs": successful_runs,
        "failed_runs": failed_runs,
        "build_success_rate": success_rate,
        "build_failure_rate": failure_rate,
        "flaky_failure_rate": flaky_failure_rate,
        "mttr_hours": mttr_hours,
        "mttr_display": mttr_display,
        "deployment_frequency": deployment_frequency,
        "time_series": time_series
    }

def calculate_mttr(runs_dict: Dict[tuple, Dict[str, Any]]) -> Tuple[Optional[float], str]:
    """
    Estimates MTTR (hours):
    Measures duration from a failed run to the next successful run in the same repository.
    Transparently excludes failures with no subsequent pass or invalid timestamps.
    """
    repo_runs: Dict[str, List[Dict[str, Any]]] = {}
    for (repo, _), run_data in runs_dict.items():
        if repo not in repo_runs:
            repo_runs[repo] = []
        repo_runs[repo].append(run_data)

    recovery_durations_seconds = []

    for repo, r_list in repo_runs.items():
        # Parse timestamps and sort
        parsed_runs = []
        for r in r_list:
            try:
                ts = datetime.datetime.fromisoformat(r["timestamp"].replace("Z", "+00:00"))
                parsed_runs.append((ts, r["has_failure"]))
            except Exception:
                continue

        parsed_runs.sort(key=lambda x: x[0])

        i = 0
        while i < len(parsed_runs):
            ts, is_failed = parsed_runs[i]
            if is_failed:
                # Look for next success
                j = i + 1
                while j < len(parsed_runs) and parsed_runs[j][1] is True:
                    j += 1
                if j < len(parsed_runs) and parsed_runs[j][1] is False:
                    recovery_sec = (parsed_runs[j][0] - ts).total_seconds()
                    if recovery_sec > 0:
                        recovery_durations_seconds.append(recovery_sec)
                    i = j
                else:
                    break
            i += 1

    if not recovery_durations_seconds:
        return None, "MTTR unavailable for this dataset"

    mean_sec = sum(recovery_durations_seconds) / len(recovery_durations_seconds)
    hours = round(mean_sec / 3600.0, 2)
    if hours < 1.0:
        minutes = int(round(mean_sec / 60.0))
        return hours, f"{minutes} min"
    return hours, f"{hours} hrs"

def calculate_deployment_frequency(runs_dict: Dict[tuple, Dict[str, Any]]) -> str:
    """Calculates weekly deployment frequency if deployment events exist."""
    successful_deploys = [r for r in runs_dict.values() if r.get("deployment_status") == "success"]
    if not successful_deploys:
        return "Not available in uploaded dataset"

    # Count deployments over timestamp span
    timestamps = []
    for d in successful_deploys:
        try:
            ts = datetime.datetime.fromisoformat(d["timestamp"].replace("Z", "+00:00"))
            timestamps.append(ts)
        except Exception:
            continue

    if not timestamps:
        return f"{len(successful_deploys)} total deployments"

    min_ts = min(timestamps)
    max_ts = max(timestamps)
    span_days = max(1, (max_ts - min_ts).days)
    weeks = max(1.0, span_days / 7.0)
    per_week = round(len(successful_deploys) / weeks, 1)
    return f"{per_week} / week ({len(successful_deploys)} total)"

def generate_stability_time_series(runs_dict: Dict[tuple, Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Aggregates CI run counts and success rates by date."""
    daily_groups: Dict[str, Dict[str, int]] = {}

    for run in runs_dict.values():
        ts_str = run.get("timestamp", "")
        date_key = ts_str[:10] if len(ts_str) >= 10 else "Unknown Date"
        if date_key not in daily_groups:
            daily_groups[date_key] = {"total": 0, "success": 0, "failed": 0, "flaky_failed": 0}
        
        daily_groups[date_key]["total"] += 1
        if run["has_failure"]:
            daily_groups[date_key]["failed"] += 1
            if run["has_flaky_failure"]:
                daily_groups[date_key]["flaky_failed"] += 1
        else:
            daily_groups[date_key]["success"] += 1

    sorted_dates = sorted(daily_groups.keys())
    series = []
    for d in sorted_dates:
        stats = daily_groups[d]
        tot = stats["total"]
        rate = round((stats["success"] / tot) * 100.0, 1) if tot > 0 else 0.0
        series.append({
            "date": d,
            "total_runs": tot,
            "successful_runs": stats["success"],
            "failed_runs": stats["failed"],
            "flaky_failed_runs": stats["flaky_failed"],
            "success_rate": rate
        })
    return series

def compare_repositories(records: List[Dict[str, Any]], flaky_results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Calculates factual comparison metrics per repository without subjective labelling."""
    repo_groups: Dict[str, List[Dict[str, Any]]] = {}
    for r in records:
        repo = r["repository"]
        if repo not in repo_groups:
            repo_groups[repo] = []
        repo_groups[repo].append(r)

    flaky_by_repo: Dict[str, int] = {}
    for f in flaky_results:
        if f.get("is_flaky"):
            flaky_by_repo[f["repository"]] = flaky_by_repo.get(f["repository"], 0) + 1

    comparison = []
    for repo, r_list in repo_groups.items():
        platform = r_list[0].get("platform", "github_actions")
        run_ids = set(r["run_id"] for r in r_list)
        total_runs = len(run_ids)
        total_tests = len(set(r["test_name"] for r in r_list))

        failed_runs = len(set(r["run_id"] for r in r_list if r["status"] == "FAIL"))
        success_runs = total_runs - failed_runs
        success_rate = round((success_runs / total_runs) * 100.0, 1) if total_runs > 0 else 0.0
        failure_rate = round((failed_runs / total_runs) * 100.0, 1) if total_runs > 0 else 0.0

        flaky_count = flaky_by_repo.get(repo, 0)
        flakiness_rate = round((flaky_count / total_tests) * 100.0, 1) if total_tests > 0 else 0.0

        # Run dictionary for MTTR in this repo
        repo_runs_dict = {(repo, r["run_id"]): {
            "repository": repo, "run_id": r["run_id"], "timestamp": r["timestamp"],
            "has_failure": (r["status"] == "FAIL")
        } for r in r_list}
        _, mttr_display = calculate_mttr(repo_runs_dict)

        comparison.append({
            "repository": repo,
            "platform": platform,
            "ci_runs": total_runs,
            "total_tests": total_tests,
            "success_rate": success_rate,
            "failure_rate": failure_rate,
            "flaky_tests_count": flaky_count,
            "flakiness_rate": flakiness_rate,
            "mttr_display": mttr_display
        })

    comparison.sort(key=lambda x: x["ci_runs"], reverse=True)
    return comparison

def compare_platforms(records: List[Dict[str, Any]], flaky_results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Calculates factual comparison between GitHub Actions and GitLab CI."""
    platforms = ["github_actions", "gitlab_ci"]
    results = []

    for p in platforms:
        p_records = [r for r in records if r.get("platform") == p]
        if not p_records:
            results.append({
                "platform": p,
                "repositories_count": 0,
                "ci_runs_count": 0,
                "success_rate": 0.0,
                "failure_rate": 0.0,
                "flaky_test_count": 0,
                "flaky_rate": 0.0,
                "avg_mttr_display": "Insufficient data"
            })
            continue

        p_repos = set(r["repository"] for r in p_records)
        p_runs = set(r["run_id"] for r in p_records)
        p_tests = set(r["test_name"] for r in p_records)
        failed_runs = len(set(r["run_id"] for r in p_records if r["status"] == "FAIL"))
        total_runs = len(p_runs)
        success_runs = total_runs - failed_runs

        success_rate = round((success_runs / total_runs) * 100.0, 1) if total_runs > 0 else 0.0
        failure_rate = round((failed_runs / total_runs) * 100.0, 1) if total_runs > 0 else 0.0

        p_flaky = [f for f in flaky_results if f.get("platform") == p and f.get("is_flaky")]
        flaky_count = len(p_flaky)
        flaky_rate = round((flaky_count / len(p_tests)) * 100.0, 1) if p_tests else 0.0

        runs_dict = {(r["repository"], r["run_id"]): {
            "repository": r["repository"], "run_id": r["run_id"], "timestamp": r["timestamp"],
            "has_failure": (r["status"] == "FAIL")
        } for r in p_records}
        _, mttr_display = calculate_mttr(runs_dict)

        results.append({
            "platform": p,
            "repositories_count": len(p_repos),
            "ci_runs_count": total_runs,
            "success_rate": success_rate,
            "failure_rate": failure_rate,
            "flaky_test_count": flaky_count,
            "flaky_rate": flaky_rate,
            "avg_mttr_display": mttr_display
        })

    return results
