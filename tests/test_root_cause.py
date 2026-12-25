"""
Unit tests for Root-Cause Classification Engine.
Validates pattern matching against failure logs, confidence scoring,
and transparent unknown assignment.
"""
import pytest
from backend.analysis.root_cause_classifier import (
    classify_error_message,
    classify_test_root_cause
)

def test_classify_concurrency():
    msg = "Deadlock detected: thread 4 failed acquiring mutex lock on table; race condition"
    cat, conf, ev = classify_error_message(msg)
    assert cat == "Concurrency"
    assert conf in ("Medium", "High")
    assert any("deadlock" in e or "lock" in e or "race" in e for e in ev)

def test_classify_network():
    msg = "HTTP 504 Gateway Timeout: connection reset by peer during socket read"
    cat, conf, ev = classify_error_message(msg)
    assert cat == "Network"
    assert any("timeout" in e or "reset" in e or "504" in e for e in ev)

def test_classify_timing_async():
    msg = "TimeoutError: condition not met after 5000ms sleep; await task not ready"
    cat, conf, ev = classify_error_message(msg)
    assert cat == "Timing / Async Wait"

def test_classify_order_dependency():
    msg = "StatePollutionError: order dependency detected; cache was not cleared from preceding test"
    cat, conf, ev = classify_error_message(msg)
    assert cat == "Order Dependency"

def test_classify_environment():
    msg = "EnvironmentError: missing env variable CI_ENV_TARGET; OS platform architecture mismatch"
    cat, conf, ev = classify_error_message(msg)
    assert cat == "Environment"

def test_classify_randomness():
    msg = "AssertionError: random seed produced unexpected hash collision"
    cat, conf, ev = classify_error_message(msg)
    assert cat == "Randomness"

def test_classify_resource_infrastructure():
    msg = "ResourceExhausted: Out of memory (OOM killed), runner terminated exit code 137"
    cat, conf, ev = classify_error_message(msg)
    assert cat == "Resource / Infrastructure"

def test_classify_unknown_and_empty():
    # Empty message
    cat, conf, ev = classify_error_message("")
    assert cat == "Unknown"
    assert conf == "Unknown"

    # Arbitrary message with no keyword matches
    cat2, conf2, ev2 = classify_error_message("Calculated value was 42 but expected 43")
    assert cat2 == "Unknown"
    assert conf2 == "Low"

def test_aggregate_test_root_cause():
    messages = [
        "Deadlock on mutex lock",
        "Thread race condition in counter"
    ]
    cat, conf, ev = classify_test_root_cause(messages)
    assert cat == "Concurrency"
    assert len(ev) > 0
