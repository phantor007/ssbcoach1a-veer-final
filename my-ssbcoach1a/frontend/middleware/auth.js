// SSB Coach 1A Frontend - Authentication Middleware
// User authentication and session management

const jwt = require('jsonwebtoken');
const axios = require('axios');

// Middleware to attach user information to requests
const attachUser = async (req, res, next) => {
    try {
        // Check if user has access token in session
        const accessToken = req.session.access_token;
        
        if (!accessToken) {
            req.user = null;
            return next();
        }

        // Verify token and get user info
        try {
            const response = await axios.get(`${process.env.API_BASE_URL}/api/auth/me`, {
                headers: {
                    'Authorization': `Bearer ${accessToken}`
                },
                timeout: 5000
            });

            if (response.data.success) {
                req.user = response.data.data;
                req.session.user = response.data.data; // Update session
            } else {
                req.user = null;
                req.session.access_token = null;
                req.session.refresh_token = null;
            }

        } catch (error) {
            // Token might be expired, try to refresh
            if (req.session.refresh_token) {
                try {
                    const refreshResponse = await axios.post(`${process.env.API_BASE_URL}/api/auth/refresh`, {
                        refresh_token: req.session.refresh_token
                    });

                    if (refreshResponse.data.success) {
                        // Update tokens in session
                        req.session.access_token = refreshResponse.data.data.access_token;
                        req.session.refresh_token = refreshResponse.data.data.refresh_token;
                        
                        // Get user info with new token
                        const userResponse = await axios.get(`${process.env.API_BASE_URL}/api/auth/me`, {
                            headers: {
                                'Authorization': `Bearer ${refreshResponse.data.data.access_token}`
                            }
                        });

                        if (userResponse.data.success) {
                            req.user = userResponse.data.data;
                            req.session.user = userResponse.data.data;
                        } else {
                            req.user = null;
                        }
                    } else {
                        req.user = null;
                        req.session.access_token = null;
                        req.session.refresh_token = null;
                    }
                } catch (refreshError) {
                    req.user = null;
                    req.session.access_token = null;
                    req.session.refresh_token = null;
                }
            } else {
                req.user = null;
                req.session.access_token = null;
            }
        }

        next();

    } catch (error) {
        console.error('Attach user middleware error:', error);
        req.user = null;
        next();
    }
};

// Middleware to require authentication
const requireAuth = (req, res, next) => {
    if (!req.user) {
        req.flash('error', 'Please log in to access this page.');
        return res.redirect('/auth/login');
    }
    next();
};

// Middleware to require admin access
const requireAdmin = (req, res, next) => {
    if (!req.user) {
        req.flash('error', 'Please log in to access this page.');
        return res.redirect('/auth/login');
    }

    if (!['admin', 'super_admin'].includes(req.user.role)) {
        req.flash('error', 'You do not have permission to access this page.');
        return res.redirect('/dashboard');
    }

    next();
};

// Middleware to require premium access
const requirePremium = (req, res, next) => {
    if (!req.user) {
        req.flash('error', 'Please log in to access this page.');
        return res.redirect('/auth/login');
    }

    const isPremium = req.user.role.includes('premium') || 
                     ['admin', 'super_admin'].includes(req.user.role);

    if (!isPremium) {
        req.flash('error', 'This feature requires a Premium membership.');
        return res.redirect('/pricing');
    }

    next();
};

// Middleware to redirect authenticated users away from auth pages
const redirectIfAuthenticated = (req, res, next) => {
    if (req.user) {
        return res.redirect('/dashboard');
    }
    next();
};

// Middleware to check if user owns resource or is admin
const requireOwnershipOrAdmin = (resourceParam = 'id') => {
    return (req, res, next) => {
        if (!req.user) {
            req.flash('error', 'Please log in to access this page.');
            return res.redirect('/auth/login');
        }

        const resourceId = req.params[resourceParam];
        const isOwner = req.user.id === resourceId;
        const isAdmin = ['admin', 'super_admin'].includes(req.user.role);

        if (!isOwner && !isAdmin) {
            req.flash('error', 'You do not have permission to access this resource.');
            return res.redirect('/dashboard');
        }

        next();
    };
};

// Middleware to set authentication headers for API requests
const setApiHeaders = (req, res, next) => {
    if (req.user && req.session.access_token) {
        req.apiHeaders = {
            'Authorization': `Bearer ${req.session.access_token}`,
            'Content-Type': 'application/json'
        };
    } else {
        req.apiHeaders = {
            'Content-Type': 'application/json'
        };
    }
    next();
};

// Utility function to make authenticated API requests
const makeAuthenticatedRequest = async (req, method, url, data = null) => {
    try {
        const config = {
            method: method.toLowerCase(),
            url: `${process.env.API_BASE_URL}${url}`,
            headers: req.apiHeaders || {
                'Content-Type': 'application/json'
            },
            timeout: 10000
        };

        if (data && ['post', 'put', 'patch'].includes(method.toLowerCase())) {
            config.data = data;
        }

        const response = await axios(config);
        return response.data;

    } catch (error) {
        console.error(`API request error (${method} ${url}):`, error.message);
        
        if (error.response) {
            return {
                success: false,
                message: error.response.data?.message || 'API request failed',
                status: error.response.status
            };
        }

        return {
            success: false,
            message: 'Unable to connect to backend service',
            status: 503
        };
    }
};

// Middleware to handle session expiration gracefully
const handleSessionExpiration = (req, res, next) => {
    // Check if session is about to expire
    if (req.session && req.session.cookie) {
        const timeUntilExpiry = req.session.cookie.maxAge;
        
        // If less than 5 minutes remaining, try to refresh
        if (timeUntilExpiry < 5 * 60 * 1000 && req.session.refresh_token) {
            // Refresh token in background (non-blocking)
            setImmediate(async () => {
                try {
                    const refreshResponse = await axios.post(`${process.env.API_BASE_URL}/api/auth/refresh`, {
                        refresh_token: req.session.refresh_token
                    });

                    if (refreshResponse.data.success) {
                        req.session.access_token = refreshResponse.data.data.access_token;
                        req.session.refresh_token = refreshResponse.data.data.refresh_token;
                    }
                } catch (error) {
                    console.log('Background token refresh failed:', error.message);
                }
            });
        }
    }
    
    next();
};

// Export all middleware functions
module.exports = {
    attachUser,
    requireAuth,
    requireAdmin,
    requirePremium,
    redirectIfAuthenticated,
    requireOwnershipOrAdmin,
    setApiHeaders,
    makeAuthenticatedRequest,
    handleSessionExpiration
};