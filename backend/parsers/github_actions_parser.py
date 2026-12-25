"""
Parser for GitHub Actions raw build and test console logs.
Recognizes common test runners (pytest, jest/mocha, go test, unittest) within GHA workflows.
"""
import re
import datetime
from typing import List, Dict, Any
from .base_parser import BaseCIParser

class GitHubActionsParser(BaseCIParser):
    """Parses raw text logs output by GitHub Actions runners."""

    def can_parse(self, filename: str, content: str) -> bool:
        lower_fn = filename.lower()
        if "github" in lower_fn or "gha" in lower_fn or "actions" in lower_fn:
            return True
        if "##[group]" in content or "GITHUB_RUN_ID" in content or "github/workflow" in content:
            return True
        # Check for typical GHA timestamped logs like 2024-03-01T12:34:56.1234567Z
        if re.search(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d+Z", content, re.MULTILINE):
            return True
        return False

    def parse(self, content: str, default_repo: str = "Unknown/Repository") -> List[Dict[str, Any]]:
        records = []
        lines = content.splitlines()
        
        current_run_id = "GHA-RUN-LOG"
        current_workflow = "ci.yml"
        current_commit = "unknown"
        current_branch = "main"

        # Check header lines for environment variables
        for line in lines[:60]:
            run_match = re.search(r"GITHUB_RUN_ID[=:\s]+(\d+)", line)
            if run_match:
                current_run_id = f"GHA-{run_match.group(1)}"
            wf_match = re.search(r"GITHUB_WORKFLOW[=:\s]+([\w\.\-]+)", line)
            if wf_match:
                current_workflow = wf_match.group(1)
            sha_match = re.search(r"GITHUB_SHA[=:\s]+([a-f0-9]{7,40})", line)
            if sha_match:
                current_commit = sha_match.group(1)[:8]
            br_match = re.search(r"GITHUB_REF_NAME[=:\s]+([\w\.\/\-]+)", line)
            if br_match:
                current_branch = br_match.group(1)

        # Regex patterns for test runner outputs
        # Pattern 1: pytest: 2024-03-01T... test_foo.py::test_bar PASSED or FAILED
        pytest_re = re.compile(
            r"^(?:(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.?\d*Z?)\s+)?.*?(tests?/[\w\.\/]+::\w+)\s+(PASSED|FAILED|ERROR)",
            re.IGNORECASE
        )
        # Pattern 2: Go test: --- PASS: TestName (0.04s) or --- FAIL: TestName (1.20s)
        gotest_re = re.compile(
            r"^(?:(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.?\d*Z?)\s+)?.*?---\s+(PASS|FAIL):\s+(\w+)\s+\(([0-9\.]+)s\)",
            re.IGNORECASE
        )
        # Pattern 3: Generic: [PASS|FAIL]: test_something (took 1.2s)
        generic_test_re = re.compile(
            r"^(?:(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.?\d*Z?)\s+)?.*?(?:\[(PASS|FAIL)\]|(PASSED|FAILED))\s*[:\-]?\s*([a-zA-Z0-9_\.\:\-]+)",
            re.IGNORECASE
        )

        now_str = datetime.datetime.now(datetime.timezone.utc).isoformat()
        current_error_accum = []
        last_test = None

        for line in lines:
            # Check for error trace accumulation
            if "Traceback (most recent call last):" in line or "FAILURES" in line or "AssertionError" in line or "Error:" in line:
                current_error_accum.append(line.strip())
            elif current_error_accum and len(current_error_accum) < 8 and (line.startswith(" ") or "error" in line.lower() or "exception" in line.lower()):
                current_error_accum.append(line.strip())

            # Pytest matching
            m1 = pytest_re.search(line)
            if m1:
                ts = m1.group(1) or now_str
                test_name = m1.group(2)
                raw_st = m1.group(3).upper()
                st = "PASS" if raw_st == "PASSED" else "FAIL"
                err = " ".join(current_error_accum[-4:]) if (st == "FAIL" and current_error_accum) else ""
                records.append({
                    "repository": default_repo,
                    "platform": "github_actions",
                    "workflow": current_workflow,
                    "run_id": current_run_id,
                    "test_name": test_name,
                    "status": st,
                    "timestamp": ts,
                    "duration": 1.0,
                    "error_message": err,
                    "commit_sha": current_commit,
                    "branch": current_branch,
                    "job_name": "build-and-test",
                    "retry_count": 0,
                    "deployment_status": "none"
                })
                continue

            # Go test matching
            m2 = gotest_re.search(line)
            if m2:
                ts = m2.group(1) or now_str
                raw_st = m2.group(2).upper()
                test_name = m2.group(3)
                duration = float(m2.group(4))
                st = "PASS" if raw_st == "PASS" else "FAIL"
                err = " ".join(current_error_accum[-4:]) if (st == "FAIL" and current_error_accum) else ""
                records.append({
                    "repository": default_repo,
                    "platform": "github_actions",
                    "workflow": current_workflow,
                    "run_id": current_run_id,
                    "test_name": test_name,
                    "status": st,
                    "timestamp": ts,
                    "duration": duration,
                    "error_message": err,
                    "commit_sha": current_commit,
                    "branch": current_branch,
                    "job_name": "build-and-test",
                    "retry_count": 0,
                    "deployment_status": "none"
                })
                continue

            # Generic matching
            m3 = generic_test_re.search(line)
            if m3:
                ts = m3.group(1) or now_str
                raw_st = (m3.group(2) or m3.group(3)).upper()
                test_name = m3.group(4)
                st = "PASS" if "PASS" in raw_st else "FAIL"
                err = " ".join(current_error_accum[-4:]) if (st == "FAIL" and current_error_accum) else ""
                records.append({
                    "repository": default_repo,
                    "platform": "github_actions",
                    "workflow": current_workflow,
                    "run_id": current_run_id,
                    "test_name": test_name,
                    "status": st,
                    "timestamp": ts,
                    "duration": 1.0,
                    "error_message": err,
                    "commit_sha": current_commit,
                    "branch": current_branch,
                    "job_name": "build-and-test",
                    "retry_count": 0,
                    "deployment_status": "none"
                })
                continue

        return records
