"""
Dataset and Analysis Service.
Coordinates log ingestion, preprocessing, flaky detection, classification, database persistence,
and analytical retrieval.
"""
import uuid
import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
import pandas as pd

from backend.database import get_db_connection
from backend.parsers import parse_ci_data
from backend.analysis.preprocessing import preprocess_test_executions
from backend.analysis.flaky_detector import detect_flaky_tests
from backend.analysis.root_cause_classifier import classify_test_root_cause
from backend.analysis.impact_analysis import (
    calculate_pipeline_metrics,
    compare_repositories,
    compare_platforms
)
from backend.analysis.recommendations import generate_recommendations

DEMO_CSV_PATH = Path(__file__).resolve().parent.parent.parent / "data" / "demo" / "demo_ci_data.csv"

class DatasetService:
    @staticmethod
    def ensure_demo_dataset_loaded() -> str:
        """Checks if the demo dataset exists in the database; if not, loads and analyzes it."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM datasets WHERE is_demo = 1 LIMIT 1;")
            row = cursor.fetchone()
            if row:
                return row["id"]

        # Load demo dataset from CSV
        if not DEMO_CSV_PATH.exists():
            from backend.generate_demo_data import generate_demo_dataset
            generate_demo_dataset()

        with open(DEMO_CSV_PATH, "r", encoding="utf-8") as f:
            content = f.read()

        demo_id = "demo-dataset-2024"
        DatasetService.save_and_analyze_dataset(
            dataset_id=demo_id,
            name="Demo Benchmark CI Dataset",
            filename="demo_ci_data.csv",
            content=content,
            is_demo=True
        )
        return demo_id

    @staticmethod
    def save_and_analyze_dataset(
        dataset_id: str,
        name: str,
        filename: str,
        content: str,
        is_demo: bool = False,
        min_executions: int = 3,
        min_failure_rate: float = 0.05,
        min_transitions: int = 1
    ) -> Dict[str, Any]:
        """
        Parses raw content, preprocesses records, runs flaky detection,
        classifies root causes, and persists results to SQLite.
        """
        # Step 1: Parse
        raw_records = parse_ci_data(filename, content)
        if not raw_records:
            raise ValueError("No parseable test execution records found in uploaded file.")

        # Step 2: Preprocess (Validate, Clean, Deduplicate, Normalize)
        clean_records = preprocess_test_executions(raw_records)
        if not clean_records:
            raise ValueError("No valid records remained after validation and preprocessing.")

        # Step 3: Run Flaky Detection
        flaky_results = detect_flaky_tests(
            clean_records,
            min_executions=min_executions,
            min_failure_rate=min_failure_rate,
            min_transitions=min_transitions
        )

        # Step 4: Classify Root Causes for detected tests
        for res in flaky_results:
            cat, conf, ev = classify_test_root_cause(res.get("error_messages", []))
            res["root_cause"] = cat
            res["confidence"] = conf
            res["evidence"] = ev

        # Step 5: Persist to SQLite
        platforms_present = list(set(r["platform"] for r in clean_records))
        platform_summary = " + ".join(
            "GitHub Actions" if p == "github_actions" else "GitLab CI"
            for p in sorted(platforms_present)
        )

        now_str = datetime.datetime.now(datetime.timezone.utc).isoformat()

        with get_db_connection() as conn:
            cursor = conn.cursor()

            # Delete prior data for this dataset_id if re-analyzing
            cursor.execute("DELETE FROM flaky_analysis_results WHERE dataset_id = ?;", (dataset_id,))
            cursor.execute("DELETE FROM test_executions WHERE dataset_id = ?;", (dataset_id,))
            cursor.execute("DELETE FROM analysis_config WHERE dataset_id = ?;", (dataset_id,))
            cursor.execute("DELETE FROM datasets WHERE id = ?;", (dataset_id,))

            # Insert dataset record
            cursor.execute("""
            INSERT INTO datasets (id, name, filename, is_demo, created_at, record_count, platform_summary)
            VALUES (?, ?, ?, ?, ?, ?, ?);
            """, (dataset_id, name, filename, 1 if is_demo else 0, now_str, len(clean_records), platform_summary))

            # Insert analysis config
            cursor.execute("""
            INSERT INTO analysis_config (dataset_id, min_executions, min_failure_rate, min_transitions)
            VALUES (?, ?, ?, ?);
            """, (dataset_id, min_executions, min_failure_rate, min_transitions))

            # Batch insert test executions
            exec_rows = [
                (
                    dataset_id, r["repository"], r["platform"], r["workflow"], r["run_id"],
                    r["test_name"], r["status"], r["timestamp"], r["duration"], r["error_message"],
                    r["commit_sha"], r["branch"], r["job_name"], r["retry_count"], r["deployment_status"]
                )
                for r in clean_records
            ]
            cursor.executemany("""
            INSERT INTO test_executions (
                dataset_id, repository, platform, workflow, run_id,
                test_name, status, timestamp, duration, error_message,
                commit_sha, branch, job_name, retry_count, deployment_status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """, exec_rows)

            # Batch insert flaky results
            flaky_rows = [
                (
                    dataset_id, r["repository"], r["platform"], r["workflow"], r["test_name"],
                    r["total_executions"], r["pass_count"], r["fail_count"], r["transitions"],
                    r["flakiness_score"], 1 if r["is_flaky"] else 0, 1 if r["is_stable_fail"] else 0,
                    r["root_cause"], r["confidence"], r["evidence"]
                )
                for r in flaky_results
            ]
            cursor.executemany("""
            INSERT INTO flaky_analysis_results (
                dataset_id, repository, platform, workflow, test_name,
                total_executions, pass_count, fail_count, transitions,
                flakiness_score, is_flaky, is_stable_fail, root_cause, confidence, evidence
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """, flaky_rows)

        return {
            "dataset_id": dataset_id,
            "record_count": len(clean_records),
            "flaky_tests_count": sum(1 for f in flaky_results if f["is_flaky"]),
            "stable_failures_count": sum(1 for f in flaky_results if f["is_stable_fail"])
        }

    @staticmethod
    def get_datasets() -> List[Dict[str, Any]]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM datasets ORDER BY is_demo DESC, created_at DESC;")
            rows = cursor.fetchall()
            return [dict(r) for r in rows]

    @staticmethod
    def get_dataset_meta(dataset_id: str) -> Optional[Dict[str, Any]]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM datasets WHERE id = ?;", (dataset_id,))
            row = cursor.fetchone()
            if row:
                d = dict(row)
                d["is_demo"] = bool(d["is_demo"])
                return d
            return None

    @staticmethod
    def get_default_or_active_dataset_id() -> str:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            # If user uploaded dataset exists, prefer the latest one; otherwise demo
            cursor.execute("SELECT id FROM datasets WHERE is_demo = 0 ORDER BY created_at DESC LIMIT 1;")
            user_ds = cursor.fetchone()
            if user_ds:
                return user_ds["id"]
            cursor.execute("SELECT id FROM datasets WHERE is_demo = 1 LIMIT 1;")
            demo_ds = cursor.fetchone()
            if demo_ds:
                return demo_ds["id"]
        return DatasetService.ensure_demo_dataset_loaded()

    @staticmethod
    def get_flaky_tests(dataset_id: str) -> List[Dict[str, Any]]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
            SELECT * FROM flaky_analysis_results
            WHERE dataset_id = ?
            ORDER BY is_flaky DESC, flakiness_score DESC, fail_count DESC;
            """, (dataset_id,))
            rows = cursor.fetchall()
            out = []
            for r in rows:
                item = dict(r)
                item["is_flaky"] = bool(item["is_flaky"])
                item["is_stable_fail"] = bool(item["is_stable_fail"])
                total = item["total_executions"]
                item["failure_rate"] = round(item["fail_count"] / total, 4) if total > 0 else 0.0
                out.append(item)
            return out

    @staticmethod
    def get_test_drill_down(dataset_id: str, test_name: str) -> Optional[Dict[str, Any]]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
            SELECT * FROM flaky_analysis_results
            WHERE dataset_id = ? AND test_name = ?
            LIMIT 1;
            """, (dataset_id, test_name))
            meta_row = cursor.fetchone()
            if not meta_row:
                return None

            res = dict(meta_row)
            res["is_flaky"] = bool(res["is_flaky"])
            res["is_stable_fail"] = bool(res["is_stable_fail"])
            total = res["total_executions"]
            res["pass_rate"] = round(res["pass_count"] / total, 4) if total > 0 else 0.0
            res["failure_rate"] = round(res["fail_count"] / total, 4) if total > 0 else 0.0

            # Get chronological execution history
            cursor.execute("""
            SELECT run_id, status, timestamp, duration, error_message, commit_sha, branch, job_name, retry_count, deployment_status
            FROM test_executions
            WHERE dataset_id = ? AND test_name = ?
            ORDER BY timestamp ASC;
            """, (dataset_id, test_name))
            history_rows = cursor.fetchall()
            res["history"] = [dict(h) for h in history_rows]
            res["branch"] = res["history"][0]["branch"] if res["history"] else "main"

            return res

    @staticmethod
    def get_dashboard_summary(dataset_id: str) -> Dict[str, Any]:
        meta = DatasetService.get_dataset_meta(dataset_id)
        if not meta:
            raise ValueError(f"Dataset {dataset_id} not found.")

        with get_db_connection() as conn:
            cursor = conn.cursor()
            # Fetch all executions for this dataset
            cursor.execute("""
            SELECT repository, platform, workflow, run_id, test_name, status, timestamp, duration, error_message, commit_sha, deployment_status
            FROM test_executions
            WHERE dataset_id = ?;
            """, (dataset_id,))
            records = [dict(r) for r in cursor.fetchall()]

        flaky_tests = DatasetService.get_flaky_tests(dataset_id)
        stability = calculate_pipeline_metrics(records, flaky_tests)

        repos = set(r["repository"] for r in records)
        ci_runs = set(r["run_id"] for r in records)
        unique_tests = set(r["test_name"] for r in records)

        flaky_count = sum(1 for f in flaky_tests if f["is_flaky"])
        stable_fail_count = sum(1 for f in flaky_tests if f["is_stable_fail"])

        # Top flaky tests (up to 5)
        top_flaky = [f for f in flaky_tests if f["is_flaky"]][:5]

        # Root cause distribution
        cause_counts: Dict[str, int] = {}
        for f in flaky_tests:
            if f["is_flaky"]:
                rc = f["root_cause"]
                cause_counts[rc] = cause_counts.get(rc, 0) + 1

        root_cause_distribution = [
            {"category": k, "count": v, "percentage": round((v / flaky_count) * 100.0, 1) if flaky_count else 0.0}
            for k, v in sorted(cause_counts.items(), key=lambda x: x[1], reverse=True)
        ]

        # Recent failures (up to 8)
        recent_fails = [
            r for r in sorted(records, key=lambda x: x["timestamp"], reverse=True)
            if r["status"] == "FAIL"
        ][:8]

        return {
            "dataset_info": meta,
            "total_repositories": len(repos),
            "total_ci_runs": len(ci_runs),
            "total_test_executions": len(records),
            "total_unique_tests": len(unique_tests),
            "flaky_tests_detected": flaky_count,
            "stable_failures_detected": stable_fail_count,
            "flaky_failure_rate": stability["flaky_failure_rate"],
            "build_success_rate": stability["build_success_rate"],
            "average_mttr_display": stability["mttr_display"],
            "total_failed_builds": stability["failed_runs"],
            "top_flaky_tests": top_flaky,
            "root_cause_distribution": root_cause_distribution,
            "recent_failures": recent_fails,
            "stability_trend": stability["time_series"]
        }

    @staticmethod
    def get_root_causes(dataset_id: str) -> Dict[str, Any]:
        flaky_tests = DatasetService.get_flaky_tests(dataset_id)
        flaky_only = [f for f in flaky_tests if f["is_flaky"]]
        total_flaky = len(flaky_only)

        cat_map: Dict[str, Dict[str, Any]] = {}
        for f in flaky_only:
            cat = f["root_cause"]
            if cat not in cat_map:
                cat_map[cat] = {
                    "category": cat,
                    "count": 0,
                    "tests": [],
                    "evidence": []
                }
            cat_map[cat]["count"] += 1
            cat_map[cat]["tests"].append(f["test_name"])
            if f["evidence"] and f["evidence"] not in cat_map[cat]["evidence"]:
                cat_map[cat]["evidence"].append(f["evidence"])

        categories = []
        unknown_count = 0
        for cat, data in sorted(cat_map.items(), key=lambda x: x[1]["count"], reverse=True):
            pct = round((data["count"] / total_flaky) * 100.0, 1) if total_flaky > 0 else 0.0
            if cat == "Unknown":
                unknown_count = data["count"]
            categories.append({
                "category": cat,
                "count": data["count"],
                "percentage": pct,
                "top_tests": data["tests"][:5],
                "sample_evidence": data["evidence"][:3]
            })

        return {
            "categories": categories,
            "total_flaky_failures": total_flaky,
            "unknown_count": unknown_count,
            "unknown_percentage": round((unknown_count / total_flaky) * 100.0, 1) if total_flaky > 0 else 0.0
        }

    @staticmethod
    def get_pipeline_stability(dataset_id: str) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
            SELECT repository, platform, workflow, run_id, test_name, status, timestamp, deployment_status
            FROM test_executions WHERE dataset_id = ?;
            """, (dataset_id,))
            records = [dict(r) for r in cursor.fetchall()]

        flaky_tests = DatasetService.get_flaky_tests(dataset_id)
        return calculate_pipeline_metrics(records, flaky_tests)

    @staticmethod
    def get_repository_comparison(dataset_id: str) -> List[Dict[str, Any]]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
            SELECT repository, platform, workflow, run_id, test_name, status, timestamp
            FROM test_executions WHERE dataset_id = ?;
            """, (dataset_id,))
            records = [dict(r) for r in cursor.fetchall()]

        flaky_tests = DatasetService.get_flaky_tests(dataset_id)
        return compare_repositories(records, flaky_tests)

    @staticmethod
    def get_platform_comparison(dataset_id: str) -> List[Dict[str, Any]]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
            SELECT repository, platform, workflow, run_id, test_name, status, timestamp
            FROM test_executions WHERE dataset_id = ?;
            """, (dataset_id,))
            records = [dict(r) for r in cursor.fetchall()]

        flaky_tests = DatasetService.get_flaky_tests(dataset_id)
        return compare_platforms(records, flaky_tests)

    @staticmethod
    def get_recommendations(dataset_id: str) -> List[Dict[str, Any]]:
        flaky_tests = DatasetService.get_flaky_tests(dataset_id)
        cause_counts = {}
        for f in flaky_tests:
            if f["is_flaky"]:
                rc = f["root_cause"]
                cause_counts[rc] = cause_counts.get(rc, 0) + 1

        return generate_recommendations(flaky_tests, cause_counts)
