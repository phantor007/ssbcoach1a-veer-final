/**
 * SSB Coach 1A Frontend - API Configuration & Error Handling
 * Comprehensive API client with authentication and error handling
 */

class APIClient {
    constructor() {
        // Environment-based API base URL configuration
        this.baseURL = this.getAPIBaseURL();
        this.authToken = this.getAuthToken();
        this.defaultHeaders = {
            'Content-Type': 'application/json',
            'Accept': 'application/json'
        };
    }

    getAPIBaseURL() {
        // Dynamic API URL based on environment
        if (typeof window !== 'undefined') {
            const hostname = window.location.hostname;
            if (hostname === 'localhost' || hostname === '127.0.0.1') {
                return 'http://localhost:8000/api';
            } else if (hostname.includes('staging')) {
                return 'https://staging-api.ssbcoach1a.com/api';
            } else {
                return 'https://api.ssbcoach1a.com/api';
            }
        }
        // Fallback for server-side rendering
        return process.env.API_BASE_URL || 'http://localhost:8000/api';
    }

    getAuthToken() {
        if (typeof window !== 'undefined') {
            return localStorage.getItem('authToken') || sessionStorage.getItem('authToken');
        }
        return null;
    }

    setAuthToken(token) {
        this.authToken = token;
        if (typeof window !== 'undefined') {
            if (token) {
                localStorage.setItem('authToken', token);
            } else {
                localStorage.removeItem('authToken');
                sessionStorage.removeItem('authToken');
            }
        }
    }

    getHeaders() {
        const headers = { ...this.defaultHeaders };
        if (this.authToken) {
            headers['Authorization'] = `Bearer ${this.authToken}`;
        }
        return headers;
    }

    async makeRequest(endpoint, options = {}) {
        const url = `${this.baseURL}${endpoint}`;
        const config = {
            method: options.method || 'GET',
            headers: this.getHeaders(),
            ...options
        };

        // Add body for POST/PUT requests
        if (options.data && (config.method === 'POST' || config.method === 'PUT')) {
            config.body = JSON.stringify(options.data);
        }

        try {
            console.log(`Making ${config.method} request to: ${url}`);
            
            const response = await fetch(url, config);
            const data = await response.json();

            if (!response.ok) {
                throw new APIError(data.message || 'Request failed', response.status, data);
            }

            return data;
        } catch (error) {
            console.error('API Request failed:', error);
            
            if (error instanceof APIError) {
                throw error;
            }

            // Handle network errors
            if (error.name === 'TypeError' && error.message.includes('fetch')) {
                throw new APIError('Network error - please check your connection', 0);
            }

            throw new APIError('Unexpected error occurred', 500, error);
        }
    }

    // Authentication methods
    async login(credentials) {
        try {
            const response = await this.makeRequest('/auth/login', {
                method: 'POST',
                data: credentials
            });
            
            if (response.success && response.data.access_token) {
                this.setAuthToken(response.data.access_token);
            }
            
            return response;
        } catch (error) {
            throw new APIError('Login failed: ' + error.message, error.status || 401);
        }
    }

    async register(userData) {
        return this.makeRequest('/auth/register', {
            method: 'POST',
            data: userData
        });
    }

    async logout() {
        try {
            await this.makeRequest('/auth/logout', { method: 'POST' });
        } catch (error) {
            console.error('Logout error:', error);
        } finally {
            this.setAuthToken(null);
            window.location.href = '/auth/login';
        }
    }

    // User methods
    async getCurrentUser() {
        return this.makeRequest('/users/me');
    }

    async updateProfile(userData) {
        return this.makeRequest('/users/profile', {
            method: 'PUT',
            data: userData
        });
    }

    // Test methods
    async getTests(filters = {}) {
        const queryString = new URLSearchParams(filters).toString();
        return this.makeRequest(`/tests${queryString ? '?' + queryString : ''}`);
    }

    async getTest(testId) {
        return this.makeRequest(`/tests/${testId}`);
    }

    async startTest(testId) {
        return this.makeRequest(`/tests/${testId}/start`, { method: 'POST' });
    }

    async submitTest(testId, answers) {
        return this.makeRequest(`/tests/${testId}/submit`, {
            method: 'POST',
            data: { answers }
        });
    }

    // Coach methods
    async getCoaches(filters = {}) {
        const queryString = new URLSearchParams(filters).toString();
        return this.makeRequest(`/coaches${queryString ? '?' + queryString : ''}`);
    }

    async bookCoachSession(coachId, sessionData) {
        return this.makeRequest(`/coaches/${coachId}/book`, {
            method: 'POST',
            data: sessionData
        });
    }

    // Analytics methods
    async getUserAnalytics(days = 30) {
        return this.makeRequest(`/analytics/users/me?days=${days}`);
    }

    async getDashboardData() {
        return this.makeRequest('/analytics/dashboard');
    }

    // Generic CRUD methods
    async get(endpoint) {
        return this.makeRequest(endpoint);
    }

    async post(endpoint, data) {
        return this.makeRequest(endpoint, { method: 'POST', data });
    }

    async put(endpoint, data) {
        return this.makeRequest(endpoint, { method: 'PUT', data });
    }

    async delete(endpoint) {
        return this.makeRequest(endpoint, { method: 'DELETE' });
    }
}

// Custom API Error class
class APIError extends Error {
    constructor(message, status = 500, details = null) {
        super(message);
        this.name = 'APIError';
        this.status = status;
        this.details = details;
    }
}

// Global API instance
const apiClient = new APIClient();

// Error handling utilities
function handleAPIError(error, context = '') {
    console.error(`API Error in ${context}:`, error);
    
    let message = 'An unexpected error occurred';
    
    if (error instanceof APIError) {
        switch (error.status) {
            case 401:
                message = 'Please log in to continue';
                // Redirect to login if not authenticated
                if (window.location.pathname !== '/auth/login') {
                    window.location.href = '/auth/login';
                }
                break;
            case 403:
                message = 'You do not have permission to perform this action';
                break;
            case 404:
                message = 'The requested resource was not found';
                break;
            case 429:
                message = 'Too many requests. Please wait and try again';
                break;
            case 500:
                message = 'Server error. Please try again later';
                break;
            default:
                message = error.message || 'Request failed';
        }
    }
    
    // Show error to user
    showErrorMessage(message);
    
    return { success: false, message };
}

function showErrorMessage(message) {
    // Try to use existing toast/alert system
    if (typeof showToast === 'function') {
        showToast(message, 'error');
    } else if (typeof window !== 'undefined') {
        // Fallback to alert or custom notification
        const alertDiv = document.createElement('div');
        alertDiv.className = 'alert alert-danger alert-dismissible fade show position-fixed';
        alertDiv.style.cssText = 'top: 20px; right: 20px; z-index: 9999; max-width: 400px;';
        alertDiv.innerHTML = `
            <strong>Error:</strong> ${message}
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        `;
        document.body.appendChild(alertDiv);
        
        // Auto remove after 5 seconds
        setTimeout(() => {
            if (alertDiv.parentNode) {
                alertDiv.parentNode.removeChild(alertDiv);
            }
        }, 5000);
    }
}

function showSuccessMessage(message) {
    if (typeof showToast === 'function') {
        showToast(message, 'success');
    } else if (typeof window !== 'undefined') {
        const alertDiv = document.createElement('div');
        alertDiv.className = 'alert alert-success alert-dismissible fade show position-fixed';
        alertDiv.style.cssText = 'top: 20px; right: 20px; z-index: 9999; max-width: 400px;';
        alertDiv.innerHTML = `
            <strong>Success:</strong> ${message}
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        `;
        document.body.appendChild(alertDiv);
        
        setTimeout(() => {
            if (alertDiv.parentNode) {
                alertDiv.parentNode.removeChild(alertDiv);
            }
        }, 3000);
    }
}

// Authentication helper functions
function isAuthenticated() {
    return !!apiClient.getAuthToken();
}

function requireAuth() {
    if (!isAuthenticated()) {
        window.location.href = '/auth/login';
        return false;
    }
    return true;
}

// Export for use in other files
if (typeof module !== 'undefined' && module.exports) {
    module.exports = { apiClient, APIError, handleAPIError, isAuthenticated, requireAuth };
} else if (typeof window !== 'undefined') {
    window.apiClient = apiClient;
    window.APIError = APIError;
    window.handleAPIError = handleAPIError;
    window.showErrorMessage = showErrorMessage;
    window.showSuccessMessage = showSuccessMessage;
    window.isAuthenticated = isAuthenticated;
    window.requireAuth = requireAuth;
}