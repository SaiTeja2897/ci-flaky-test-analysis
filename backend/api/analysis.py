"""
Analysis Endpoints: Root Causes, Pipeline Stability, Repository Comparison,
Platform Comparison, and Evidence-Based Recommendations.
"""
from fastapi import APIRouter, Query, HTTPException
from typing import Optional, List, Dict, Any
from backend.services.dataset_service import DatasetService
from backend.schemas import (
    RootCauseSummaryResponse,
    PipelineStabilityMetrics,
    RepositoryComparisonItem,
    PlatformComparisonItem,
    RecommendationItem
)

router = APIRouter()

@router.get("/root-causes", response_model=RootCauseSummaryResponse)
def get_root_causes(dataset_id: Optional[str] = Query(None)):
    active_id = dataset_id or DatasetService.get_default_or_active_dataset_id()
    try:
        return DatasetService.get_root_causes(active_id)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/pipeline-stability", response_model=PipelineStabilityMetrics)
def get_pipeline_stability(dataset_id: Optional[str] = Query(None)):
    active_id = dataset_id or DatasetService.get_default_or_active_dataset_id()
    try:
        return DatasetService.get_pipeline_stability(active_id)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/repositories", response_model=List[RepositoryComparisonItem])
def get_repositories(dataset_id: Optional[str] = Query(None)):
    active_id = dataset_id or DatasetService.get_default_or_active_dataset_id()
    try:
        return DatasetService.get_repository_comparison(active_id)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/platforms", response_model=List[PlatformComparisonItem])
def get_platforms(dataset_id: Optional[str] = Query(None)):
    active_id = dataset_id or DatasetService.get_default_or_active_dataset_id()
    try:
        return DatasetService.get_platform_comparison(active_id)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/recommendations", response_model=List[RecommendationItem])
def get_recommendations(dataset_id: Optional[str] = Query(None)):
    active_id = dataset_id or DatasetService.get_default_or_active_dataset_id()
    try:
        return DatasetService.get_recommendations(active_id)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
