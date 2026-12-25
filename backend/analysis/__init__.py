"""
Analysis package for CI Flaky Test Analysis.
"""
from .preprocessing import preprocess_test_executions, normalize_status, normalize_platform
from .flaky_detector import detect_flaky_tests, calculate_flakiness_score
from .root_cause_classifier import classify_error_message, classify_test_root_cause
from .impact_analysis import calculate_pipeline_metrics, compare_repositories, compare_platforms
from .recommendations import generate_recommendations
