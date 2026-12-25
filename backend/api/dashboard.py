"""
Dashboard REST API endpoint.
Returns high-level KPI cards, summary charts, and recent activity.
"""
from fastapi import APIRouter, Query, HTTPException
from typing import Optional
from backend.services.dataset_service import DatasetService
from backend.schemas import DashboardResponse

router = APIRouter()

@router.get("/dashboard", response_model=DashboardResponse)
def get_dashboard(dataset_id: Optional[str] = Query(None)):
    try:
        active_id = dataset_id or DatasetService.get_default_or_active_dataset_id()
        data = DatasetService.get_dashboard_summary(active_id)
        return data
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
