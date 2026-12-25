# CI Flaky Test Analysis & Pipeline Stability Dashboard
### An Empirical Investigation of Non-Deterministic Test Failures and Their Impact on CI Pipeline Stability

**Domain:** Software Modelling & DevOps Engineering  
**Academic Prototype Version:** 1.0.0 (Pilot / Research Prototype)

---

## 1. Project Overview & Academic Implementation Plan

### 1.1 Academic Abstract
In modern Continuous Integration and Continuous Delivery (CI/CD) pipelines, non-deterministic (flaky) test failures pose a severe threat to developer velocity, automated testing fidelity, and release confidence. Flaky tests intermittently pass and fail on identical source code revisions without changes to underlying application logic. 

This project provides an empirical investigation platform designed to systematically ingest CI execution logs from platforms such as **GitHub Actions** and **GitLab CI**, parse and normalize heterogeneous pipeline logs, identify flaky test behaviors through execution-sequence analysis, classify probable failure root causes using rule-based pattern heuristics, and quantify the downstream impact on CI pipeline stability (build success rate, flaky failure rate, and Mean Time To Recovery - MTTR).

> **Academic Notice & Dataset Integrity**:  
> In accordance with empirical software engineering standards, this system distinguishes between:
> 1. **Demo / Pilot Synthetic Datasets** (clearly flagged with `DATA SOURCE: DEMO`)
> 2. **Real User-Uploaded Datasets & CI Logs** (flagged with `DATA SOURCE: UPLOADED DATA`)
> 3. **Derived Analytical Findings**  
> While the methodology is architected to scale across a 30-repository empirical study (2023–2025 CI logs across GitHub Actions and GitLab CI), the default bundled pilot dataset is clearly identified as a realistic benchmark rather than fabricated research claims.

---

## 2. Problem Statement

Automated testing in CI pipelines operates under the assumption that tests are deterministic: a pass signifies correctness, and a failure indicates a defect in software under test or deployment configuration. Flaky tests violate this axiom. 

Consequences include:
* **Erosion of Trust in CI Signals**: Developers re-run builds repeatedly ("retry syndrome") until tests pass arbitrarily.
* **Wasted Compute and Financial Costs**: Prolonged runner time and queue congestion across cloud build infrastructure.
* **Masked Real Regressions**: Real bugs slip into production because developers dismiss failures as "just another flaky test".
* **Inflated MTTR**: Diagnosing transient failures incurs high engineering overhead.

---

## 3. Research Objectives

1. **Prevalence Measurement**: Quantify flakiness rates across diverse test suites, repositories, and CI workflows.
2. **Root-Cause Identification**: Categorize probable failure mechanisms (Concurrency, Network, Timing/Async Wait, Environment, Order Dependency, Randomness, Resource/Infrastructure) through evidence-based log pattern extraction.
3. **CI Pipeline Stability Analysis**: Quantify how intermittent test failures degrade build success rates, increase failure rates, and correlate with pipeline retry behaviors.
4. **MTTR Estimation**: Characterize the time duration from failure detection to subsequent successful recovery runs with explicit mathematical assumptions.
5. **Actionable Recommendations**: Generate context-aware mitigation guidance linked directly to detected failure evidence.

---

## 4. System Architecture & Data Flow

```text
┌────────────────────────────────────────────────────────────────────────┐
│                        DATA COLLECTION LAYER                           │
│   GitHub Actions (raw logs/JSON)   │   GitLab CI (raw logs/JSON/CSV)   │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│                        PARSING & NORMALIZATION                         │
│   • BaseParser                     • GitHubActionsParser               │
│   • GitLabCIParser                 • GenericDelimitedParser            │
│   Output: Normalized Schema (repo, platform, workflow, run_id, etc.)   │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│                       PREPROCESSING PIPELINE                           │
│   Validation ➔ Missing Value Imputation ➔ Duplicate Pruning ➔         │
│   Timestamp ISO-8601 Normalization ➔ Execution Sorting                 │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│                      ANALYTICAL ENGINE PIPELINE                        │
│                                                                        │
│   1. Flaky Test Detection                                              │
│      Outcome Sequence Tracking (PASS/FAIL transitions)                 │
│      Flakiness Score Calculation & State Machine (Flaky vs Stable)     │
│                                                                        │
│   2. Root Cause Classifier                                             │
│      Keyword & Regex Evidence Extraction                               │
│      Confidence Scoring (High, Medium, Low, Unknown)                   │
│                                                                        │
│   3. CI Stability & Impact Metrics                                     │
│      Success Rate, Failure Rate, Flakiness Prevalence, MTTR            │
│                                                                        │
│   4. Recommendations Engine                                            │
│      Rule-based actionable mitigations based on matched evidence        │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│                    STORAGE & REST API LAYER (FastAPI)                  │
│   • SQLite Storage (Runs, Executions, Root Causes, Datasets)           │
│   • REST Endpoints: /api/dashboard, /api/flaky-tests, /api/export      │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│                     PRESENTATION LAYER (Frontend)                      │
│   • Dark Matte DevOps UI (Responsive, Accessible WCAG 2.1)             │
│   • Interactive Chart.js Visualizations (Time-series, distributions)   │
│   • Data Source Badge (DEMO vs REAL UPLOAD)                            │
│   • Detailed Test Drill-Down, Repository Comparison, Platform Insights │
└────────────────────────────────────────────────────────────────────────┘
```

---

## 5. Technology Stack

* **Backend Engine**: Python 3.11+ / Python 3.14 compatible, FastAPI 0.115+, Uvicorn ASGI server.
* **Data Processing**: Pandas, NumPy, Python Standard Library (re, datetime, math).
* **Database**: SQLite3 embedded relational database for zero-dependency, atomic, and rapid local setup.
* **Frontend**: HTML5, Modern Responsive CSS3 (Custom Dark DevOps Theme with CSS Custom Properties), Vanilla ES6+ JavaScript, Chart.js for data visualization.
* **Testing & Quality**: Pytest with automated unit and integration suites.

---

## 6. Data Schema

The system ingests and standardizes CI records into the following normalized schema:

| Field Name | Type | Requirement | Description |
| :--- | :--- | :--- | :--- |
| `repository` | String | Required | Repository identifier (e.g., `owner/repo`) |
| `platform` | String | Required | CI provider (`github_actions` or `gitlab_ci`) |
| `workflow` | String | Required | Workflow / pipeline file name or identifier |
| `run_id` | String | Required | Unique execution or build identifier |
| `test_name` | String | Required | Fully qualified test class or method name |
| `status` | String | Required | Standardized test outcome: `PASS` or `FAIL` |
| `timestamp` | String / ISO | Required | ISO-8601 UTC timestamp of execution |
| `duration` | Float | Optional | Execution duration in seconds |
| `error_message`| String | Optional | Error trace, assert failure message, or stderr |
| `commit_sha` | String | Optional | Commit hash triggering the pipeline |
| `branch` | String | Optional | Branch name (e.g., `main`, `develop`, `feat/x`) |
| `job_name` | String | Optional | Specific stage/job name inside the pipeline |
| `retry_count` | Integer | Optional | Number of retries executed for the test |
| `deployment_status` | String | Optional | Deployment status (`success`, `failed`, or `none`) |

---

## 7. Flaky Test Detection Methodology

A test is defined as **non-deterministic (flaky)** if its execution outcomes vary when evaluated under comparable conditions.

### Outcome Sequence & Transition Evaluation
For each unique `(repository, test_name)` pair, test execution records are sorted chronologically by timestamp.
* An execution sequence is formed: $S = [s_1, s_2, \dots, s_n]$ where $s_i \in \{\text{PASS}, \text{FAIL}\}$.
* A **transition (flip)** occurs whenever $s_i \neq s_{i+1}$ (e.g., `PASS` $\rightarrow$ `FAIL` or `FAIL` $\rightarrow$ `PASS`).
* Number of transitions:
  $$T = \sum_{i=1}^{n-1} \mathbb{I}(s_i \neq s_{i+1})$$

### Distinguishing Flaky Failures vs. Stable Failures
* **Stable Failure (Deterministic Regression)**: $S = [\text{FAIL}, \text{FAIL}, \text{FAIL}, \text{FAIL}]$. The test consistently fails.
* **Flaky Behavior (Non-Deterministic)**: $S = [\text{PASS}, \text{FAIL}, \text{PASS}, \text{PASS}, \text{FAIL}]$. The test flip-flops between pass and fail.

### Flakiness Metrics
* **Pass Count ($N_{\text{pass}}$)** and **Failure Count ($N_{\text{fail}}$)**
* **Failure Rate**:
  $$\text{Failure Rate} = \frac{N_{\text{fail}}}{N_{\text{total}}}$$
* **Flakiness Metric**:
  $$\text{Flakiness Score} = \min\left(1.0, \, \frac{T}{N_{\text{total}} - 1} \times \left(1 - |0.5 - \text{Failure Rate}|\right) \times 2\right)$$
* **Configurable Detection Parameters**:
  * Minimum Executions: Default $\ge 3$
  * Minimum Failures: Default $\ge 1$
  * Minimum Passes: Default $\ge 1$
  * Minimum Transitions ($T$): Default $\ge 1$

---

## 8. Root-Cause Classification Heuristics

Failure traces and error messages are classified across 8 categories using pattern heuristics and confidence scoring:

1. **Concurrency**: Race conditions, thread deadlocks, locks, mutex contention, concurrent modifications.
2. **Network**: Socket timeouts, connection refused/reset, DNS resolution failures, HTTP 5xx responses.
3. **Timing / Async Wait**: Async promise timeouts, sleep delays, element readiness conditions, wait timeouts.
4. **Environment**: Missing environment variables, missing dependency binaries, OS/platform incompatibilities.
5. **Order Dependency**: Shared mutable state, static cache pollution, database teardown ordering anomalies.
6. **Randomness**: Unseeded pseudo-random generators, randomized test data generation, non-deterministic UUID assertions.
7. **Resource / Infrastructure**: Out of memory (OOM), disk full, runner connection terminated, quota exhaustion.
8. **Unknown**: Errors without recognized pattern signatures; explicitly marked as Unknown (no false certainty).

---

## 9. CI Stability & Impact Metrics

* **Build Success Rate**:
  $$\text{Success Rate} = \frac{N_{\text{successful builds}}}{N_{\text{total builds}}} \times 100\%$$
* **Build Failure Rate**:
  $$\text{Failure Rate} = \frac{N_{\text{failed builds}}}{N_{\text{total builds}}} \times 100\%$$
* **Flaky Failure Rate**: Percentage of all failed builds whose failure was caused by tests identified as flaky.
* **Mean Time To Recovery (MTTR)**:
  * For each repository workflow, when a build fails at timestamp $t_{\text{fail}}$, the recovery time is measured as:
    $$\Delta t = t_{\text{next pass}} - t_{\text{fail}}$$
  * MTTR is the arithmetic mean of valid $(\Delta t)$ recovery intervals:
    $$\text{MTTR} = \frac{1}{K} \sum_{k=1}^K \Delta t_k$$
  * *Assumption*: If no subsequent passing run is observed for a failure within the dataset horizon, that failure is excluded from recovery calculations to prevent fabrication. If timestamps are absent, MTTR displays: `MTTR unavailable for this dataset`.
* **Deployment Frequency**: Count of successful deployment events per calendar week/month. If deployment data is absent, displayed as `Not available in uploaded dataset`.

---

## 10. How to Run Locally

### Prerequisites
* Python 3.11, 3.12, 3.13, or 3.14
* Web browser (Chrome, Edge, Firefox, Safari)

### Quick Start Commands
```powershell
# 1. Navigate to the project root directory
cd C:\Users\Teja\.gemini\antigravity\scratch\ci-flaky-test-analysis

# 2. (Optional) Create & activate a virtual environment
python -m venv venv
.\venv\Scripts\Activate.ps1

# 3. Install required dependencies
pip install -r requirements.txt

# 4. Start the FastAPI backend server
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```

### Accessing the System
* **Web Dashboard**: Open [http://127.0.0.1:8000](http://127.0.0.1:8000) in your browser.
* **Interactive API Documentation (Swagger)**: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
* **ReDoc Documentation**: [http://127.0.0.1:8000/redoc](http://127.0.0.1:8000/redoc)

---

## 11. Guided Demonstration Workflow

1. **Launch Dashboard**: Open `http://127.0.0.1:8000`. Observe the header badge: `DATA SOURCE: DEMO DATASET`.
2. **Review High-Level Metrics**: View the KPI cards (Repositories, CI Runs, Test Executions, Flaky Tests, Build Success Rate, MTTR).
3. **Inspect Visualizations**: Examine Flaky vs Stable Failures, Root Cause Breakdown donut chart, and Pipeline Stability time-series.
4. **Explore Flaky Tests View**: Click **Flaky Tests** in the sidebar. Sort by flakiness rate, filter by repository or root cause, and search for specific tests.
5. **Open Test Detail View**: Click on any test (e.g., `test_order_checkout_concurrency`) to view its chronological execution timeline, flip-flop pattern, matched error traces, and confidence metrics.
6. **Investigate Root Causes**: Navigate to **Root Causes**. View empirical evidence patterns, confidence breakdowns, and top affected test lists.
7. **Analyze Pipeline Stability**: Navigate to **Pipeline Stability** to inspect MTTR trends, build success trajectories, and side-by-side platform comparisons between GitHub Actions and GitLab CI.
8. **Consult Recommendations**: Navigate to **Recommendations** to review automated mitigation strategies linked directly to detected evidence.
9. **Upload Custom Dataset / Logs**: Navigate to **Upload Data**. Test uploading custom CSV/JSON records or raw CI log files. Observe validation feedback and dynamic dashboard recalculation (`DATA SOURCE: UPLOADED DATA`).
10. **Export Reports**: Navigate to **Reports & Export** to download the analyzed results in CSV, summary JSON, or clean printable HTML report formats.

---

## 12. Automated Testing Suite

To run the full suite of unit and integration tests:
```powershell
pytest -v tests/
```
The test suite validates:
* Sequence-based flaky test detection algorithms and threshold boundaries.
* Deterministic stable failure distinction from intermittent flaky failure.
* Rule-based root-cause pattern extraction and confidence calculation.
* Preprocessing normalization, duplicate elimination, and timestamp handling.
* REST API endpoints, health checks, data loading, and error handling.

---

## 13. Academic Limitations

1. **Synthetic Pilot Dataset**: Default data is realistic but synthetic to avoid fabricating research findings prior to completing full repository harvest.
2. **Rule-Based Heuristic Boundary**: Root cause classification matches known log patterns; latent or unlogged root causes will be classified as `Unknown`.
3. **MTTR Dependency**: MTTR accuracy depends on continuous CI timestamping and timely subsequent pipeline executions.
4. **Heterogeneous CI Formats**: Raw unstructured CI log outputs vary widely between custom build tools; structured JUnit XML or CI metadata produces the most precise test boundary detection.

---

## 14. Future Research Directions

* Direct API ingestion connectors for GitHub REST/GraphQL API and GitLab CI Pipelines API.
* Expansion of the 30-repository empirical study across diverse programming ecosystems (Go, Rust, TypeScript, Java, Python).
* Machine-learning-assisted classification using semantic embedding of stack traces.
* Automated pull-request bot alerting developers to newly introduced flaky tests before merge.
