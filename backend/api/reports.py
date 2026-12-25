"""
Reports and Data Export Endpoints.
Provides downloadable CSV of flaky tests, JSON summary, and printable HTML reports.
"""
from fastapi import APIRouter, Query, Response, HTTPException
from fastapi.responses import HTMLResponse
from typing import Optional
from backend.services.dataset_service import DatasetService
from backend.services.report_service import ReportService

router = APIRouter()

@router.get("/export/flaky-tests")
def export_flaky_tests_csv(dataset_id: Optional[str] = Query(None)):
    active_id = dataset_id or DatasetService.get_default_or_active_dataset_id()
    try:
        csv_data = ReportService.export_flaky_tests_csv(active_id)
        return Response(
            content=csv_data,
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename=flaky_tests_{active_id}.csv"}
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/export/summary")
def export_summary_json(dataset_id: Optional[str] = Query(None)):
    active_id = dataset_id or DatasetService.get_default_or_active_dataset_id()
    try:
        json_data = ReportService.export_summary_json(active_id)
        return Response(
            content=json_data,
            media_type="application/json",
            headers={"Content-Disposition": f"attachment; filename=ci_stability_summary_{active_id}.json"}
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/export/report-html", response_class=HTMLResponse)
def export_report_html(dataset_id: Optional[str] = Query(None)):
    active_id = dataset_id or DatasetService.get_default_or_active_dataset_id()
    try:
        html_content = ReportService.generate_html_report(active_id)
        return HTMLResponse(content=html_content)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
