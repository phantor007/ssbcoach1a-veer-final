// SSB Coach 1A Frontend - API Client Utility
// Centralized API communication with error handling and authentication

const axios = require('axios');

class APIClient {
    constructor(baseURL = process.env.API_BASE_URL || 'http://localhost:8000') {
        this.baseURL = baseURL;
        this.timeout = 30000; // 30 seconds
        
        // Create axios instance
        this.client = axios.create({
            baseURL: this.baseURL,
            timeout: this.timeout,
            headers: {
                'Content-Type': 'application/json'
            }
        });
        
        // Request interceptor for authentication
        this.client.interceptors.request.use(
            (config) => {
                // Add authentication token if available in session
                if (config.session && config.session.access_token) {
                    config.headers.Authorization = `Bearer ${config.session.access_token}`;
                }
                
                // Log requests in development
                if (process.env.NODE_ENV === 'development') {
                    console.log(`🔗 API Request: ${config.method?.toUpperCase()} ${config.url}`);
                }
                
                return config;
            },
            (error) => {
                console.error('API Request Error:', error);
                return Promise.reject(error);
            }
        );
        
        // Response interceptor for error handling
        this.client.interceptors.response.use(
            (response) => {
                // Log successful responses in development
                if (process.env.NODE_ENV === 'development') {
                    console.log(`✅ API Response: ${response.config.method?.toUpperCase()} ${response.config.url} - ${response.status}`);
                }
                return response;
            },
            (error) => {
                // Handle different types of errors
                if (error.response) {
                    // Server responded with error status
                    const { status, data } = error.response;
                    console.error(`❌ API Error ${status}:`, data?.message || data?.detail || 'Unknown error');
                } else if (error.request) {
                    // Request was made but no response received
                    console.error('❌ API Request Timeout or Network Error');
                } else {
                    // Something else happened
                    console.error('❌ API Error:', error.message);
                }
                
                return Promise.reject(error);
            }
        );
    }
    
    /**
     * Make authenticated API request
     * @param {Object} req - Express request object (for session access)
     * @param {string} method - HTTP method
     * @param {string} endpoint - API endpoint
     * @param {Object} data - Request data (for POST, PUT, PATCH)
     * @returns {Promise} API response
     */
    async makeRequest(req, method, endpoint, data = null) {
        try {
            const config = {
                method: method.toLowerCase(),
                url: endpoint,
                session: req.session || null
            };
            
            // Add data for POST, PUT, PATCH requests
            if (data && ['post', 'put', 'patch'].includes(method.toLowerCase())) {
                config.data = data;
            }
            
            const response = await this.client(config);
            return response.data;
            
        } catch (error) {
            // Transform error for consistent handling
            const transformedError = this.transformError(error);
            throw transformedError;
        }
    }
    
    /**
     * Transform axios error into consistent format
     * @param {Error} error - Axios error
     * @returns {Object} Transformed error
     */
    transformError(error) {
        if (error.response) {
            // Server responded with error
            return {
                success: false,
                message: error.response.data?.message || error.response.data?.detail || 'Request failed',
                status: error.response.status,
                data: error.response.data
            };
        } else if (error.request) {
            // Network error
            return {
                success: false,
                message: 'Unable to connect to backend service',
                status: 503,
                data: null
            };
        } else {
            // Other error
            return {
                success: false,
                message: error.message || 'An unexpected error occurred',
                status: 500,
                data: null
            };
        }
    }
    
    // Authentication endpoints
    async login(req, email, password, remember = false) {
        return this.makeRequest(req, 'POST', '/api/auth/login', {
            email,
            password,
            remember
        });
    }
    
    async register(req, userData) {
        return this.makeRequest(req, 'POST', '/api/auth/register', userData);
    }
    
    async getCurrentUser(req) {
        return this.makeRequest(req, 'GET', '/api/auth/me');
    }
    
    async logout(req) {
        return this.makeRequest(req, 'POST', '/api/auth/logout');
    }
    
    async refreshToken(req, refreshToken) {
        return this.makeRequest(req, 'POST', '/api/auth/refresh', {
            refresh_token: refreshToken
        });
    }
    
    // User endpoints
    async getUser(req, userId) {
        return this.makeRequest(req, 'GET', `/api/users/${userId}`);
    }
    
    async updateUser(req, userId, userData) {
        return this.makeRequest(req, 'PUT', `/api/users/${userId}`, userData);
    }
    
    async getUserStats(req, userId) {
        return this.makeRequest(req, 'GET', `/api/users/${userId}/stats`);
    }
    
    // Tests endpoints
    async getTests(req, params = {}) {
        const queryString = new URLSearchParams(params).toString();
        const endpoint = queryString ? `/api/tests?${queryString}` : '/api/tests';
        return this.makeRequest(req, 'GET', endpoint);
    }
    
    async getTest(req, testId) {
        return this.makeRequest(req, 'GET', `/api/tests/${testId}`);
    }
    
    async startTest(req, testId) {
        return this.makeRequest(req, 'POST', `/api/tests/${testId}/start`);
    }
    
    async submitTest(req, testId, answers) {
        return this.makeRequest(req, 'POST', `/api/tests/${testId}/submit`, {
            answers
        });
    }
    
    async getTestAttempts(req, params = {}) {
        const queryString = new URLSearchParams(params).toString();
        const endpoint = queryString ? `/api/test-attempts?${queryString}` : '/api/test-attempts';
        return this.makeRequest(req, 'GET', endpoint);
    }
    
    // Coaches endpoints
    async getCoaches(req, params = {}) {
        const queryString = new URLSearchParams(params).toString();
        const endpoint = queryString ? `/api/coaches?${queryString}` : '/api/coaches';
        return this.makeRequest(req, 'GET', endpoint);
    }
    
    async getCoach(req, coachId) {
        return this.makeRequest(req, 'GET', `/api/coaches/${coachId}`);
    }
    
    async bookCoachSession(req, coachId, sessionData) {
        return this.makeRequest(req, 'POST', `/api/coaches/${coachId}/book`, sessionData);
    }
    
    // Centers endpoints
    async getCenters(req, params = {}) {
        const queryString = new URLSearchParams(params).toString();
        const endpoint = queryString ? `/api/centers?${queryString}` : '/api/centers';
        return this.makeRequest(req, 'GET', endpoint);
    }
    
    async getCenter(req, centerId) {
        return this.makeRequest(req, 'GET', `/api/centers/${centerId}`);
    }
    
    async addCenterReview(req, centerId, reviewData) {
        return this.makeRequest(req, 'POST', `/api/centers/${centerId}/reviews`, reviewData);
    }
    
    // Blog endpoints
    async getBlogPosts(req, params = {}) {
        const queryString = new URLSearchParams(params).toString();
        const endpoint = queryString ? `/api/blog?${queryString}` : '/api/blog';
        return this.makeRequest(req, 'GET', endpoint);
    }
    
    async getBlogPost(req, slug) {
        return this.makeRequest(req, 'GET', `/api/blog/${slug}`);
    }
    
    async addComment(req, postId, commentData) {
        return this.makeRequest(req, 'POST', `/api/blog/${postId}/comments`, commentData);
    }
    
    // Analytics endpoints
    async trackEvent(req, eventData) {
        return this.makeRequest(req, 'POST', '/api/analytics/event', eventData);
    }
    
    async getUserAnalytics(req, userId, params = {}) {
        const queryString = new URLSearchParams(params).toString();
        const endpoint = queryString ? `/api/analytics/users/${userId}?${queryString}` : `/api/analytics/users/${userId}`;
        return this.makeRequest(req, 'GET', endpoint);
    }
    
    // Platform stats
    async getPlatformStats(req) {
        return this.makeRequest(req, 'GET', '/api/stats');
    }
    
    // Search endpoints
    async searchTests(req, query, params = {}) {
        const allParams = { q: query, ...params };
        const queryString = new URLSearchParams(allParams).toString();
        return this.makeRequest(req, 'GET', `/api/tests/search?${queryString}`);
    }
    
    async searchCoaches(req, query, params = {}) {
        const allParams = { q: query, ...params };
        const queryString = new URLSearchParams(allParams).toString();
        return this.makeRequest(req, 'GET', `/api/coaches/search?${queryString}`);
    }
    
    async searchBlog(req, query, params = {}) {
        const allParams = { q: query, ...params };
        const queryString = new URLSearchParams(allParams).toString();
        return this.makeRequest(req, 'GET', `/api/blog/search?${queryString}`);
    }
    
    // Health check
    async healthCheck() {
        try {
            const response = await axios.get(`${this.baseURL}/health`, {
                timeout: 5000
            });
            return response.data;
        } catch (error) {
            return {
                status: 'unhealthy',
                message: error.message
            };
        }
    }
}

// Create singleton instance
const apiClient = new APIClient();

// Export both the class and the instance
module.exports = {
    APIClient,
    apiClient
};

// Also export individual methods for convenience
module.exports.makeAuthenticatedRequest = async (req, method, endpoint, data = null) => {
    return apiClient.makeRequest(req, method, endpoint, data);
};