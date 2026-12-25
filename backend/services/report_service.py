"""
Report Generation and Export Service.
Generates CSV, JSON, and printable standalone HTML reports of empirical findings.
"""
import io
import csv
import json
from typing import Dict, Any, List
from .dataset_service import DatasetService

class ReportService:
    @staticmethod
    def export_flaky_tests_csv(dataset_id: str) -> str:
        """Exports flaky tests table to CSV format."""
        flaky_tests = DatasetService.get_flaky_tests(dataset_id)
        output = io.StringIO()
        writer = csv.writer(output)

        headers = [
            "repository", "platform", "workflow", "test_name",
            "total_executions", "pass_count", "fail_count",
            "failure_rate", "transitions", "flakiness_score",
            "is_flaky", "is_stable_fail", "root_cause", "confidence", "evidence"
        ]
        writer.writerow(headers)

        for f in flaky_tests:
            writer.writerow([
                f["repository"], f["platform"], f["workflow"], f["test_name"],
                f["total_executions"], f["pass_count"], f["fail_count"],
                f["failure_rate"], f["transitions"], f["flakiness_score"],
                "YES" if f["is_flaky"] else "NO",
                "YES" if f["is_stable_fail"] else "NO",
                f["root_cause"], f["confidence"], f["evidence"]
            ])

        return output.getvalue()

    @staticmethod
    def export_summary_json(dataset_id: str) -> str:
        """Exports comprehensive analytical findings and metadata as structured JSON."""
        summary = DatasetService.get_dashboard_summary(dataset_id)
        stability = DatasetService.get_pipeline_stability(dataset_id)
        root_causes = DatasetService.get_root_causes(dataset_id)
        repos = DatasetService.get_repository_comparison(dataset_id)
        platforms = DatasetService.get_platform_comparison(dataset_id)
        recommendations = DatasetService.get_recommendations(dataset_id)

        data = {
            "academic_title": "An Empirical Investigation of Non-Deterministic Test Failures and Their Impact on CI Pipeline Stability",
            "dataset_meta": summary["dataset_info"],
            "summary_metrics": {
                "total_repositories": summary["total_repositories"],
                "total_ci_runs": summary["total_ci_runs"],
                "total_test_executions": summary["total_test_executions"],
                "flaky_tests_count": summary["flaky_tests_detected"],
                "stable_failures_count": summary["stable_failures_detected"],
                "flaky_failure_rate": summary["flaky_failure_rate"],
                "build_success_rate": summary["build_success_rate"],
                "average_mttr": summary["average_mttr_display"]
            },
            "root_causes": root_causes,
            "pipeline_stability": stability,
            "repository_comparison": repos,
            "platform_comparison": platforms,
            "recommendations": recommendations
        }
        return json.dumps(data, indent=2)

    @staticmethod
    def generate_html_report(dataset_id: str) -> str:
        """Generates a styled, standalone HTML report suitable for academic review and printing."""
        summary = DatasetService.get_dashboard_summary(dataset_id)
        flaky_tests = [f for f in DatasetService.get_flaky_tests(dataset_id) if f["is_flaky"]]
        root_causes = DatasetService.get_root_causes(dataset_id)
        recommendations = DatasetService.get_recommendations(dataset_id)

        dataset_badge = "DEMO / BENCHMARK DATASET" if summary["dataset_info"]["is_demo"] else "USER UPLOADED DATASET"

        flaky_rows_html = "".join(f"""
        <tr>
            <td style="font-family: monospace; font-size: 13px;">{f['test_name']}</td>
            <td>{f['repository']}</td>
            <td>{f['platform']}</td>
            <td>{f['total_executions']}</td>
            <td>{f['pass_count']} / {f['fail_count']}</td>
            <td><strong>{f['flakiness_score']:.2f}</strong></td>
            <td><span class="badge badge-cause">{f['root_cause']}</span></td>
            <td>{f['confidence']}</td>
        </tr>
        """ for f in flaky_tests)

        recs_html = "".join(f"""
        <div class="rec-card">
            <h4>{r['title']} <span class="badge badge-{r['severity'].lower()}">{r['severity']}</span></h4>
            <p><strong>Observed Evidence:</strong> {r['finding']}</p>
            <p><strong>Mitigation Strategy:</strong> {r['actionable_mitigation']}</p>
        </div>
        """ for r in recommendations)

        html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>CI Flaky Test Analysis & Stability Report</title>
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; margin: 40px; color: #1e293b; background: #fff; line-height: 1.5; }}
        h1 {{ font-size: 24px; color: #0f172a; margin-bottom: 4px; }}
        .subtitle {{ font-size: 14px; color: #64748b; margin-bottom: 24px; }}
        .header-meta {{ display: flex; gap: 16px; margin-bottom: 24px; padding: 12px 16px; background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 6px; font-size: 13px; }}
        .badge {{ display: inline-block; padding: 3px 8px; border-radius: 4px; font-size: 11px; font-weight: 600; text-transform: uppercase; }}
        .badge-demo {{ background: #fef3c7; color: #92400e; }}
        .badge-upload {{ background: #dcfce7; color: #166534; }}
        .badge-cause {{ background: #e0e7ff; color: #3730a3; }}
        .badge-high {{ background: #fee2e2; color: #991b1b; }}
        .badge-medium {{ background: #fef3c7; color: #92400e; }}
        .badge-low {{ background: #f1f5f9; color: #475569; }}
        .kpi-grid {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px; margin-bottom: 32px; }}
        .kpi-card {{ padding: 16px; background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 6px; }}
        .kpi-value {{ font-size: 22px; font-weight: 700; color: #0f172a; }}
        .kpi-label {{ font-size: 12px; color: #64748b; margin-top: 4px; text-transform: uppercase; }}
        table {{ width: 100%; border-collapse: collapse; margin-bottom: 32px; font-size: 13px; }}
        th, td {{ padding: 10px 12px; text-align: left; border-bottom: 1px solid #e2e8f0; }}
        th {{ background: #f1f5f9; color: #475569; font-weight: 600; }}
        .rec-card {{ padding: 14px; border-left: 4px solid #3b82f6; background: #f8fafc; margin-bottom: 12px; border-radius: 0 4px 4px 0; }}
        .rec-card h4 {{ margin: 0 0 6px 0; font-size: 14px; display: flex; justify-content: space-between; }}
        .rec-card p {{ margin: 4px 0; font-size: 13px; }}
        @media print {{ body {{ margin: 15mm; }} .no-print {{ display: none; }} }}
    </style>
</head>
<body>
    <div style="display: flex; justify-content: space-between; align-items: flex-start;">
        <div>
            <h1>An Empirical Investigation of Non-Deterministic Test Failures</h1>
            <div class="subtitle">CI Pipeline Stability & Flakiness Diagnostic Report</div>
        </div>
        <div>
            <span class="badge {'badge-demo' if summary['dataset_info']['is_demo'] else 'badge-upload'}">{dataset_badge}</span>
        </div>
    </div>

    <div class="header-meta">
        <div><strong>Dataset:</strong> {summary['dataset_info']['name']}</div>
        <div><strong>Generated:</strong> {summary['dataset_info']['created_at'][:19]} UTC</div>
        <div><strong>Platforms:</strong> {summary['dataset_info']['platform_summary']}</div>
    </div>

    <div class="kpi-grid">
        <div class="kpi-card">
            <div class="kpi-value">{summary['total_repositories']}</div>
            <div class="kpi-label">Repositories Analyzed</div>
        </div>
        <div class="kpi-card">
            <div class="kpi-value">{summary['total_ci_runs']}</div>
            <div class="kpi-label">Total CI Pipeline Runs</div>
        </div>
        <div class="kpi-card">
            <div class="kpi-value">{summary['flaky_tests_detected']}</div>
            <div class="kpi-label">Flaky Tests Identified</div>
        </div>
        <div class="kpi-card">
            <div class="kpi-value">{summary['build_success_rate']}%</div>
            <div class="kpi-label">Build Success Rate</div>
        </div>
        <div class="kpi-card">
            <div class="kpi-value">{summary['flaky_failure_rate']}%</div>
            <div class="kpi-label">Flaky Failure Rate</div>
        </div>
        <div class="kpi-card">
            <div class="kpi-value">{summary['average_mttr_display']}</div>
            <div class="kpi-label">Estimated MTTR</div>
        </div>
        <div class="kpi-card">
            <div class="kpi-value">{summary['total_failed_builds']}</div>
            <div class="kpi-label">Failed Build Runs</div>
        </div>
        <div class="kpi-card">
            <div class="kpi-value">{summary['total_test_executions']}</div>
            <div class="kpi-label">Individual Test Executions</div>
        </div>
    </div>

    <h2>Identified Non-Deterministic (Flaky) Tests</h2>
    <table>
        <thead>
            <tr>
                <th>Test Identifier</th>
                <th>Repository</th>
                <th>Platform</th>
                <th>Executions</th>
                <th>Pass / Fail</th>
                <th>Flakiness Score</th>
                <th>Probable Cause</th>
                <th>Confidence</th>
            </tr>
        </thead>
        <tbody>
            {flaky_rows_html if flaky_rows_html else "<tr><td colspan='8'>No flaky tests detected.</td></tr>"}
        </tbody>
    </table>

    <h2>Evidence-Based Mitigation Guidance</h2>
    {recs_html}

    <footer style="margin-top: 40px; padding-top: 16px; border-top: 1px solid #e2e8f0; font-size: 11px; color: #94a3b8;">
        Academic Prototype &bull; Domain: Software Modelling and DevOps Engineering &bull; Clean Architecture
    </footer>
</body>
</html>
"""
        return html
