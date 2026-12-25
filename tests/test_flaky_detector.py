"""
Unit tests for Flaky Test Detection Engine.
Validates sequence transition tracking, deterministic vs intermittent classification,
and threshold constraints.
"""
import pytest
from backend.analysis.flaky_detector import (
    count_transitions,
    calculate_flakiness_score,
    detect_flaky_tests
)

def test_count_transitions():
    assert count_transitions(["PASS", "PASS", "PASS"]) == 0
    assert count_transitions(["FAIL", "FAIL", "FAIL"]) == 0
    assert count_transitions(["PASS", "FAIL"]) == 1
    assert count_transitions(["PASS", "FAIL", "PASS"]) == 2
    assert count_transitions(["PASS", "FAIL", "PASS", "FAIL", "PASS"]) == 4
    assert count_transitions([]) == 0
    assert count_transitions(["PASS"]) == 0

def test_calculate_flakiness_score():
    # Deterministic cases should yield 0
    assert calculate_flakiness_score(5, 5, 0, 0) == 0.0
    assert calculate_flakiness_score(5, 0, 5, 0) == 0.0

    # High transition rate
    score_high = calculate_flakiness_score(5, 3, 2, 4)
    assert 0.8 <= score_high <= 1.0

    # Low transition rate
    score_low = calculate_flakiness_score(10, 8, 2, 1)
    assert 0.0 < score_low < 0.5

def test_detect_flaky_vs_stable_failure():
    records = [
        # Flaky test (alternating outcomes)
        {"repository": "repoA", "platform": "github_actions", "workflow": "ci.yml", "run_id": "r1", "test_name": "test_flaky", "status": "PASS", "timestamp": "2024-03-01T01:00:00Z"},
        {"repository": "repoA", "platform": "github_actions", "workflow": "ci.yml", "run_id": "r2", "test_name": "test_flaky", "status": "FAIL", "timestamp": "2024-03-01T02:00:00Z"},
        {"repository": "repoA", "platform": "github_actions", "workflow": "ci.yml", "run_id": "r3", "test_name": "test_flaky", "status": "PASS", "timestamp": "2024-03-01T03:00:00Z"},

        # Stable failing test (consistently fails)
        {"repository": "repoA", "platform": "github_actions", "workflow": "ci.yml", "run_id": "r1", "test_name": "test_broken", "status": "FAIL", "timestamp": "2024-03-01T01:00:00Z"},
        {"repository": "repoA", "platform": "github_actions", "workflow": "ci.yml", "run_id": "r2", "test_name": "test_broken", "status": "FAIL", "timestamp": "2024-03-01T02:00:00Z"},
        {"repository": "repoA", "platform": "github_actions", "workflow": "ci.yml", "run_id": "r3", "test_name": "test_broken", "status": "FAIL", "timestamp": "2024-03-01T03:00:00Z"},

        # Stable passing test (consistently passes)
        {"repository": "repoA", "platform": "github_actions", "workflow": "ci.yml", "run_id": "r1", "test_name": "test_green", "status": "PASS", "timestamp": "2024-03-01T01:00:00Z"},
        {"repository": "repoA", "platform": "github_actions", "workflow": "ci.yml", "run_id": "r2", "test_name": "test_green", "status": "PASS", "timestamp": "2024-03-01T02:00:00Z"},
        {"repository": "repoA", "platform": "github_actions", "workflow": "ci.yml", "run_id": "r3", "test_name": "test_green", "status": "PASS", "timestamp": "2024-03-01T03:00:00Z"},
    ]

    results = detect_flaky_tests(records, min_executions=3, min_failure_rate=0.05, min_transitions=1)
    by_name = {r["test_name"]: r for r in results}

    assert by_name["test_flaky"]["is_flaky"] is True
    assert by_name["test_flaky"]["is_stable_fail"] is False
    assert by_name["test_flaky"]["transitions"] == 2
    assert by_name["test_flaky"]["flakiness_score"] > 0.0

    assert by_name["test_broken"]["is_flaky"] is False
    assert by_name["test_broken"]["is_stable_fail"] is True
    assert by_name["test_broken"]["transitions"] == 0

    assert by_name["test_green"]["is_flaky"] is False
    assert by_name["test_green"]["is_stable_fail"] is False

def test_threshold_constraints():
    records = [
        {"repository": "repoB", "platform": "gitlab_ci", "workflow": "ci.yml", "run_id": "r1", "test_name": "test_sparse", "status": "PASS", "timestamp": "2024-03-01T01:00:00Z"},
        {"repository": "repoB", "platform": "gitlab_ci", "workflow": "ci.yml", "run_id": "r2", "test_name": "test_sparse", "status": "FAIL", "timestamp": "2024-03-01T02:00:00Z"},
    ]
    # With min_executions = 3, 2 executions should not qualify as flaky
    results = detect_flaky_tests(records, min_executions=3)
    assert len(results) == 1
    assert results[0]["is_flaky"] is False
