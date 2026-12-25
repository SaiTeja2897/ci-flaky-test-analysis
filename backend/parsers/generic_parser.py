"""
Generic Structured Data Parser for CSV, JSON, and Tabular CI Logs.
Handles flexible column names, normalization of status codes, and type coercions.
"""
import io
import csv
import json
from typing import List, Dict, Any
from .base_parser import BaseCIParser

class GenericDataParser(BaseCIParser):
    """Parses CSV, JSON, and structured delimited CI test datasets."""

    def can_parse(self, filename: str, content: str) -> bool:
        lower = filename.lower()
        if lower.endswith(".csv") or lower.endswith(".json") or lower.endswith(".tsv"):
            return True
        stripped = content.strip()
        if stripped.startswith("[") or stripped.startswith("{"):
            return True
        if "," in stripped.splitlines()[0] or "\t" in stripped.splitlines()[0]:
            return True
        return False

    def parse(self, content: str, default_repo: str = "Unknown/Repository") -> List[Dict[str, Any]]:
        stripped = content.strip()
        if stripped.startswith("[") or (stripped.startswith("{") and "executions" in stripped):
            return self._parse_json(stripped, default_repo)
        return self._parse_csv(stripped, default_repo)

    def _parse_json(self, content: str, default_repo: str) -> List[Dict[str, Any]]:
        data = json.loads(content)
        if isinstance(data, dict):
            # check for common wrapper keys
            for key in ["records", "executions", "tests", "data", "results"]:
                if key in data and isinstance(data[key], list):
                    data = data[key]
                    break
            if isinstance(data, dict):
                data = [data]

        records = []
        for item in data:
            records.append(self._standardize_dict(item, default_repo))
        return records

    def _parse_csv(self, content: str, default_repo: str) -> List[Dict[str, Any]]:
        # Sniff delimiter
        first_line = content.splitlines()[0] if content.splitlines() else ""
        delimiter = "\t" if "\t" in first_line and "," not in first_line else ","
        
        reader = csv.DictReader(io.StringIO(content), delimiter=delimiter)
        records = []
        for row in reader:
            records.append(self._standardize_dict(row, default_repo))
        return records

    def _standardize_dict(self, row: Dict[str, Any], default_repo: str) -> Dict[str, Any]:
        # Normalize keys (lowercase, strip whitespace)
        norm_keys = {k.strip().lower(): v for k, v in row.items() if k is not None}

        # Repository resolution
        repo = norm_keys.get("repository") or norm_keys.get("repo") or norm_keys.get("project") or default_repo
        
        # Platform resolution
        platform = norm_keys.get("platform") or norm_keys.get("ci_platform") or norm_keys.get("provider") or "github_actions"
        platform = platform.lower().strip()
        if "gitlab" in platform:
            platform = "gitlab_ci"
        elif "github" in platform or "actions" in platform or "gha" in platform:
            platform = "github_actions"
        else:
            platform = "github_actions"

        # Workflow
        workflow = norm_keys.get("workflow") or norm_keys.get("pipeline") or norm_keys.get("file") or "ci-workflow.yml"

        # Run ID
        run_id = norm_keys.get("run_id") or norm_keys.get("build_id") or norm_keys.get("execution_id") or norm_keys.get("id") or "RUN-001"

        # Test name
        test_name = norm_keys.get("test_name") or norm_keys.get("test") or norm_keys.get("name") or norm_keys.get("test_case") or "unknown_test"

        # Status
        raw_status = str(norm_keys.get("status") or norm_keys.get("outcome") or norm_keys.get("result") or "").upper().strip()
        if raw_status in ("PASS", "PASSED", "SUCCESS", "SUCCESSFUL", "OK", "TRUE", "0"):
            status = "PASS"
        elif raw_status in ("FAIL", "FAILED", "FAILURE", "ERROR", "ERR", "FALSE", "1"):
            status = "FAIL"
        else:
            status = "FAIL"  # Treat indeterminate non-pass as failure for safety

        # Timestamp
        timestamp = norm_keys.get("timestamp") or norm_keys.get("date") or norm_keys.get("created_at") or norm_keys.get("time") or ""

        # Duration
        try:
            duration = float(norm_keys.get("duration") or norm_keys.get("time_taken") or norm_keys.get("elapsed") or 0.0)
        except (ValueError, TypeError):
            duration = 0.0

        # Error message
        error_msg = norm_keys.get("error_message") or norm_keys.get("error") or norm_keys.get("message") or norm_keys.get("failure_message") or norm_keys.get("traceback") or ""

        # Commit & Branch
        commit = norm_keys.get("commit_sha") or norm_keys.get("commit") or norm_keys.get("sha") or ""
        branch = norm_keys.get("branch") or norm_keys.get("ref") or norm_keys.get("git_branch") or "main"
        job_name = norm_keys.get("job_name") or norm_keys.get("job") or norm_keys.get("stage") or "test"

        # Retry count
        try:
            retry_count = int(norm_keys.get("retry_count") or norm_keys.get("retries") or 0)
        except (ValueError, TypeError):
            retry_count = 0

        # Deployment status
        deployment_status = str(norm_keys.get("deployment_status") or norm_keys.get("deploy_status") or "none").lower().strip()

        return {
            "repository": str(repo).strip(),
            "platform": str(platform).strip(),
            "workflow": str(workflow).strip(),
            "run_id": str(run_id).strip(),
            "test_name": str(test_name).strip(),
            "status": status,
            "timestamp": str(timestamp).strip(),
            "duration": duration,
            "error_message": str(error_msg).strip(),
            "commit_sha": str(commit).strip(),
            "branch": str(branch).strip(),
            "job_name": str(job_name).strip(),
            "retry_count": retry_count,
            "deployment_status": deployment_status
        }
