"""
Unit tests for Data Preprocessing Pipeline.
Validates normalization, validation rules, deduplication, and timestamp parsing.
"""
import pytest
from backend.analysis.preprocessing import (
    validate_record,
    normalize_status,
    normalize_platform,
    normalize_timestamp,
    clean_test_name,
    preprocess_test_executions
)

def test_validate_record():
    valid = {"repository": "repoA", "test_name": "test_1", "status": "PASS"}
    ok, _ = validate_record(valid)
    assert ok is True

    invalid1 = {"repository": "", "test_name": "test_1", "status": "PASS"}
    ok1, msg1 = validate_record(invalid1)
    assert ok1 is False
    assert "repository" in msg1

    invalid2 = {"repository": "repoA", "status": "PASS"}
    ok2, _ = validate_record(invalid2)
    assert ok2 is False

def test_normalize_status():
    assert normalize_status("passed") == "PASS"
    assert normalize_status("SUCCESS") == "PASS"
    assert normalize_status("ok") == "PASS"
    assert normalize_status("1") == "FAIL"
    assert normalize_status("FAILED") == "FAIL"
    assert normalize_status("error") == "FAIL"

def test_normalize_platform():
    assert normalize_platform("GitLab") == "gitlab_ci"
    assert normalize_platform("gitlab_ci") == "gitlab_ci"
    assert normalize_platform("GitHub Actions") == "github_actions"
    assert normalize_platform("GHA") == "github_actions"
    assert normalize_platform("unknown") == "github_actions"

def test_normalize_timestamp():
    ts1 = normalize_timestamp("2024-03-01T10:00:00Z")
    assert "2024-03-01" in ts1
    # Invalid fallback returns non-empty ISO string without throwing
    ts2 = normalize_timestamp("invalid-date-string")
    assert len(ts2) > 10

def test_clean_test_name():
    assert clean_test_name("  'test_foo'  ") == "test_foo"
    assert clean_test_name("path\\to\\test.py") == "path/to/test.py"

def test_preprocess_test_executions_deduplication():
    records = [
        {"repository": "repo1", "platform": "github", "run_id": "r1", "test_name": "t1", "status": "PASS", "timestamp": "2024-03-01T12:00:00Z"},
        # Exact duplicate
        {"repository": "repo1", "platform": "github", "run_id": "r1", "test_name": "t1", "status": "PASS", "timestamp": "2024-03-01T12:00:00Z"},
        # Different test
        {"repository": "repo1", "platform": "github", "run_id": "r1", "test_name": "t2", "status": "FAIL", "timestamp": "2024-03-01T12:00:00Z"}
    ]
    cleaned = preprocess_test_executions(records)
    assert len(cleaned) == 2
    assert {r["test_name"] for r in cleaned} == {"t1", "t2"}
