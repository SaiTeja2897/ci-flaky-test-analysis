/**
 * Main Application Controller for CI Flaky Test Analysis & Stability Dashboard.
 * Coordinates UI state, views, API data loading, filtering, modal dialogs, and file upload.
 */

const App = {
    state: {
        activeView: 'dashboard',
        activeDatasetId: null,
        datasets: [],
        dashboardData: null,
        flakyTests: [],
        rootCausesData: null,
        stabilityData: null,
        repositoriesData: [],
        platformsData: [],
        recommendationsData: [],
        filters: {
            search: '',
            repository: '',
            platform: '',
            root_cause: '',
            sortField: 'flakiness_score',
            sortAsc: false
        }
    },

    async init() {
        this.setupNavigation();
        this.setupEventHandlers();
        this.setupUploadForm();
        await this.loadDatasets();
    },

    // =========================================================================
    // Navigation & Views
    // =========================================================================

    setupNavigation() {
        const navButtons = document.querySelectorAll('.nav-item');
        navButtons.forEach(btn => {
            btn.addEventListener('click', () => {
                const targetView = btn.getAttribute('data-view');
                this.navigateTo(targetView);
            });
        });

        // Mobile sidebar toggle
        const toggleBtn = document.getElementById('sidebarToggle');
        const sidebar = document.getElementById('sidebar');
        if (toggleBtn && sidebar) {
            toggleBtn.addEventListener('click', () => {
                sidebar.classList.toggle('open');
            });
        }
    },

    navigateTo(viewName) {
        this.state.activeView = viewName;

        // Update nav items
        document.querySelectorAll('.nav-item').forEach(btn => {
            if (btn.getAttribute('data-view') === viewName) {
                btn.classList.add('active');
                btn.setAttribute('aria-current', 'page');
            } else {
                btn.classList.remove('active');
                btn.removeAttribute('aria-current');
            }
        });

        // Update view panels
        document.querySelectorAll('.view-panel').forEach(panel => {
            if (panel.id === `view-${viewName}`) {
                panel.classList.add('active');
            } else {
                panel.classList.remove('active');
            }
        });

        // Close sidebar on mobile
        const sidebar = document.getElementById('sidebar');
        if (sidebar) sidebar.classList.remove('open');

        // Refresh data for target view
        this.refreshCurrentView();
    },

    async refreshCurrentView() {
        const view = this.state.activeView;
        try {
            switch (view) {
                case 'dashboard':
                    await this.loadDashboard();
                    break;
                case 'flaky-tests':
                    await this.loadFlakyTests();
                    break;
                case 'root-causes':
                    await this.loadRootCauses();
                    break;
                case 'stability':
                    await this.loadPipelineStability();
                    break;
                case 'repositories':
                    await this.loadRepositoriesAndPlatforms();
                    break;
                case 'recommendations':
                    await this.loadRecommendations();
                    break;
                case 'datasets':
                    await this.renderDatasetsList();
                    break;
                case 'reports':
                    this.updateExportLinks();
                    break;
            }
        } catch (err) {
            this.showAlert(`Error loading ${view}: ${err.message}`, 'error');
        }
    },

    // =========================================================================
    // Dataset Management
    // =========================================================================

    async loadDatasets() {
        try {
            const datasets = await API.getDatasets();
            this.state.datasets = datasets;

            const select = document.getElementById('datasetSelect');
            select.innerHTML = '';

            datasets.forEach(ds => {
                const opt = document.createElement('option');
                opt.value = ds.id;
                const tag = ds.is_demo ? '[DEMO]' : '[UPLOAD]';
                opt.textContent = `${tag} ${ds.name} (${ds.record_count} records)`;
                select.appendChild(opt);
            });

            // If no active dataset selected, pick first
            if (!this.state.activeDatasetId && datasets.length > 0) {
                this.state.activeDatasetId = datasets[0].id;
            }

            select.value = this.state.activeDatasetId;
            this.updateDatasetBadge();
            await this.refreshCurrentView();
        } catch (err) {
            this.showAlert(`Failed to load datasets: ${err.message}`, 'error');
        }
    },

    updateDatasetBadge() {
        const currentDs = this.state.datasets.find(d => d.id === this.state.activeDatasetId);
        const badge = document.getElementById('sourceBadge');
        const badgeText = document.getElementById('sourceBadgeText');
        const banner = document.getElementById('academicBanner');
        const quickLabel = document.getElementById('quickDatasetLabel');

        if (!currentDs) return;

        if (currentDs.is_demo) {
            badge.className = 'source-badge badge-demo';
            badgeText.textContent = 'DATA SOURCE: DEMO DATASET';
            if (banner) banner.style.display = 'flex';
            if (quickLabel) quickLabel.textContent = `Demo: ${currentDs.name.slice(0, 18)}...`;
        } else {
            badge.className = 'source-badge badge-upload';
            badgeText.textContent = 'DATA SOURCE: UPLOADED DATA';
            if (banner) banner.style.display = 'none';
            if (quickLabel) quickLabel.textContent = `User: ${currentDs.name.slice(0, 18)}...`;
        }

        this.updateExportLinks();
    },

    updateExportLinks() {
        const dsId = this.state.activeDatasetId;
        const q = dsId ? `?dataset_id=${encodeURIComponent(dsId)}` : '';
        const csvBtn = document.getElementById('btnExportCsv');
        const jsonBtn = document.getElementById('btnExportJson');
        const htmlBtn = document.getElementById('btnExportHtml');

        if (csvBtn) csvBtn.href = `/api/export/flaky-tests${q}`;
        if (jsonBtn) jsonBtn.href = `/api/export/summary${q}`;
        if (htmlBtn) htmlBtn.href = `/api/export/report-html${q}`;
    },

    // =========================================================================
    // View 1: Dashboard
    // =========================================================================

    async loadDashboard() {
        const data = await API.getDashboard(this.state.activeDatasetId);
        this.state.dashboardData = data;

        // KPI values
        document.getElementById('kpiRepositories').textContent = data.total_repositories;
        document.getElementById('kpiPlatformsSub').textContent = data.dataset_info.platform_summary || 'GitHub Actions + GitLab CI';
        document.getElementById('kpiCiRuns').textContent = data.total_ci_runs;
        document.getElementById('kpiExecutionsSub').textContent = `${data.total_test_executions} test runs (${data.total_unique_tests} unique)`;
        document.getElementById('kpiFlakyTests').textContent = data.flaky_tests_detected;
        document.getElementById('kpiFlakySub').textContent = `${data.stable_failures_detected} stable regressions`;
        document.getElementById('kpiFlakyRate').textContent = `${data.flaky_failure_rate}%`;
        document.getElementById('kpiSuccessRate').textContent = `${data.build_success_rate}%`;
        document.getElementById('kpiFailedRunsSub').textContent = `${data.total_failed_builds} failed runs`;
        document.getElementById('kpiMttr').textContent = data.average_mttr_display;

        // Nav badge
        const navFlaky = document.getElementById('navFlakyCount');
        if (navFlaky) navFlaky.textContent = data.flaky_tests_detected;

        // Render charts
        Charts.renderPipelineStabilityChart('chartPipelineStability', data.stability_trend);
        Charts.renderRootCauseDonut('chartRootCauseDonut', data.root_cause_distribution);

        // Top Flaky table
        this.renderTopFlakyTable(data.top_flaky_tests);

        // Recent failures
        this.renderRecentFailures(data.recent_failures);
    },

    renderTopFlakyTable(tests) {
        const tbody = document.getElementById('topFlakyTbody');
        if (!tbody) return;

        if (!tests || tests.length === 0) {
            tbody.innerHTML = `<tr><td colspan="5" class="text-center text-muted p-3">No flaky tests identified in this dataset.</td></tr>`;
            return;
        }

        tbody.innerHTML = tests.map(t => {
            const scoreClass = t.flakiness_score >= 0.7 ? 'score-high' : (t.flakiness_score >= 0.4 ? 'score-med' : 'score-low');
            const causeClass = `badge-${t.root_cause.toLowerCase().split(' ')[0]}`;

            return `
            <tr>
                <td>
                    <a href="javascript:void(0)" class="font-mono text-cyan" onclick="App.openTestDetail('${this.escapeHtml(t.test_name)}')">
                        ${this.escapeHtml(t.test_name)}
                    </a>
                </td>
                <td class="text-xs text-muted">${this.escapeHtml(t.repository)}</td>
                <td>
                    <span class="flaky-score-pill ${scoreClass}">
                        ${t.flakiness_score.toFixed(2)}
                    </span>
                </td>
                <td>
                    <span class="badge ${causeClass}">${this.escapeHtml(t.root_cause)}</span>
                </td>
                <td>
                    <button class="btn btn-outline btn-sm" onclick="App.openTestDetail('${this.escapeHtml(t.test_name)}')">Drill-Down</button>
                </td>
            </tr>
            `;
        }).join('');
    },

    renderRecentFailures(failures) {
        const container = document.getElementById('recentFailuresList');
        if (!container) return;

        if (!failures || failures.length === 0) {
            container.innerHTML = `<div class="p-3 text-muted text-center">No build failures recorded.</div>`;
            return;
        }

        container.innerHTML = failures.map(f => `
            <div class="failure-item">
                <div class="failure-meta">
                    <span>${this.escapeHtml(f.repository)} &bull; ${this.escapeHtml(f.run_id)}</span>
                    <span>${f.timestamp ? f.timestamp.slice(0, 19).replace('T', ' ') : ''}</span>
                </div>
                <div class="failure-test-name">${this.escapeHtml(f.test_name)}</div>
                ${f.error_message ? `<div class="failure-msg-snippet">${this.escapeHtml(f.error_message)}</div>` : ''}
            </div>
        `).join('');
    },

    // =========================================================================
    // View 2: Flaky Tests
    // =========================================================================

    async loadFlakyTests() {
        const tests = await API.getFlakyTests(this.state.activeDatasetId, { flaky_only: false });
        this.state.flakyTests = tests;
        this.populateFilterDropdowns(tests);
        this.renderFlakyTestsTable();
    },

    populateFilterDropdowns(tests) {
        const repoSelect = document.getElementById('flakyRepoFilter');
        const causeSelect = document.getElementById('flakyCauseFilter');

        const repos = Array.from(new Set(tests.map(t => t.repository))).sort();
        const causes = Array.from(new Set(tests.map(t => t.root_cause))).sort();

        // Repos
        const currentRepo = repoSelect.value;
        repoSelect.innerHTML = '<option value="">All Repositories</option>';
        repos.forEach(r => {
            const opt = document.createElement('option');
            opt.value = r;
            opt.textContent = r;
            repoSelect.appendChild(opt);
        });
        repoSelect.value = currentRepo;

        // Causes
        const currentCause = causeSelect.value;
        causeSelect.innerHTML = '<option value="">All Root Causes</option>';
        causes.forEach(c => {
            const opt = document.createElement('option');
            opt.value = c;
            opt.textContent = c;
            causeSelect.appendChild(opt);
        });
        causeSelect.value = currentCause;
    },

    renderFlakyTestsTable() {
        const tbody = document.getElementById('fullFlakyTbody');
        if (!tbody) return;

        let filtered = [...this.state.flakyTests];
        const search = this.state.filters.search.toLowerCase().trim();
        const repo = this.state.filters.repository;
        const platform = this.state.filters.platform;
        const cause = this.state.filters.root_cause;

        if (search) {
            filtered = filtered.filter(t => t.test_name.toLowerCase().includes(search) || t.repository.toLowerCase().includes(search));
        }
        if (repo) {
            filtered = filtered.filter(t => t.repository === repo);
        }
        if (platform) {
            filtered = filtered.filter(t => t.platform === platform);
        }
        if (cause) {
            filtered = filtered.filter(t => t.root_cause === cause);
        }

        // Sorting
        const field = this.state.filters.sortField;
        const asc = this.state.filters.sortAsc;
        filtered.sort((a, b) => {
            let vA = a[field];
            let vB = b[field];
            if (typeof vA === 'string') {
                return asc ? vA.localeCompare(vB) : vB.localeCompare(vA);
            }
            return asc ? (vA - vB) : (vB - vA);
        });

        if (filtered.length === 0) {
            tbody.innerHTML = `<tr><td colspan="10" class="text-center text-muted p-4">No tests match the specified search or filter criteria.</td></tr>`;
            return;
        }

        tbody.innerHTML = filtered.map(t => {
            const scoreClass = t.flakiness_score >= 0.7 ? 'score-high' : (t.flakiness_score >= 0.4 ? 'score-med' : 'score-low');
            const causeClass = `badge-${t.root_cause.toLowerCase().split(' ')[0]}`;
            const confClass = `badge-${t.confidence.toLowerCase()}`;
            const platLabel = t.platform === 'github_actions' ? 'GitHub Actions' : 'GitLab CI';

            return `
            <tr>
                <td>
                    <a href="javascript:void(0)" class="font-mono text-cyan" onclick="App.openTestDetail('${this.escapeHtml(t.test_name)}')">
                        ${this.escapeHtml(t.test_name)}
                    </a>
                    ${t.is_stable_fail ? '<span class="badge badge-fail ml-1" style="font-size: 9px;">STABLE REGRESSION</span>' : ''}
                </td>
                <td class="text-xs text-muted">${this.escapeHtml(t.repository)}</td>
                <td class="text-xs">${platLabel}</td>
                <td><strong>${t.total_executions}</strong></td>
                <td>
                    <span class="badge badge-pass">${t.pass_count}P</span>
                    <span class="badge badge-fail">${t.fail_count}F</span>
                </td>
                <td>${t.transitions}</td>
                <td>
                    <span class="flaky-score-pill ${scoreClass}">
                        ${t.flakiness_score.toFixed(2)}
                    </span>
                </td>
                <td><span class="badge ${causeClass}">${this.escapeHtml(t.root_cause)}</span></td>
                <td><span class="badge ${confClass}">${this.escapeHtml(t.confidence)}</span></td>
                <td>
                    <button class="btn btn-outline btn-sm" onclick="App.openTestDetail('${this.escapeHtml(t.test_name)}')">View</button>
                </td>
            </tr>
            `;
        }).join('');
    },

    // =========================================================================
    // View 3: Root Causes
    // =========================================================================

    async loadRootCauses() {
        const data = await API.getRootCauses(this.state.activeDatasetId);
        this.state.rootCausesData = data;

        document.getElementById('unknownPercent').textContent = `${data.unknown_percentage}%`;

        // Render Bar Chart
        Charts.renderRootCauseBar('chartRootCauseBar', data.categories);

        // Render cards grid
        const container = document.getElementById('rootCauseCardsGrid');
        if (!container) return;

        container.innerHTML = data.categories.map(cat => {
            const causeClass = `badge-${cat.category.toLowerCase().split(' ')[0]}`;
            const topTestsList = cat.top_tests.map(t => `<li class="font-mono text-xs text-cyan">${this.escapeHtml(t)}</li>`).join('');
            const sampleEv = cat.sample_evidence.map(e => `<div class="failure-msg-snippet mb-1">${this.escapeHtml(e)}</div>`).join('');

            return `
            <div class="rc-card">
                <div class="rc-card-header">
                    <span class="rc-title">${this.escapeHtml(cat.category)}</span>
                    <span class="rc-count-pill">${cat.count} test(s) &bull; ${cat.percentage}%</span>
                </div>
                <div>
                    <h5 class="text-xs font-semibold text-muted uppercase mb-1">Top Affected Tests:</h5>
                    <ul style="padding-left: 18px; margin-bottom: 8px;">
                        ${topTestsList || '<li class="text-xs text-muted">None</li>'}
                    </ul>
                </div>
                <div>
                    <h5 class="text-xs font-semibold text-muted uppercase mb-1">Empirical Evidence Pattern:</h5>
                    ${sampleEv || '<span class="text-xs text-muted">No explicit error trace snippet logged.</span>'}
                </div>
            </div>
            `;
        }).join('');
    },

    // =========================================================================
    // View 4: Pipeline Stability
    // =========================================================================

    async loadPipelineStability() {
        const stability = await API.getPipelineStability(this.state.activeDatasetId);
        const platforms = await API.getPlatforms(this.state.activeDatasetId);

        document.getElementById('stabSuccessRate').textContent = `${stability.build_success_rate}%`;
        document.getElementById('stabFailureRate').textContent = `${stability.build_failure_rate}%`;
        document.getElementById('stabFlakyFailureRate').textContent = `${stability.flaky_failure_rate}%`;
        document.getElementById('stabMttr').textContent = stability.mttr_display;
        document.getElementById('stabDeployFreq').textContent = stability.deployment_frequency;

        Charts.renderStabilityTimeline('chartStabilityTimeline', stability.time_series);

        // Platform Comparison Table
        const tbody = document.getElementById('platformComparisonTbody');
        if (!tbody) return;

        tbody.innerHTML = platforms.map(p => {
            const name = p.platform === 'github_actions' ? 'GitHub Actions' : 'GitLab CI';
            return `
            <tr>
                <td><strong>${name}</strong></td>
                <td>${p.repositories_count}</td>
                <td>${p.ci_runs_count}</td>
                <td><span class="badge badge-pass">${p.success_rate}%</span></td>
                <td><span class="badge badge-fail">${p.failure_rate}%</span></td>
                <td><strong>${p.flaky_test_count}</strong></td>
                <td>${p.flaky_rate}%</td>
                <td><strong>${p.avg_mttr_display}</strong></td>
            </tr>
            `;
        }).join('');
    },

    // =========================================================================
    // View 5: Repositories & Platforms
    // =========================================================================

    async loadRepositoriesAndPlatforms() {
        const repos = await API.getRepositories(this.state.activeDatasetId);
        const tbody = document.getElementById('repoComparisonTbody');
        if (!tbody) return;

        if (repos.length === 0) {
            tbody.innerHTML = `<tr><td colspan="9" class="text-center text-muted p-4">No repository data found.</td></tr>`;
            return;
        }

        tbody.innerHTML = repos.map(r => {
            const plat = r.platform === 'github_actions' ? 'GitHub Actions' : 'GitLab CI';
            return `
            <tr>
                <td><strong>${this.escapeHtml(r.repository)}</strong></td>
                <td class="text-xs text-muted">${plat}</td>
                <td>${r.ci_runs}</td>
                <td>${r.total_tests}</td>
                <td><span class="badge badge-pass">${r.success_rate}%</span></td>
                <td><span class="badge badge-fail">${r.failure_rate}%</span></td>
                <td><strong>${r.flaky_tests_count}</strong></td>
                <td>${r.flakiness_rate}%</td>
                <td>${r.mttr_display}</td>
            </tr>
            `;
        }).join('');
    },

    // =========================================================================
    // View 6: Recommendations
    // =========================================================================

    async loadRecommendations() {
        const recs = await API.getRecommendations(this.state.activeDatasetId);
        const container = document.getElementById('recommendationsContainer');
        if (!container) return;

        if (recs.length === 0) {
            container.innerHTML = `<div class="card p-4 text-center text-muted">No specific mitigation rules triggered for this dataset.</div>`;
            return;
        }

        container.innerHTML = recs.map(r => `
            <div class="recommendation-card severity-${r.severity.toLowerCase()}">
                <div class="rec-header">
                    <h3>${this.escapeHtml(r.title)}</h3>
                    <span class="badge badge-${r.severity.toLowerCase()}">${r.severity} Priority</span>
                </div>
                <div class="rec-finding">
                    <strong>Observed Evidence:</strong> ${this.escapeHtml(r.finding)}
                </div>
                <div class="rec-action">
                    <strong>Actionable Mitigation:</strong> ${this.escapeHtml(r.actionable_mitigation)}
                </div>
            </div>
        `).join('');
    },

    // =========================================================================
    // View 7: Datasets List
    // =========================================================================

    async renderDatasetsList() {
        const datasets = await API.getDatasets();
        this.state.datasets = datasets;
        const container = document.getElementById('datasetsList');
        if (!container) return;

        container.innerHTML = datasets.map(d => {
            const isActive = d.id === this.state.activeDatasetId;
            const badgeClass = d.is_demo ? 'badge-demo' : 'badge-upload';
            const badgeLabel = d.is_demo ? 'BENCHMARK PILOT' : 'USER UPLOAD';

            return `
            <div class="dataset-item ${isActive ? 'active' : ''}" onclick="App.selectDataset('${d.id}')">
                <div>
                    <strong>${this.escapeHtml(d.name)}</strong>
                    <div class="text-xs text-muted mt-1">
                        File: ${this.escapeHtml(d.filename)} &bull; ${d.record_count} records &bull; ${d.created_at ? d.created_at.slice(0, 10) : ''}
                    </div>
                </div>
                <div>
                    <span class="badge ${badgeClass}">${badgeLabel}</span>
                    ${isActive ? '<span class="badge badge-pass ml-1">ACTIVE</span>' : ''}
                </div>
            </div>
            `;
        }).join('');
    },

    async selectDataset(datasetId) {
        this.state.activeDatasetId = datasetId;
        const select = document.getElementById('datasetSelect');
        if (select) select.value = datasetId;
        this.updateDatasetBadge();
        this.showAlert('Switched active dataset.', 'info');
        await this.refreshCurrentView();
    },

    // =========================================================================
    // Test Drill-Down Modal
    // =========================================================================

    async openTestDetail(testName) {
        try {
            const detail = await API.getTestDetail(testName, this.state.activeDatasetId);
            const modal = document.getElementById('testDetailModal');
            if (!modal) return;

            document.getElementById('modalTestTitle').textContent = detail.test_name;
            document.getElementById('modalTestRepo').textContent = `${detail.repository} &bull; ${detail.workflow} (${detail.platform})`;
            document.getElementById('modalTotalRuns').textContent = detail.total_executions;
            document.getElementById('modalPassFail').textContent = `${detail.pass_count}P / ${detail.fail_count}F`;
            document.getElementById('modalTransitions').textContent = detail.transitions;
            document.getElementById('modalFlakinessScore').textContent = detail.flakiness_score.toFixed(3);

            // Root cause badge
            const causeEl = document.getElementById('modalRootCause');
            causeEl.textContent = detail.root_cause;
            causeEl.className = `badge badge-${detail.root_cause.toLowerCase().split(' ')[0]}`;

            // Confidence badge
            const confEl = document.getElementById('modalConfidence');
            confEl.textContent = detail.confidence;
            confEl.className = `badge badge-${detail.confidence.toLowerCase()}`;

            // Evidence
            document.getElementById('modalEvidence').textContent = detail.evidence || 'No pattern match';

            // Chronological sequence bar
            const seqBar = document.getElementById('modalSequenceBar');
            seqBar.innerHTML = detail.history.map((h, i) => `
                <div class="sequence-pip ${h.status.toLowerCase()}" title="${h.run_id}: ${h.status} (${h.duration}s)">
                    #${i + 1} ${h.status}
                </div>
            `).join('');

            // History table
            const histTbody = document.getElementById('modalHistoryTbody');
            histTbody.innerHTML = detail.history.map(h => `
                <tr>
                    <td class="font-mono text-xs">${this.escapeHtml(h.run_id)}</td>
                    <td><span class="badge badge-${h.status.toLowerCase()}">${h.status}</span></td>
                    <td class="text-xs text-muted">${h.timestamp ? h.timestamp.slice(0, 19).replace('T', ' ') : ''}</td>
                    <td class="text-xs">${h.duration}s</td>
                    <td class="text-xs font-mono text-muted">${this.escapeHtml(h.error_message || '--')}</td>
                </tr>
            `).join('');

            modal.classList.remove('hidden');
        } catch (err) {
            this.showAlert(`Failed to fetch test drill-down: ${err.message}`, 'error');
        }
    },

    closeTestDetail() {
        const modal = document.getElementById('testDetailModal');
        if (modal) modal.classList.add('hidden');
    },

    // =========================================================================
    // Upload Workflow
    // =========================================================================

    setupUploadForm() {
        const dropzone = document.getElementById('dropzone');
        const fileInput = document.getElementById('fileInput');
        const form = document.getElementById('uploadForm');
        const selectedInfo = document.getElementById('selectedFileInfo');
        const selectedName = document.getElementById('selectedFileName');
        const btnClear = document.getElementById('btnClearFile');

        if (!dropzone || !fileInput || !form) return;

        dropzone.addEventListener('click', () => fileInput.click());

        dropzone.addEventListener('dragover', (e) => {
            e.preventDefault();
            dropzone.classList.add('dragover');
        });

        dropzone.addEventListener('dragleave', () => {
            dropzone.classList.remove('dragover');
        });

        dropzone.addEventListener('drop', (e) => {
            e.preventDefault();
            dropzone.classList.remove('dragover');
            if (e.dataTransfer.files.length > 0) {
                fileInput.files = e.dataTransfer.files;
                this.updateFileSelectionUI();
            }
        });

        fileInput.addEventListener('change', () => this.updateFileSelectionUI());

        if (btnClear) {
            btnClear.addEventListener('click', (e) => {
                e.stopPropagation();
                fileInput.value = '';
                selectedInfo.classList.add('hidden');
            });
        }

        form.addEventListener('submit', async (e) => {
            e.preventDefault();
            if (!fileInput.files || fileInput.files.length === 0) {
                this.showAlert('Please select a file to upload.', 'error');
                return;
            }

            const submitBtn = document.getElementById('btnUploadSubmit');
            submitBtn.disabled = true;
            submitBtn.innerHTML = '<span>Processing & Analyzing Pipeline...</span>';

            const formData = new FormData(form);

            try {
                const res = await API.uploadDataset(formData);
                this.showAlert(res.message || 'Dataset uploaded successfully!', 'success');
                fileInput.value = '';
                selectedInfo.classList.add('hidden');
                
                // Select newly uploaded dataset
                this.state.activeDatasetId = res.data.dataset_id;
                await this.loadDatasets();
                this.navigateTo('dashboard');
            } catch (err) {
                this.showAlert(`Upload failed: ${err.message}`, 'error');
            } finally {
                submitBtn.disabled = false;
                submitBtn.innerHTML = '<span>Ingest, Parse & Analyze</span>';
            }
        });
    },

    updateFileSelectionUI() {
        const fileInput = document.getElementById('fileInput');
        const selectedInfo = document.getElementById('selectedFileInfo');
        const selectedName = document.getElementById('selectedFileName');

        if (fileInput.files.length > 0) {
            const f = fileInput.files[0];
            selectedName.textContent = `${f.name} (${(f.size / 1024).toFixed(1)} KB)`;
            selectedInfo.classList.remove('hidden');
        }
    },

    // =========================================================================
    // UI Event Handlers
    // =========================================================================

    setupEventHandlers() {
        // Dataset Switcher Dropdown
        const select = document.getElementById('datasetSelect');
        if (select) {
            select.addEventListener('change', async (e) => {
                this.state.activeDatasetId = e.target.value;
                this.updateDatasetBadge();
                await this.refreshCurrentView();
            });
        }

        // Reset Demo Button
        const btnReload = document.getElementById('btnReloadDemo');
        if (btnReload) {
            btnReload.addEventListener('click', async () => {
                btnReload.disabled = true;
                try {
                    const res = await API.loadDemoDataset();
                    this.state.activeDatasetId = res.dataset_id;
                    this.showAlert('Benchmark pilot demo dataset reloaded.', 'success');
                    await this.loadDatasets();
                } catch (err) {
                    this.showAlert(`Failed to reload demo: ${err.message}`, 'error');
                } finally {
                    btnReload.disabled = false;
                }
            });
        }

        // Modal Close Handlers
        const btnClose = document.getElementById('btnModalClose');
        const btnCloseFooter = document.getElementById('btnModalCloseFooter');
        const modal = document.getElementById('testDetailModal');

        if (btnClose) btnClose.addEventListener('click', () => this.closeTestDetail());
        if (btnCloseFooter) btnCloseFooter.addEventListener('click', () => this.closeTestDetail());
        if (modal) {
            modal.addEventListener('click', (e) => {
                if (e.target === modal) this.closeTestDetail();
            });
        }
        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape') this.closeTestDetail();
        });

        // Flaky Table Filters
        const searchInput = document.getElementById('flakySearchInput');
        if (searchInput) {
            searchInput.addEventListener('input', (e) => {
                this.state.filters.search = e.target.value;
                this.renderFlakyTestsTable();
            });
        }

        const repoFilter = document.getElementById('flakyRepoFilter');
        if (repoFilter) {
            repoFilter.addEventListener('change', (e) => {
                this.state.filters.repository = e.target.value;
                this.renderFlakyTestsTable();
            });
        }

        const platFilter = document.getElementById('flakyPlatformFilter');
        if (platFilter) {
            platFilter.addEventListener('change', (e) => {
                this.state.filters.platform = e.target.value;
                this.renderFlakyTestsTable();
            });
        }

        const causeFilter = document.getElementById('flakyCauseFilter');
        if (causeFilter) {
            causeFilter.addEventListener('change', (e) => {
                this.state.filters.root_cause = e.target.value;
                this.renderFlakyTestsTable();
            });
        }

        // Table Sorting Header Clicks
        document.querySelectorAll('#fullFlakyTable th.sortable').forEach(th => {
            th.addEventListener('click', () => {
                const sortField = th.getAttribute('data-sort');
                if (this.state.filters.sortField === sortField) {
                    this.state.filters.sortAsc = !this.state.filters.sortAsc;
                } else {
                    this.state.filters.sortField = sortField;
                    this.state.filters.sortAsc = false;
                }
                this.renderFlakyTestsTable();
            });
        });

        // Refresh Datasets Button
        const btnRefreshDs = document.getElementById('btnRefreshDatasetsList');
        if (btnRefreshDs) {
            btnRefreshDs.addEventListener('click', () => this.renderDatasetsList());
        }
    },

    // =========================================================================
    // Alerts & Helpers
    // =========================================================================

    showAlert(message, type = 'info') {
        const container = document.getElementById('alertsContainer');
        if (!container) return;

        const alert = document.createElement('div');
        alert.className = `alert alert-${type}`;
        alert.innerHTML = `
            <span>${this.escapeHtml(message)}</span>
            <button style="background:none;border:none;color:inherit;cursor:pointer;font-size:16px;" onclick="this.parentElement.remove()">&times;</button>
        `;
        container.appendChild(alert);

        setTimeout(() => {
            if (alert.parentElement) alert.remove();
        }, 5000);
    },

    escapeHtml(str) {
        if (!str) return '';
        return String(str)
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;')
            .replace(/"/g, '&quot;')
            .replace(/'/g, '&#039;');
    }
};

window.App = App;

// Bootstrap on DOM loaded
document.addEventListener('DOMContentLoaded', () => {
    App.init();
});
