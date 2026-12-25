"""
Data Preprocessing Pipeline for CI Log and Test Execution Records.
Implements validation, deduplication, normalization, and feature extraction.
"""
import re
import datetime
from typing import List, Dict, Any, Tuple
import pandas as pd
import numpy as np

def validate_record(record: Dict[str, Any]) -> Tuple[bool, str]:
    """Validates that minimum required fields exist and are non-empty."""
    required = ["repository", "test_name", "status"]
    for field in required:
        val = record.get(field)
        if val is None or str(val).strip() == "":
            return False, f"Missing required field: {field}"
    return True, ""

def normalize_status(raw_status: Any) -> str:
    """Standardizes various test status synonyms to either 'PASS' or 'FAIL'."""
    s = str(raw_status).strip().upper()
    if s in {"PASS", "PASSED", "SUCCESS", "SUCCESSFUL", "OK", "TRUE", "0"}:
        return "PASS"
    return "FAIL"

def normalize_platform(raw_platform: Any) -> str:
    """Standardizes platform identifier to 'github_actions' or 'gitlab_ci'."""
    p = str(raw_platform).strip().lower()
    if "gitlab" in p:
        return "gitlab_ci"
    return "github_actions"

def normalize_timestamp(raw_ts: Any) -> str:
    """
    Parses timestamp into standard ISO-8601 UTC string.
    If parsing fails, returns current UTC timestamp without crashing.
    """
    if not raw_ts or str(raw_ts).strip() == "" or str(raw_ts).lower() == "unknown":
        return datetime.datetime.now(datetime.timezone.utc).isoformat()

    s = str(raw_ts).strip()
    # Try ISO formats
    try:
        # replace trailing Z with +00:00
        clean_s = s.replace("Z", "+00:00")
        dt = datetime.datetime.fromisoformat(clean_s)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=datetime.timezone.utc)
        return dt.isoformat()
    except Exception:
        pass

    # Try standard patterns
    patterns = [
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d %H:%M:%S.%f",
        "%Y/%m/%d %H:%M:%S",
        "%d-%m-%Y %H:%M:%S",
    ]
    for pat in patterns:
        try:
            dt = datetime.datetime.strptime(s, pat).replace(tzinfo=datetime.timezone.utc)
            return dt.isoformat()
        except Exception:
            continue

    # Try numeric epoch
    try:
        val = float(s)
        if val > 1e11:  # milliseconds
            val /= 1000.0
        dt = datetime.datetime.fromtimestamp(val, tz=datetime.timezone.utc)
        return dt.isoformat()
    except Exception:
        pass

    return datetime.datetime.now(datetime.timezone.utc).isoformat()

def clean_test_name(raw_name: Any) -> str:
    """Cleans up extra whitespace, leading quotes, or path slashes in test names."""
    if not raw_name:
        return "unknown_test"
    cleaned = str(raw_name).strip().strip("'\"`")
    # Normalize backslashes to forward slashes for tests
    cleaned = cleaned.replace("\\", "/")
    return cleaned

def preprocess_test_executions(records: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Executes end-to-end preprocessing:
    1. Validation
    2. Missing value imputation
    3. Normalization (status, platform, timestamp, test name)
    4. Duplicate removal
    5. Sorting by timestamp
    """
    if not records:
        return []

    valid_records = []
    for r in records:
        is_valid, _ = validate_record(r)
        if not is_valid:
            continue

        clean_r = {
            "repository": str(r.get("repository", "Unknown/Repository")).strip(),
            "platform": normalize_platform(r.get("platform", "github_actions")),
            "workflow": str(r.get("workflow", "ci.yml")).strip() or "ci.yml",
            "run_id": str(r.get("run_id", "RUN-001")).strip() or "RUN-001",
            "test_name": clean_test_name(r.get("test_name")),
            "status": normalize_status(r.get("status")),
            "timestamp": normalize_timestamp(r.get("timestamp")),
            "duration": float(r.get("duration", 0.0) or 0.0),
            "error_message": str(r.get("error_message", "") or "").strip(),
            "commit_sha": str(r.get("commit_sha", "") or "").strip(),
            "branch": str(r.get("branch", "main") or "main").strip(),
            "job_name": str(r.get("job_name", "test") or "test").strip(),
            "retry_count": int(r.get("retry_count", 0) or 0),
            "deployment_status": str(r.get("deployment_status", "none") or "none").lower().strip()
        }
        valid_records.append(clean_r)

    if not valid_records:
        return []

    # Use Pandas for deduplication and sorting
    df = pd.DataFrame(valid_records)

    # Duplicate removal: same run_id, repository, test_name, status, timestamp
    # Keep first occurrence
    df = df.drop_duplicates(subset=["repository", "run_id", "test_name", "timestamp"], keep="first")

    # Sort chronologically by timestamp
    try:
        df["parsed_ts"] = pd.to_datetime(df["timestamp"], utc=True, errors="coerce")
        df = df.sort_values(by=["repository", "test_name", "parsed_ts"])
        df = df.drop(columns=["parsed_ts"])
    except Exception:
        pass

    return df.to_dict(orient="records")
