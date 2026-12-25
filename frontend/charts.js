/**
 * Chart rendering module using Chart.js configured for Dark DevOps aesthetics.
 * Handles graceful lifecycle management, destroys existing instances, and applies custom tooltips.
 */

const Charts = {
    instances: {},

    // Theme color palette
    colors: {
        cyan: '#06b6d4',
        blue: '#3b82f6',
        indigo: '#6366f1',
        purple: '#a855f7',
        rose: '#f43f5e',
        amber: '#f59e0b',
        green: '#10b981',
        slate: '#64748b',
        gridLine: '#1e293b',
        textMuted: '#94a3b8'
    },

    destroyChart(canvasId) {
        if (this.instances[canvasId]) {
            this.instances[canvasId].destroy();
            delete this.instances[canvasId];
        }
    },

    renderPipelineStabilityChart(canvasId, timeSeriesData) {
        this.destroyChart(canvasId);
        const canvas = document.getElementById(canvasId);
        if (!canvas || !window.Chart) return;

        if (!timeSeriesData || timeSeriesData.length === 0) {
            return;
        }

        const labels = timeSeriesData.map(d => d.date);
        const successRates = timeSeriesData.map(d => d.success_rate);
        const flakyFailures = timeSeriesData.map(d => d.flaky_failed_runs);

        const ctx = canvas.getContext('2d');
        this.instances[canvasId] = new Chart(ctx, {
            type: 'line',
            data: {
                labels: labels,
                datasets: [
                    {
                        label: 'Build Success Rate (%)',
                        data: successRates,
                        borderColor: this.colors.green,
                        backgroundColor: 'rgba(16, 185, 129, 0.1)',
                        borderWidth: 2,
                        tension: 0.3,
                        fill: true,
                        yAxisID: 'y'
                    },
                    {
                        label: 'Flaky Failed Runs',
                        data: flakyFailures,
                        borderColor: this.colors.amber,
                        backgroundColor: 'rgba(245, 158, 11, 0.4)',
                        type: 'bar',
                        yAxisID: 'y1'
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                interaction: { mode: 'index', intersect: false },
                plugins: {
                    legend: { labels: { color: this.colors.textMuted, font: { family: 'Plus Jakarta Sans', size: 11 } } }
                },
                scales: {
                    x: {
                        grid: { color: this.colors.gridLine },
                        ticks: { color: this.colors.textMuted, font: { size: 10 } }
                    },
                    y: {
                        type: 'linear',
                        display: true,
                        position: 'left',
                        min: 0,
                        max: 100,
                        grid: { color: this.colors.gridLine },
                        ticks: { color: this.colors.textMuted, callback: val => `${val}%` }
                    },
                    y1: {
                        type: 'linear',
                        display: true,
                        position: 'right',
                        min: 0,
                        grid: { drawOnChartArea: false },
                        ticks: { color: this.colors.textMuted, stepSize: 1 }
                    }
                }
            }
        });
    },

    renderRootCauseDonut(canvasId, distributionData) {
        this.destroyChart(canvasId);
        const canvas = document.getElementById(canvasId);
        if (!canvas || !window.Chart) return;

        if (!distributionData || distributionData.length === 0) {
            return;
        }

        const labels = distributionData.map(d => d.category);
        const counts = distributionData.map(d => d.count);
        
        const palette = [
            this.colors.purple,
            this.colors.blue,
            this.colors.cyan,
            this.colors.amber,
            this.colors.green,
            this.colors.rose,
            '#ea580c',
            this.colors.slate
        ];

        const ctx = canvas.getContext('2d');
        this.instances[canvasId] = new Chart(ctx, {
            type: 'doughnut',
            data: {
                labels: labels,
                datasets: [{
                    data: counts,
                    backgroundColor: palette.slice(0, labels.length),
                    borderColor: '#111827',
                    borderWidth: 2
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                cutout: '68%',
                plugins: {
                    legend: {
                        position: 'right',
                        labels: { color: this.colors.textMuted, font: { family: 'Plus Jakarta Sans', size: 11 } }
                    }
                }
            }
        });
    },

    renderRootCauseBar(canvasId, categories) {
        this.destroyChart(canvasId);
        const canvas = document.getElementById(canvasId);
        if (!canvas || !window.Chart) return;

        if (!categories || categories.length === 0) return;

        const labels = categories.map(c => c.category);
        const counts = categories.map(c => c.count);

        const ctx = canvas.getContext('2d');
        this.instances[canvasId] = new Chart(ctx, {
            type: 'bar',
            data: {
                labels: labels,
                datasets: [{
                    label: 'Flaky Tests Count',
                    data: counts,
                    backgroundColor: this.colors.cyan,
                    borderRadius: 4
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                indexAxis: 'y',
                plugins: {
                    legend: { display: false }
                },
                scales: {
                    x: {
                        grid: { color: this.colors.gridLine },
                        ticks: { color: this.colors.textMuted, stepSize: 1 }
                    },
                    y: {
                        grid: { display: false },
                        ticks: { color: this.colors.textMuted, font: { size: 11 } }
                    }
                }
            }
        });
    },

    renderStabilityTimeline(canvasId, timeSeriesData) {
        this.destroyChart(canvasId);
        const canvas = document.getElementById(canvasId);
        if (!canvas || !window.Chart) return;

        if (!timeSeriesData || timeSeriesData.length === 0) return;

        const labels = timeSeriesData.map(d => d.date);
        const success = timeSeriesData.map(d => d.successful_runs);
        const failed = timeSeriesData.map(d => d.failed_runs);
        const flakyFailed = timeSeriesData.map(d => d.flaky_failed_runs);

        const ctx = canvas.getContext('2d');
        this.instances[canvasId] = new Chart(ctx, {
            type: 'bar',
            data: {
                labels: labels,
                datasets: [
                    {
                        label: 'Successful Runs',
                        data: success,
                        backgroundColor: this.colors.green,
                        borderRadius: 3
                    },
                    {
                        label: 'Deterministic Failures',
                        data: failed.map((f, i) => Math.max(0, f - flakyFailed[i])),
                        backgroundColor: this.colors.rose,
                        borderRadius: 3
                    },
                    {
                        label: 'Flaky Failure Runs',
                        data: flakyFailed,
                        backgroundColor: this.colors.amber,
                        borderRadius: 3
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                scales: {
                    x: {
                        stacked: true,
                        grid: { color: this.colors.gridLine },
                        ticks: { color: this.colors.textMuted, font: { size: 10 } }
                    },
                    y: {
                        stacked: true,
                        grid: { color: this.colors.gridLine },
                        ticks: { color: this.colors.textMuted, stepSize: 1 }
                    }
                },
                plugins: {
                    legend: {
                        position: 'top',
                        labels: { color: this.colors.textMuted, font: { size: 11 } }
                    }
                }
            }
        });
    }
};

window.Charts = Charts;
