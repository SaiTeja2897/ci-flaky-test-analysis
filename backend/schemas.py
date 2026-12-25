"""
Pydantic Schemas for API Requests, Responses, and Analytical Models.
"""
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field

class DatasetMeta(BaseModel):
    id: str
    name: str
    filename: str
    is_demo: bool
    created_at: str
    record_count: int
    platform_summary: Optional[str] = ""

class AnalysisConfig(BaseModel):
    min_executions: int = Field(default=3, ge=2, description="Minimum executions to analyze flakiness")
    min_failure_rate: float = Field(default=0.05, ge=0.0, le=1.0, description="Minimum failure percentage")
    min_transitions: int = Field(default=1, ge=1, description="Minimum PASS<->FAIL transitions")

class TestExecutionDetail(BaseModel):
    run_id: str
    status: str
    timestamp: str
    duration: float
    error_message: Optional[str] = ""
    commit_sha: Optional[str] = ""
    branch: Optional[str] = ""
    job_name: Optional[str] = ""
    retry_count: int = 0
    deployment_status: Optional[str] = "none"

class FlakyTestItem(BaseModel):
    id: int
    repository: str
    platform: str
    workflow: str
    test_name: str
    total_executions: int
    pass_count: int
    fail_count: int
    transitions: int
    flakiness_score: float
    failure_rate: float
    is_flaky: bool
    is_stable_fail: bool
    root_cause: str
    confidence: str
    evidence: str

class TestDrillDown(BaseModel):
    test_name: str
    repository: str
    platform: str
    workflow: str
    branch: str
    total_executions: int
    pass_count: int
    fail_count: int
    pass_rate: float
    failure_rate: float
    flakiness_score: float
    transitions: int
    is_flaky: bool
    is_stable_fail: bool
    root_cause: str
    confidence: str
    evidence: str
    history: List[TestExecutionDetail]

class RootCauseCategory(BaseModel):
    category: str
    count: int
    percentage: float
    top_tests: List[str]
    sample_evidence: List[str]

class RootCauseSummaryResponse(BaseModel):
    categories: List[RootCauseCategory]
    total_flaky_failures: int
    unknown_count: int
    unknown_percentage: float

class PipelineStabilityMetrics(BaseModel):
    total_runs: int
    successful_runs: int
    failed_runs: int
    build_success_rate: float
    build_failure_rate: float
    flaky_failure_rate: float
    mttr_hours: Optional[float] = None
    mttr_display: str
    deployment_frequency: str
    time_series: List[Dict[str, Any]]

class RepositoryComparisonItem(BaseModel):
    repository: str
    platform: str
    ci_runs: int
    total_tests: int
    success_rate: float
    failure_rate: float
    flaky_tests_count: int
    flakiness_rate: float
    mttr_display: str

class PlatformComparisonItem(BaseModel):
    platform: str
    repositories_count: int
    ci_runs_count: int
    success_rate: float
    failure_rate: float
    flaky_test_count: int
    flaky_rate: float
    avg_mttr_display: str

class RecommendationItem(BaseModel):
    id: str
    title: str
    category: str
    severity: str  # High, Medium, Low
    finding: str
    actionable_mitigation: str
    evidence_count: int

class DashboardResponse(BaseModel):
    dataset_info: DatasetMeta
    total_repositories: int
    total_ci_runs: int
    total_test_executions: int
    total_unique_tests: int
    flaky_tests_detected: int
    stable_failures_detected: int
    flaky_failure_rate: float
    build_success_rate: float
    average_mttr_display: str
    total_failed_builds: int
    top_flaky_tests: List[FlakyTestItem]
    root_cause_distribution: List[Dict[str, Any]]
    recent_failures: List[Dict[str, Any]]
    stability_trend: List[Dict[str, Any]]
