"""
Integration tests for FastAPI REST Endpoints.
Verifies health checks, dataset lifecycle, flaky tests query, upload validation, and exports.
"""
import io
import pytest
from fastapi.testclient import TestClient
from backend.main import app
from backend.database import init_db
from backend.services.dataset_service import DatasetService

@pytest.fixture(autouse=True, scope="session")
def setup_test_db():
    init_db()
    DatasetService.ensure_demo_dataset_loaded()

client = TestClient(app)

def test_health_endpoint():
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "version" in data

def test_datasets_and_demo():
    # Load demo dataset
    res_load = client.post("/api/datasets/load-demo")
    assert res_load.status_code == 200
    assert "demo" in res_load.json()["dataset_id"]

    # List datasets
    res_list = client.get("/api/datasets")
    assert res_list.status_code == 200
    datasets = res_list.json()
    assert len(datasets) >= 1
    assert any(d["is_demo"] for d in datasets)

def test_dashboard_endpoint():
    response = client.get("/api/dashboard")
    assert response.status_code == 200
    data = response.json()
    assert "total_repositories" in data
    assert "total_ci_runs" in data
    assert "flaky_tests_detected" in data
    assert "build_success_rate" in data
    assert "top_flaky_tests" in data
    assert data["flaky_tests_detected"] > 0
    assert len(data["top_flaky_tests"]) > 0

def test_flaky_tests_and_drilldown():
    res = client.get("/api/flaky-tests")
    assert res.status_code == 200
    flaky_list = res.json()
    assert len(flaky_list) > 0
    first_flaky = flaky_list[0]
    assert first_flaky["is_flaky"] is True
    assert first_flaky["transitions"] >= 1

    # Drill down into test
    test_name = first_flaky["test_name"]
    res_detail = client.get(f"/api/test/{test_name}")
    assert res_detail.status_code == 200
    detail = res_detail.json()
    assert detail["test_name"] == test_name
    assert "history" in detail
    assert len(detail["history"]) >= 2

def test_root_causes_endpoint():
    res = client.get("/api/root-causes")
    assert res.status_code == 200
    data = res.json()
    assert "categories" in data
    assert "total_flaky_failures" in data
    assert len(data["categories"]) > 0

def test_pipeline_stability_endpoint():
    res = client.get("/api/pipeline-stability")
    assert res.status_code == 200
    data = res.json()
    assert "build_success_rate" in data
    assert "time_series" in data
    assert "mttr_display" in data

def test_repository_and_platform_comparisons():
    demo_id = "demo-dataset-2024"
    res_repos = client.get(f"/api/repositories?dataset_id={demo_id}")
    assert res_repos.status_code == 200
    repos = res_repos.json()
    assert len(repos) >= 2

    res_plat = client.get(f"/api/platforms?dataset_id={demo_id}")
    assert res_plat.status_code == 200
    platforms = res_plat.json()
    assert len(platforms) == 2
    plat_names = [p["platform"] for p in platforms]
    assert "github_actions" in plat_names
    assert "gitlab_ci" in plat_names

def test_recommendations_endpoint():
    res = client.get("/api/recommendations")
    assert res.status_code == 200
    recs = res.json()
    assert len(recs) > 0
    assert "actionable_mitigation" in recs[0]

def test_upload_valid_csv():
    csv_content = """repository,platform,workflow,run_id,test_name,status,timestamp,duration,error_message
testorg/app,github_actions,ci.yml,RUN-101,test_feature_a,PASS,2024-03-01T10:00:00Z,1.0,
testorg/app,github_actions,ci.yml,RUN-102,test_feature_a,FAIL,2024-03-01T11:00:00Z,1.2,HTTP 500 Internal Server Error
testorg/app,github_actions,ci.yml,RUN-103,test_feature_a,PASS,2024-03-01T12:00:00Z,1.1,
testorg/app,github_actions,ci.yml,RUN-101,test_feature_b,PASS,2024-03-01T10:00:00Z,0.5,
testorg/app,github_actions,ci.yml,RUN-102,test_feature_b,PASS,2024-03-01T11:00:00Z,0.5,
testorg/app,github_actions,ci.yml,RUN-103,test_feature_b,PASS,2024-03-01T12:00:00Z,0.5,
"""
    files = {"file": ("test_upload.csv", io.BytesIO(csv_content.encode("utf-8")), "text/csv")}
    res = client.post("/api/upload", files=files, data={"dataset_name": "Test Upload Dataset"})
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "success"
    assert data["data"]["record_count"] == 6

def test_upload_invalid_file_format():
    files = {"file": ("malicious_script.exe", io.BytesIO(b"binary-content"), "application/octet-stream")}
    res = client.post("/api/upload", files=files)
    assert res.status_code == 400
    assert "Unsupported file format" in res.json()["detail"]

def test_upload_empty_file():
    files = {"file": ("empty.csv", io.BytesIO(b""), "text/csv")}
    res = client.post("/api/upload", files=files)
    assert res.status_code == 400
    assert "empty" in res.json()["detail"].lower()

def test_export_endpoints():
    res_csv = client.get("/api/export/flaky-tests")
    assert res_csv.status_code == 200
    assert "text/csv" in res_csv.headers["content-type"]
    assert "repository" in res_csv.text

    res_json = client.get("/api/export/summary")
    assert res_json.status_code == 200
    assert "application/json" in res_json.headers["content-type"]
    summary_obj = res_json.json()
    assert "summary_metrics" in summary_obj

    res_html = client.get("/api/export/report-html")
    assert res_html.status_code == 200
    assert "text/html" in res_html.headers["content-type"]
    assert "CI Flaky Test Analysis" in res_html.text
