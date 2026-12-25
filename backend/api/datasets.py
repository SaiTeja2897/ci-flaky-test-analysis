"""
Dataset Management API.
Supports listing datasets, loading demo data, uploading CSV/JSON/log files, and triggering re-analysis.
"""
import uuid
import os
from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from typing import Optional, List
from backend.services.dataset_service import DatasetService
from backend.schemas import DatasetMeta, AnalysisConfig

router = APIRouter()

@router.get("/datasets", response_model=List[DatasetMeta])
def list_datasets():
    DatasetService.ensure_demo_dataset_loaded()
    return DatasetService.get_datasets()

@router.post("/datasets/load-demo")
def load_demo_dataset():
    """Forces reloading or resetting the benchmark demo dataset."""
    demo_id = DatasetService.ensure_demo_dataset_loaded()
    return {"status": "success", "dataset_id": demo_id, "message": "Demo benchmark dataset loaded."}

@router.post("/upload")
async def upload_dataset(
    file: UploadFile = File(...),
    dataset_name: Optional[str] = Form(None),
    min_executions: int = Form(3),
    min_failure_rate: float = Form(0.05),
    min_transitions: int = Form(1)
):
    """
    Accepts CSV, JSON, TXT, or CI log file uploads.
    Validates file format and size, parses records, runs analysis, and stores in SQLite.
    """
    # Validation: File size limit (e.g., 25 MB max)
    content_bytes = await file.read()
    if len(content_bytes) > 25 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="File too large. Maximum size is 25 MB.")

    if len(content_bytes) == 0:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    # Validation: File extension check
    filename = file.filename or "uploaded_ci_data.txt"
    ext = os.path.splitext(filename)[1].lower()
    valid_exts = {".csv", ".json", ".txt", ".log", ".tsv"}
    if ext not in valid_exts:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file format '{ext}'. Accepted formats: CSV, JSON, TXT, LOG, TSV."
        )

    try:
        content_str = content_bytes.decode("utf-8")
    except UnicodeDecodeError:
        try:
            content_str = content_bytes.decode("latin-1")
        except Exception:
            raise HTTPException(status_code=400, detail="Unable to decode file content as text.")

    new_id = f"ds-{uuid.uuid4().hex[:10]}"
    name = dataset_name.strip() if dataset_name and dataset_name.strip() else f"Uploaded ({filename})"

    try:
        result = DatasetService.save_and_analyze_dataset(
            dataset_id=new_id,
            name=name,
            filename=filename,
            content=content_str,
            is_demo=False,
            min_executions=min_executions,
            min_failure_rate=min_failure_rate,
            min_transitions=min_transitions
        )
        return {
            "status": "success",
            "message": "Dataset uploaded, validated, and analyzed successfully.",
            "data": result
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Data processing error: {str(e)}")

@router.post("/analyze")
def trigger_analysis(
    dataset_id: str = Form(...),
    min_executions: int = Form(3),
    min_failure_rate: float = Form(0.05),
    min_transitions: int = Form(1)
):
    """Re-analyzes an existing dataset with adjusted flakiness thresholds."""
    meta = DatasetService.get_dataset_meta(dataset_id)
    if not meta:
        raise HTTPException(status_code=404, detail="Dataset not found.")

    from backend.database import get_db_connection
    from backend.analysis.flaky_detector import detect_flaky_tests
    from backend.analysis.root_cause_classifier import classify_test_root_cause

    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM test_executions WHERE dataset_id = ?;", (dataset_id,))
        records = [dict(r) for r in cursor.fetchall()]

    if not records:
        raise HTTPException(status_code=400, detail="Dataset contains no execution records to re-analyze.")

    flaky_results = detect_flaky_tests(
        records,
        min_executions=min_executions,
        min_failure_rate=min_failure_rate,
        min_transitions=min_transitions
    )

    for res in flaky_results:
        cat, conf, ev = classify_test_root_cause(res.get("error_messages", []))
        res["root_cause"] = cat
        res["confidence"] = conf
        res["evidence"] = ev

    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM flaky_analysis_results WHERE dataset_id = ?;", (dataset_id,))
        cursor.execute("UPDATE analysis_config SET min_executions = ?, min_failure_rate = ?, min_transitions = ? WHERE dataset_id = ?;",
                       (min_executions, min_failure_rate, min_transitions, dataset_id))

        flaky_rows = [
            (
                dataset_id, r["repository"], r["platform"], r["workflow"], r["test_name"],
                r["total_executions"], r["pass_count"], r["fail_count"], r["transitions"],
                r["flakiness_score"], 1 if r["is_flaky"] else 0, 1 if r["is_stable_fail"] else 0,
                r["root_cause"], r["confidence"], r["evidence"]
            )
            for r in flaky_results
        ]
        cursor.executemany("""
        INSERT INTO flaky_analysis_results (
            dataset_id, repository, platform, workflow, test_name,
            total_executions, pass_count, fail_count, transitions,
            flakiness_score, is_flaky, is_stable_fail, root_cause, confidence, evidence
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
        """, flaky_rows)

    return {
        "status": "success",
        "dataset_id": dataset_id,
        "flaky_tests_count": sum(1 for f in flaky_results if f["is_flaky"]),
        "stable_failures_count": sum(1 for f in flaky_results if f["is_stable_fail"])
    }
