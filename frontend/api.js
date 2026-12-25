/**
 * API Client Layer for CI Flaky Test Analysis & Stability Engine.
 * Encapsulates all REST endpoint communications with error handling.
 */

const API = {
    async request(url, options = {}) {
        try {
            const response = await fetch(url, options);
            if (!response.ok) {
                let errorDetail = `HTTP ${response.status}: ${response.statusText}`;
                try {
                    const errJson = await response.json();
                    if (errJson.detail) errorDetail = errJson.detail;
                } catch (_) {}
                throw new Error(errorDetail);
            }
            return await response.json();
        } catch (error) {
            console.error(`API Error on [${url}]:`, error);
            throw error;
        }
    },

    async getHealth() {
        return this.request('/api/health');
    },

    async getDatasets() {
        return this.request('/api/datasets');
    },

    async loadDemoDataset() {
        return this.request('/api/datasets/load-demo', { method: 'POST' });
    },

    async getDashboard(datasetId) {
        const query = datasetId ? `?dataset_id=${encodeURIComponent(datasetId)}` : '';
        return this.request(`/api/dashboard${query}`);
    },

    async getFlakyTests(datasetId, filters = {}) {
        const params = new URLSearchParams();
        if (datasetId) params.append('dataset_id', datasetId);
        if (filters.repository) params.append('repository', filters.repository);
        if (filters.platform) params.append('platform', filters.platform);
        if (filters.root_cause) params.append('root_cause', filters.root_cause);
        if (filters.flaky_only !== undefined) params.append('flaky_only', filters.flaky_only);
        
        return this.request(`/api/flaky-tests?${params.toString()}`);
    },

    async getTestDetail(testName, datasetId) {
        const query = datasetId ? `?dataset_id=${encodeURIComponent(datasetId)}` : '';
        return this.request(`/api/test/${encodeURIComponent(testName)}${query}`);
    },

    async getRootCauses(datasetId) {
        const query = datasetId ? `?dataset_id=${encodeURIComponent(datasetId)}` : '';
        return this.request(`/api/root-causes${query}`);
    },

    async getPipelineStability(datasetId) {
        const query = datasetId ? `?dataset_id=${encodeURIComponent(datasetId)}` : '';
        return this.request(`/api/pipeline-stability${query}`);
    },

    async getRepositories(datasetId) {
        const query = datasetId ? `?dataset_id=${encodeURIComponent(datasetId)}` : '';
        return this.request(`/api/repositories${query}`);
    },

    async getPlatforms(datasetId) {
        const query = datasetId ? `?dataset_id=${encodeURIComponent(datasetId)}` : '';
        return this.request(`/api/platforms${query}`);
    },

    async getRecommendations(datasetId) {
        const query = datasetId ? `?dataset_id=${encodeURIComponent(datasetId)}` : '';
        return this.request(`/api/recommendations${query}`);
    },

    async uploadDataset(formData) {
        return this.request('/api/upload', {
            method: 'POST',
            body: formData
        });
    },

    async reanalyze(formData) {
        return this.request('/api/analyze', {
            method: 'POST',
            body: formData
        });
    }
};

window.API = API;
