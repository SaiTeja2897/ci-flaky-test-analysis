"""
Script to generate realistic synthetic benchmark CI data for the Flaky Test Analysis prototype.
Dataset covers multiple repositories, GitHub Actions and GitLab CI, flaky tests with distinct
root causes, stable failures, stable passes, timestamps, and recovery runs for MTTR calculation.
"""
import csv
import datetime
from pathlib import Path

def generate_demo_dataset():
    output_path = Path(__file__).resolve().parent.parent / "data" / "demo" / "demo_ci_data.csv"
    output_path.parent.mkdir(parents=True, exist_ok=True)

    headers = [
        "repository",
        "platform",
        "workflow",
        "run_id",
        "test_name",
        "status",
        "timestamp",
        "duration",
        "error_message",
        "commit_sha",
        "branch",
        "job_name",
        "retry_count",
        "deployment_status"
    ]

    base_time = datetime.datetime(2024, 3, 1, 9, 0, 0, tzinfo=datetime.timezone.utc)
    rows = []

    # Configs for Repositories
    repos = [
        {"name": "org-core/payment-gateway-service", "platform": "github_actions", "workflow": "ci-pipeline.yml"},
        {"name": "cloud-ops/distributed-scheduler", "platform": "github_actions", "workflow": "test-suite.yml"},
        {"name": "data-infra/stream-pipeline", "platform": "gitlab_ci", "workflow": ".gitlab-ci.yml"},
        {"name": "web-platform/client-sdk", "platform": "github_actions", "workflow": "node-matrix.yml"},
        {"name": "enterprise/auth-service", "platform": "gitlab_ci", "workflow": "pipeline.yml"},
        {"name": "microservices/inventory-api", "platform": "gitlab_ci", "workflow": ".gitlab-ci.yml"}
    ]

    # Test definitions with distinct characteristics
    # Flaky tests (flip-flop patterns)
    flaky_definitions = [
        {
            "repo_idx": 0,
            "test_name": "tests.billing.test_order_checkout_concurrency",
            "pattern": ["PASS", "FAIL", "PASS", "PASS", "FAIL", "PASS", "PASS", "FAIL", "PASS", "PASS"],
            "err": "Deadlock detected: thread 14 acquiring mutex on lock_table; race condition in account balance concurrent update",
            "duration_pass": 1.45, "duration_fail": 3.82,
            "job": "unit-tests"
        },
        {
            "repo_idx": 0,
            "test_name": "tests.integration.test_external_payment_gateway_sync",
            "pattern": ["PASS", "PASS", "FAIL", "PASS", "FAIL", "PASS", "PASS", "PASS", "FAIL", "PASS"],
            "err": "HTTP 504 Gateway Timeout: connection reset by peer after 30000ms socket timeout",
            "duration_pass": 2.10, "duration_fail": 30.15,
            "job": "integration-tests"
        },
        {
            "repo_idx": 1,
            "test_name": "scheduler.tests.test_async_job_heartbeat_dispatch",
            "pattern": ["PASS", "FAIL", "PASS", "FAIL", "PASS", "PASS", "FAIL", "PASS", "PASS", "PASS"],
            "err": "TimeoutError: async event condition not ready after 5000ms sleep; await task timed out",
            "duration_pass": 0.85, "duration_fail": 5.12,
            "job": "scheduler-tests"
        },
        {
            "repo_idx": 1,
            "test_name": "scheduler.tests.test_randomized_priority_queue_balancing",
            "pattern": ["PASS", "PASS", "PASS", "FAIL", "PASS", "PASS", "FAIL", "PASS", "PASS", "PASS"],
            "err": "AssertionError: random seed variation produced hash collision; non-deterministic sample distribution",
            "duration_pass": 1.15, "duration_fail": 1.18,
            "job": "scheduler-tests"
        },
        {
            "repo_idx": 2,
            "test_name": "stream.tests.test_stateful_window_cache_teardown",
            "pattern": ["PASS", "FAIL", "PASS", "PASS", "FAIL", "PASS", "PASS", "FAIL", "PASS", "PASS"],
            "err": "StatePollutionError: order dependency detected, static cache was not cleared from preceding test suite execution",
            "duration_pass": 3.20, "duration_fail": 3.45,
            "job": "stream-unit"
        },
        {
            "repo_idx": 2,
            "test_name": "stream.tests.test_high_throughput_memory_buffer",
            "pattern": ["PASS", "PASS", "FAIL", "PASS", "PASS", "FAIL", "PASS", "PASS", "PASS", "FAIL"],
            "err": "ResourceExhausted: Out of memory (OOM killed), runner memory quota exceeded on batch buffer allocation",
            "duration_pass": 4.10, "duration_fail": 6.80,
            "job": "stream-stress"
        },
        {
            "repo_idx": 3,
            "test_name": "sdk.tests.test_cross_platform_path_resolver",
            "pattern": ["PASS", "FAIL", "PASS", "FAIL", "PASS", "PASS", "FAIL", "PASS", "PASS", "PASS"],
            "err": "EnvironmentError: missing required environment variable CI_ENV_TARGET or OS platform architecture mismatch",
            "duration_pass": 0.32, "duration_fail": 0.28,
            "job": "matrix-node-20"
        },
        {
            "repo_idx": 4,
            "test_name": "auth.tests.test_token_revocation_event_stream",
            "pattern": ["PASS", "PASS", "FAIL", "PASS", "PASS", "FAIL", "PASS", "PASS", "FAIL", "PASS"],
            "err": "Unexpected non-zero return code 137 in test worker subprocess execution",
            "duration_pass": 1.80, "duration_fail": 2.25,
            "job": "auth-integration"
        },
        {
            "repo_idx": 5,
            "test_name": "inventory.tests.test_warehouse_sku_reservation_lock",
            "pattern": ["PASS", "FAIL", "PASS", "PASS", "FAIL", "PASS", "PASS", "FAIL", "PASS", "PASS"],
            "err": "LockWaitTimeout: failed to acquire redis lock on inventory_sku_492 within 2000ms concurrent transaction",
            "duration_pass": 0.95, "duration_fail": 2.10,
            "job": "inventory-tests"
        }
    ]

    # Stable failing tests (deterministic bugs)
    stable_failing_definitions = [
        {
            "repo_idx": 0,
            "test_name": "tests.billing.test_deprecated_v1_xml_export",
            "err": "AssertionError: Expected HTTP 200 OK but received 410 Gone; schema migration removed XML support",
            "duration": 0.22,
            "job": "unit-tests"
        },
        {
            "repo_idx": 4,
            "test_name": "auth.tests.test_legacy_sha1_credential_derivation",
            "err": "SecurityPolicyViolation: SHA1 hashing algorithm disabled in security context",
            "duration": 0.15,
            "job": "auth-unit"
        }
    ]

    # Stable passing tests (deterministic passes)
    stable_passing_definitions = [
        {"repo_idx": 0, "test_name": "tests.billing.test_invoice_pdf_generator", "duration": 0.85, "job": "unit-tests"},
        {"repo_idx": 0, "test_name": "tests.billing.test_currency_conversion_rates", "duration": 0.35, "job": "unit-tests"},
        {"repo_idx": 1, "test_name": "scheduler.tests.test_cron_expression_parser", "duration": 0.12, "job": "scheduler-tests"},
        {"repo_idx": 1, "test_name": "scheduler.tests.test_worker_pool_lifecycle", "duration": 0.45, "job": "scheduler-tests"},
        {"repo_idx": 2, "test_name": "stream.tests.test_kafka_offset_commit", "duration": 1.05, "job": "stream-unit"},
        {"repo_idx": 2, "test_name": "stream.tests.test_json_schema_validator", "duration": 0.28, "job": "stream-unit"},
        {"repo_idx": 3, "test_name": "sdk.tests.test_url_query_encoder", "duration": 0.08, "job": "matrix-node-20"},
        {"repo_idx": 3, "test_name": "sdk.tests.test_jwt_decoder_signature", "duration": 0.14, "job": "matrix-node-20"},
        {"repo_idx": 4, "test_name": "auth.tests.test_rbac_role_permission_check", "duration": 0.40, "job": "auth-unit"},
        {"repo_idx": 4, "test_name": "auth.tests.test_oauth2_pkce_validation", "duration": 0.52, "job": "auth-unit"},
        {"repo_idx": 5, "test_name": "inventory.tests.test_catalog_pagination", "duration": 0.31, "job": "inventory-tests"},
        {"repo_idx": 5, "test_name": "inventory.tests.test_supplier_webhook_payload", "duration": 0.42, "job": "inventory-tests"}
    ]

    branches = ["main", "main", "develop", "main", "feature/fast-sync", "main", "develop", "main", "hotfix/patch-3", "main"]
    commits = [
        "c8f12a3b", "7e49d10f", "9b23f81e", "11a45d0c", "4e789b21",
        "fa56b7cd", "6d123e45", "8c991f23", "2b47e890", "0f34d781"
    ]

    # Generate 10 CI runs per repository (60 runs total)
    for run_seq in range(10):
        # Time progression: ~8 hours between consecutive runs across the two weeks
        run_time = base_time + datetime.timedelta(days=run_seq * 1.3, hours=run_seq * 0.7)
        commit = commits[run_seq % len(commits)]
        branch = branches[run_seq % len(branches)]

        for repo_idx, repo_info in enumerate(repos):
            run_id = f"RUN-{repo_info['platform'][:3].upper()}-{repo_idx+1:02d}-{run_seq+1:03d}"
            # Slightly staggered timestamp per repo
            run_timestamp = (run_time + datetime.timedelta(minutes=repo_idx * 15)).isoformat()

            # Track if run has failed tests for deployment status
            run_had_failure = False

            # Add stable passing tests for this repo
            for pass_def in [p for p in stable_passing_definitions if p["repo_idx"] == repo_idx]:
                rows.append([
                    repo_info["name"],
                    repo_info["platform"],
                    repo_info["workflow"],
                    run_id,
                    pass_def["test_name"],
                    "PASS",
                    run_timestamp,
                    f"{pass_def['duration']:.2f}",
                    "",
                    commit,
                    branch,
                    pass_def["job"],
                    0,
                    "none"
                ])

            # Add flaky tests for this repo
            for flaky_def in [f for f in flaky_definitions if f["repo_idx"] == repo_idx]:
                outcome = flaky_def["pattern"][run_seq % len(flaky_def["pattern"])]
                if outcome == "FAIL":
                    run_had_failure = True
                    duration = flaky_def["duration_fail"]
                    err_msg = flaky_def["err"]
                    retry_cnt = 1 if run_seq % 2 == 0 else 2
                else:
                    duration = flaky_def["duration_pass"]
                    err_msg = ""
                    retry_cnt = 0

                rows.append([
                    repo_info["name"],
                    repo_info["platform"],
                    repo_info["workflow"],
                    run_id,
                    flaky_def["test_name"],
                    outcome,
                    run_timestamp,
                    f"{duration:.2f}",
                    err_msg,
                    commit,
                    branch,
                    flaky_def["job"],
                    retry_cnt,
                    "none"
                ])

            # Add stable failing tests for this repo
            for fail_def in [s for s in stable_failing_definitions if s["repo_idx"] == repo_idx]:
                run_had_failure = True
                rows.append([
                    repo_info["name"],
                    repo_info["platform"],
                    repo_info["workflow"],
                    run_id,
                    fail_def["test_name"],
                    "FAIL",
                    run_timestamp,
                    f"{fail_def['duration']:.2f}",
                    fail_def["err"],
                    commit,
                    branch,
                    fail_def["job"],
                    1,
                    "none"
                ])

            # If this is the main branch and no failure occurred, mark deployment_status as success
            deploy_status = "success" if (branch == "main" and not run_had_failure) else ("failed" if branch == "main" else "none")
            # Update rows for this run with realistic deployment status
            for r in rows[-len(stable_passing_definitions):]:
                if r[3] == run_id:
                    r[13] = deploy_status

    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        writer.writerows(rows)

    print(f"Successfully generated {len(rows)} records in {output_path}")

if __name__ == "__main__":
    generate_demo_dataset()
