"""
Tests and Flaky Test API Endpoints.
Supports querying detected flaky tests, filtering by repository/platform/root-cause,
and drilling down into individual test execution histories.
"""
from fastapi import APIRouter, Query, HTTPException
from typing import Optional, List
from backend.services.dataset_service import DatasetService
from backend.schemas import FlakyTestItem, TestDrillDown

router = APIRouter()

@router.get("/flaky-tests", response_model=List[FlakyTestItem])
def get_flaky_tests(
    dataset_id: Optional[str] = Query(None),
    repository: Optional[str] = Query(None),
    platform: Optional[str] = Query(None),
    root_cause: Optional[str] = Query(None),
    flaky_only: bool = Query(True)
):
    active_id = dataset_id or DatasetService.get_default_or_active_dataset_id()
    tests = DatasetService.get_flaky_tests(active_id)

    # Filter
    if flaky_only:
        tests = [t for t in tests if t["is_flaky"]]
    if repository:
        tests = [t for t in tests if t["repository"].lower() == repository.lower()]
    if platform:
        tests = [t for t in tests if t["platform"].lower() == platform.lower()]
    if root_cause:
        tests = [t for t in tests if t["root_cause"].lower() == root_cause.lower()]

    return tests

@router.get("/tests", response_model=List[FlakyTestItem])
def get_all_analyzed_tests(
    dataset_id: Optional[str] = Query(None),
    repository: Optional[str] = Query(None)
):
    """Returns all analyzed tests including stable passes and stable failures."""
    active_id = dataset_id or DatasetService.get_default_or_active_dataset_id()
    tests = DatasetService.get_flaky_tests(active_id)
    if repository:
        tests = [t for t in tests if t["repository"].lower() == repository.lower()]
    return tests

@router.get("/test/{test_name:path}", response_model=TestDrillDown)
def get_test_detail(
    test_name: str,
    dataset_id: Optional[str] = Query(None)
):
    active_id = dataset_id or DatasetService.get_default_or_active_dataset_id()
    drill_down = DatasetService.get_test_drill_down(active_id, test_name)
    if not drill_down:
        raise HTTPException(status_code=404, detail=f"Test '{test_name}' not found in dataset {active_id}.")
    return drill_down
