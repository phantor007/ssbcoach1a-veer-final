// Frontend Route - Tests
// Express.js routes for practice tests and test management

const express = require('express');
const axios = require('axios');
const { requireAuth, requirePremium } = require('../middleware/auth');
const router = express.Router();

// GET /tests - Browse available tests
router.get('/', async (req, res) => {
    try {
        const { type, difficulty, page = 1 } = req.query;
        const limit = 12;
        const skip = (page - 1) * limit;

        // Build query parameters
        const queryParams = {
            limit,
            skip,
            user_accessible: true
        };

        if (type) queryParams.type = type;
        if (difficulty) queryParams.difficulty = difficulty;

        // Fetch tests from backend
        const testsResponse = await axios.get(`${process.env.API_BASE_URL}/api/tests`, {
            params: queryParams,
            headers: req.user ? { 'Authorization': `Bearer ${req.session.access_token}` } : {}
        });

        const tests = testsResponse.data.data || [];
        const pagination = testsResponse.data.pagination || {};

        res.render('pages/tests/index', {
            title: 'Practice Tests - SSB Coach 1A',
            page: 'tests',
            tests,
            pagination,
            filters: { type, difficulty },
            currentPage: parseInt(page)
        });

    } catch (error) {
        console.error('Tests page error:', error);
        req.flash('error', 'Unable to load tests. Please try again.');
        
        res.render('pages/tests/index', {
            title: 'Practice Tests - SSB Coach 1A',
            page: 'tests',
            tests: [],
            pagination: {},
            filters: {},
            currentPage: 1
        });
    }
});

// GET /tests/:id - View test details
router.get('/:id', async (req, res) => {
    try {
        const testId = req.params.id;

        // Fetch test details from backend
        const testResponse = await axios.get(`${process.env.API_BASE_URL}/api/tests/${testId}`, {
            headers: req.user ? { 'Authorization': `Bearer ${req.session.access_token}` } : {}
        });

        const test = testResponse.data.data;

        // If user is logged in, check if they have attempted this test
        let userAttempts = [];
        if (req.user) {
            try {
                const attemptsResponse = await axios.get(`${process.env.API_BASE_URL}/api/users/${req.user.id}/test-attempts?test_id=${testId}`, {
                    headers: { 'Authorization': `Bearer ${req.session.access_token}` }
                });
                userAttempts = attemptsResponse.data.data || [];
            } catch (attemptError) {
                console.log('Could not fetch user attempts:', attemptError.message);
            }
        }

        res.render('pages/tests/detail', {
            title: `${test.title} - SSB Coach 1A`,
            page: 'tests',
            test,
            userAttempts,
            canAttempt: !req.user || (!test.is_premium || (req.user.role.includes('premium')))
        });

    } catch (error) {
        console.error('Test detail error:', error);
        
        if (error.status === 404) {
            return res.status(404).render('pages/error', {
                title: 'Test Not Found - SSB Coach 1A',
                page: '404',
                error: {
                    status: 404,
                    message: 'The test you are looking for could not be found.'
                }
            });
        }

        req.flash('error', 'Unable to load test details.');
        res.redirect('/tests');
    }
});

// GET /tests/:id/start - Start a test (requires authentication)
router.get('/:id/start', requireAuth, async (req, res) => {
    try {
        const testId = req.params.id;

        // Start test via backend API
        const response = await axios.post(`${process.env.API_BASE_URL}/api/tests/${testId}/start`, {}, {
            headers: { 'Authorization': `Bearer ${req.session.access_token}` }
        });

        const testAttempt = response.data.data;

        res.render('pages/tests/take', {
            title: 'Taking Test - SSB Coach 1A',
            page: 'test-taking',
            testAttempt,
            test: testAttempt.test_details
        });

    } catch (error) {
        console.error('Start test error:', error);
        
        const errorMessage = error.response?.data?.message || 'Unable to start test. Please try again.';
        req.flash('error', errorMessage);
        
        res.redirect(`/tests/${req.params.id}`);
    }
});

// POST /tests/:id/submit - Submit test answers (requires authentication)
router.post('/:id/submit', requireAuth, async (req, res) => {
    try {
        const testId = req.params.id;
        const { answers, time_taken } = req.body;

        // Submit test via backend API
        const response = await axios.post(`${process.env.API_BASE_URL}/api/tests/${testId}/submit`, {
            answers: JSON.parse(answers || '{}'),
            time_taken: parseInt(time_taken || 0)
        }, {
            headers: { 'Authorization': `Bearer ${req.session.access_token}` }
        });

        const result = response.data.data;

        res.render('pages/tests/result', {
            title: 'Test Results - SSB Coach 1A',
            page: 'test-result',
            result,
            test: result.test_details
        });

    } catch (error) {
        console.error('Submit test error:', error);
        
        const errorMessage = error.response?.data?.message || 'Unable to submit test. Please try again.';
        req.flash('error', errorMessage);
        
        res.redirect(`/tests/${req.params.id}`);
    }
});

// GET /tests/:id/results/:attemptId - View test result details
router.get('/:id/results/:attemptId', requireAuth, async (req, res) => {
    try {
        const { id: testId, attemptId } = req.params;

        // Fetch test attempt details from backend
        const response = await axios.get(`${process.env.API_BASE_URL}/api/test-attempts/${attemptId}`, {
            headers: { 'Authorization': `Bearer ${req.session.access_token}` }
        });

        const attempt = response.data.data;

        // Verify this attempt belongs to the current user
        if (attempt.user_id !== req.user.id && !['admin', 'super_admin'].includes(req.user.role)) {
            req.flash('error', 'You are not authorized to view this result.');
            return res.redirect('/dashboard/tests');
        }

        res.render('pages/tests/result-detail', {
            title: 'Detailed Results - SSB Coach 1A',
            page: 'test-result',
            attempt,
            test: attempt.test_details
        });

    } catch (error) {
        console.error('Test result detail error:', error);
        
        if (error.status === 404) {
            req.flash('error', 'Test result not found.');
        } else {
            req.flash('error', 'Unable to load test results.');
        }
        
        res.redirect('/dashboard/tests');
    }
});

// GET /tests/categories/:category - Browse tests by category
router.get('/categories/:category', async (req, res) => {
    try {
        const category = req.params.category;
        const { page = 1 } = req.query;
        const limit = 12;
        const skip = (page - 1) * limit;

        // Fetch tests by category from backend
        const testsResponse = await axios.get(`${process.env.API_BASE_URL}/api/tests`, {
            params: {
                category,
                limit,
                skip,
                user_accessible: true
            },
            headers: req.user ? { 'Authorization': `Bearer ${req.session.access_token}` } : {}
        });

        const tests = testsResponse.data.data || [];
        const pagination = testsResponse.data.pagination || {};

        res.render('pages/tests/category', {
            title: `${category} Tests - SSB Coach 1A`,
            page: 'tests',
            tests,
            category,
            pagination,
            currentPage: parseInt(page)
        });

    } catch (error) {
        console.error('Category tests error:', error);
        req.flash('error', 'Unable to load category tests.');
        res.redirect('/tests');
    }
});

// GET /tests/premium - Premium tests (requires premium access)
router.get('/premium', requireAuth, requirePremium, async (req, res) => {
    try {
        const { page = 1 } = req.query;
        const limit = 12;
        const skip = (page - 1) * limit;

        // Fetch premium tests from backend
        const testsResponse = await axios.get(`${process.env.API_BASE_URL}/api/tests`, {
            params: {
                is_premium: true,
                limit,
                skip
            },
            headers: { 'Authorization': `Bearer ${req.session.access_token}` }
        });

        const tests = testsResponse.data.data || [];
        const pagination = testsResponse.data.pagination || {};

        res.render('pages/tests/premium', {
            title: 'Premium Tests - SSB Coach 1A',
            page: 'tests',
            tests,
            pagination,
            currentPage: parseInt(page)
        });

    } catch (error) {
        console.error('Premium tests error:', error);
        req.flash('error', 'Unable to load premium tests.');
        res.redirect('/tests');
    }
});

module.exports = router;