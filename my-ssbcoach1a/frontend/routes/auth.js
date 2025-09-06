// SSB Coach 1A Frontend - Authentication Routes
// Login, registration, and authentication handling

const express = require('express');
const axios = require('axios');
const { body, validationResult } = require('express-validator');
const router = express.Router();

const { redirectIfAuthenticated, makeAuthenticatedRequest } = require('../middleware/auth');

// GET /auth/login - Show login page
router.get('/login', redirectIfAuthenticated, (req, res) => {
    res.render('pages/auth/login', {
        title: 'Sign In - SSB Coach 1A',
        page: 'login',
        formData: null,
        errors: null
    });
});

// POST /auth/login - Handle login form submission
router.post('/login', [
    redirectIfAuthenticated,
    // Validation middleware
    body('email')
        .isEmail()
        .normalizeEmail()
        .withMessage('Please enter a valid email address'),
    body('password')
        .isLength({ min: 1 })
        .withMessage('Password is required')
], async (req, res) => {
    try {
        // Check for validation errors
        const errors = validationResult(req);
        if (!errors.isEmpty()) {
            return res.render('pages/auth/login', {
                title: 'Sign In - SSB Coach 1A',
                page: 'login',
                formData: req.body,
                errors: errors.array()
            });
        }

        const { email, password, remember } = req.body;

        // Make login request to backend
        const response = await axios.post(`${process.env.API_BASE_URL}/api/auth/login`, {
            email,
            password
        }, {
            timeout: 10000
        });

        if (response.data.success) {
            const { user, tokens } = response.data.data;
            
            // Store tokens in session
            req.session.access_token = tokens.access_token;
            req.session.refresh_token = tokens.refresh_token;
            req.session.user = user;
            
            // Set session expiry based on remember me
            if (remember) {
                req.session.cookie.maxAge = 7 * 24 * 60 * 60 * 1000; // 7 days
            }

            req.flash('success', `Welcome back, ${user.first_name}!`);
            
            // Redirect to intended page or dashboard
            const redirectTo = req.session.returnTo || '/dashboard';
            delete req.session.returnTo;
            
            res.redirect(redirectTo);
            
        } else {
            throw new Error(response.data.message || 'Login failed');
        }

    } catch (error) {
        console.error('Login error:', error);
        
        let errorMessage = 'Login failed. Please try again.';
        if (error.response && error.response.data) {
            errorMessage = error.response.data.detail || error.response.data.message || errorMessage;
        }

        res.render('pages/auth/login', {
            title: 'Sign In - SSB Coach 1A',
            page: 'login',
            formData: req.body,
            errors: [{ msg: errorMessage }]
        });
    }
});

// GET /auth/register - Show registration page
router.get('/register', redirectIfAuthenticated, (req, res) => {
    res.render('pages/auth/register', {
        title: 'Create Account - SSB Coach 1A',
        page: 'register',
        formData: null,
        errors: null
    });
});

// POST /auth/register - Handle registration form submission
router.post('/register', [
    redirectIfAuthenticated,
    // Validation middleware
    body('first_name')
        .trim()
        .isLength({ min: 2, max: 50 })
        .withMessage('First name must be between 2 and 50 characters'),
    body('last_name')
        .trim()
        .isLength({ min: 2, max: 50 })
        .withMessage('Last name must be between 2 and 50 characters'),
    body('username')
        .trim()
        .isLength({ min: 3, max: 30 })
        .matches(/^[a-zA-Z0-9_]+$/)
        .withMessage('Username must be 3-30 characters and contain only letters, numbers, and underscores'),
    body('email')
        .isEmail()
        .normalizeEmail()
        .withMessage('Please enter a valid email address'),
    body('password')
        .isLength({ min: 8 })
        .withMessage('Password must be at least 8 characters long')
        .matches(/^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)/)
        .withMessage('Password must contain at least one uppercase letter, one lowercase letter, and one number'),
    body('confirm_password')
        .custom((value, { req }) => {
            if (value !== req.body.password) {
                throw new Error('Password confirmation does not match');
            }
            return true;
        }),
    body('phone')
        .optional()
        .isMobilePhone('en-IN')
        .withMessage('Please enter a valid Indian phone number'),
    body('terms')
        .equals('on')
        .withMessage('You must accept the Terms of Service')
], async (req, res) => {
    try {
        // Check for validation errors
        const errors = validationResult(req);
        if (!errors.isEmpty()) {
            return res.render('pages/auth/register', {
                title: 'Create Account - SSB Coach 1A',
                page: 'register',
                formData: req.body,
                errors: errors.array()
            });
        }

        const { first_name, last_name, username, email, password, phone, date_of_birth } = req.body;

        // Make registration request to backend
        const response = await axios.post(`${process.env.API_BASE_URL}/api/auth/register`, {
            first_name,
            last_name,
            username,
            email,
            password,
            phone: phone || null,
            date_of_birth: date_of_birth || null
        }, {
            timeout: 10000
        });

        if (response.data.success) {
            const { user, tokens } = response.data.data;
            
            // Store tokens in session
            req.session.access_token = tokens.access_token;
            req.session.refresh_token = tokens.refresh_token;
            req.session.user = user;

            req.flash('success', `Welcome to SSB Coach 1A, ${user.first_name}! Your account has been created successfully.`);
            res.redirect('/dashboard');
            
        } else {
            throw new Error(response.data.message || 'Registration failed');
        }

    } catch (error) {
        console.error('Registration error:', error);
        
        let errorMessage = 'Registration failed. Please try again.';
        if (error.response && error.response.data) {
            errorMessage = error.response.data.detail || error.response.data.message || errorMessage;
        }

        res.render('pages/auth/register', {
            title: 'Create Account - SSB Coach 1A',
            page: 'register',
            formData: req.body,
            errors: [{ msg: errorMessage }]
        });
    }
});

// GET /auth/logout - Handle logout
router.get('/logout', async (req, res) => {
    try {
        // Optional: Notify backend about logout
        if (req.session.access_token) {
            try {
                await axios.post(`${process.env.API_BASE_URL}/api/auth/logout`, {}, {
                    headers: {
                        'Authorization': `Bearer ${req.session.access_token}`
                    },
                    timeout: 5000
                });
            } catch (logoutError) {
                console.log('Backend logout notification failed:', logoutError.message);
            }
        }

        // Clear session
        req.session.destroy((err) => {
            if (err) {
                console.error('Session destruction error:', err);
            }
            res.clearCookie('connect.sid');
            req.flash('success', 'You have been logged out successfully.');
            res.redirect('/');
        });

    } catch (error) {
        console.error('Logout error:', error);
        req.flash('success', 'You have been logged out successfully.');
        res.redirect('/');
    }
});

// GET /auth/forgot-password - Show forgot password page
router.get('/forgot-password', redirectIfAuthenticated, (req, res) => {
    res.render('pages/auth/forgot-password', {
        title: 'Forgot Password - SSB Coach 1A',
        page: 'forgot-password',
        formData: null,
        errors: null
    });
});

// POST /auth/forgot-password - Handle forgot password form submission
router.post('/forgot-password', [
    redirectIfAuthenticated,
    body('email')
        .isEmail()
        .normalizeEmail()
        .withMessage('Please enter a valid email address')
], async (req, res) => {
    try {
        // Check for validation errors
        const errors = validationResult(req);
        if (!errors.isEmpty()) {
            return res.render('pages/auth/forgot-password', {
                title: 'Forgot Password - SSB Coach 1A',
                page: 'forgot-password',
                formData: req.body,
                errors: errors.array()
            });
        }

        const { email } = req.body;

        // Make forgot password request to backend
        await axios.post(`${process.env.API_BASE_URL}/api/auth/forgot-password`, {
            email
        }, {
            timeout: 10000
        });

        req.flash('success', 'If your email is registered, you will receive password reset instructions shortly.');
        res.redirect('/auth/login');

    } catch (error) {
        console.error('Forgot password error:', error);
        req.flash('success', 'If your email is registered, you will receive password reset instructions shortly.');
        res.redirect('/auth/login');
    }
});

// GET /auth/verify-email/:token - Verify email address
router.get('/verify-email/:token', async (req, res) => {
    try {
        const { token } = req.params;

        // Make email verification request to backend
        const response = await axios.post(`${process.env.API_BASE_URL}/api/auth/verify-email`, {
            token
        });

        if (response.data.success) {
            req.flash('success', 'Your email has been verified successfully! You can now access all features.');
        } else {
            req.flash('error', 'Email verification failed. The link may have expired.');
        }

    } catch (error) {
        console.error('Email verification error:', error);
        req.flash('error', 'Email verification failed. The link may have expired or is invalid.');
    }

    res.redirect('/auth/login');
});

// API endpoint for checking username availability
router.get('/api/check-username/:username', async (req, res) => {
    try {
        const { username } = req.params;

        // Simple validation
        if (!username || username.length < 3) {
            return res.json({
                available: false,
                message: 'Username must be at least 3 characters'
            });
        }

        // Check with backend (simplified - in real implementation, backend would have this endpoint)
        const response = await axios.get(`${process.env.API_BASE_URL}/api/users/check-username/${username}`);
        
        res.json({
            available: response.data.available,
            message: response.data.message
        });

    } catch (error) {
        // If backend endpoint doesn't exist, return available for now
        res.json({
            available: true,
            message: 'Username is available'
        });
    }
});

// API endpoint for checking email availability
router.get('/api/check-email/:email', async (req, res) => {
    try {
        const { email } = req.params;

        // Simple validation
        const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
        if (!emailRegex.test(email)) {
            return res.json({
                available: false,
                message: 'Please enter a valid email address'
            });
        }

        // Check with backend (simplified - in real implementation, backend would have this endpoint)
        const response = await axios.get(`${process.env.API_BASE_URL}/api/users/check-email/${email}`);
        
        res.json({
            available: response.data.available,
            message: response.data.message
        });

    } catch (error) {
        // If backend endpoint doesn't exist, return available for now
        res.json({
            available: true,
            message: 'Email is available'
        });
    }
});

module.exports = router;