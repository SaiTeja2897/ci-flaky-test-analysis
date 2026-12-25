"""
Parser for GitLab CI raw pipeline job logs.
Extracts test executions, pipeline identifiers, and status outcomes.
"""
import re
import datetime
from typing import List, Dict, Any
from .base_parser import BaseCIParser

class GitLabCIParser(BaseCIParser):
    """Parses raw text logs output by GitLab CI runners."""

    def can_parse(self, filename: str, content: str) -> bool:
        lower_fn = filename.lower()
        if "gitlab" in lower_fn or "gitlab-ci" in lower_fn:
            return True
        if "Running with gitlab-runner" in content or "CI_PIPELINE_ID" in content or "section_start:" in content:
            return True
        return False

    def parse(self, content: str, default_repo: str = "Unknown/GitLabRepo") -> List[Dict[str, Any]]:
        records = []
        # Strip common ANSI color codes
        clean_content = re.sub(r"\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])", "", content)
        lines = clean_content.splitlines()

        pipeline_id = "GL-PIPE-001"
        job_name = "test"
        commit = "unknown"
        branch = "main"

        for line in lines[:80]:
            p_match = re.search(r"CI_PIPELINE_ID[=:\s]+(\d+)", line)
            if p_match:
                pipeline_id = f"GL-PIPE-{p_match.group(1)}"
            j_match = re.search(r"CI_JOB_NAME[=:\s]+([\w\.\-]+)", line)
            if j_match:
                job_name = j_match.group(1)
            c_match = re.search(r"CI_COMMIT_SHORT_SHA[=:\s]+([a-f0-9]+)", line)
            if c_match:
                commit = c_match.group(1)
            b_match = re.search(r"CI_COMMIT_REF_NAME[=:\s]+([\w\.\/\-]+)", line)
            if b_match:
                branch = b_match.group(1)

        now_str = datetime.datetime.now(datetime.timezone.utc).isoformat()
        test_pattern = re.compile(
            r"^(?:(\d{4}-\d{2}-\d{2}[T\s]\d{2}:\d{2}:\d{2}\S*)\s+)?.*?(?:TEST|RUN|OK|FAIL)?\s*([a-zA-Z0-9_\.\:\-\/]+)\s*\.{3,}\s*(PASSED|FAILED|OK|FAIL)",
            re.IGNORECASE
        )
        pytest_pattern = re.compile(
            r"^(tests?/[\w\.\/]+::\w+)\s+(PASSED|FAILED|ERROR)",
            re.IGNORECASE
        )

        current_err = ""
        for line in lines:
            if "FAIL" in line or "Error:" in line or "AssertionError" in line:
                current_err = line.strip()

            m1 = test_pattern.search(line)
            if m1:
                ts = m1.group(1) or now_str
                test_name = m1.group(2)
                raw_st = m1.group(3).upper()
                st = "PASS" if ("PASS" in raw_st or "OK" in raw_st) else "FAIL"
                records.append({
                    "repository": default_repo,
                    "platform": "gitlab_ci",
                    "workflow": ".gitlab-ci.yml",
                    "run_id": pipeline_id,
                    "test_name": test_name,
                    "status": st,
                    "timestamp": ts,
                    "duration": 1.0,
                    "error_message": current_err if st == "FAIL" else "",
                    "commit_sha": commit,
                    "branch": branch,
                    "job_name": job_name,
                    "retry_count": 0,
                    "deployment_status": "none"
                })
                continue

            m2 = pytest_pattern.search(line)
            if m2:
                test_name = m2.group(1)
                st = "PASS" if "PASS" in m2.group(2).upper() else "FAIL"
                records.append({
                    "repository": default_repo,
                    "platform": "gitlab_ci",
                    "workflow": ".gitlab-ci.yml",
                    "run_id": pipeline_id,
                    "test_name": test_name,
                    "status": st,
                    "timestamp": now_str,
                    "duration": 1.0,
                    "error_message": current_err if st == "FAIL" else "",
                    "commit_sha": commit,
                    "branch": branch,
                    "job_name": job_name,
                    "retry_count": 0,
                    "deployment_status": "none"
                })

        return records
