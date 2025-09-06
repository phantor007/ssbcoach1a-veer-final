// Frontend Route - Coaches
// Express.js routes for expert coaches and coaching sessions

const express = require('express');
const axios = require('axios');
const { requireAuth, requirePremium } = require('../middleware/auth');
const router = express.Router();

// GET /coaches - Browse expert coaches
router.get('/', async (req, res) => {
    try {
        const { service_branch, specialization, page = 1 } = req.query;
        const limit = 8;
        const skip = (page - 1) * limit;

        // Build query parameters
        const queryParams = {
            limit,
            skip,
            is_active: true
        };

        if (service_branch) queryParams.service_branch = service_branch;
        if (specialization) queryParams.specialization = specialization;

        // Fetch coaches from backend
        const coachesResponse = await axios.get(`${process.env.API_BASE_URL}/api/coaches`, {
            params: queryParams,
            headers: req.user ? { 'Authorization': `Bearer ${req.session.access_token}` } : {}
        });

        const coaches = coachesResponse.data.data || [];
        const pagination = coachesResponse.data.pagination || {};

        res.render('pages/coaches/index', {
            title: 'Expert Coaches - SSB Coach 1A',
            page: 'coaches',
            coaches,
            pagination,
            filters: { service_branch, specialization },
            currentPage: parseInt(page),
            serviceBranches: ['Army', 'Navy', 'Air Force'],
            specializations: [
                'Leadership Development',
                'Psychology & Personality',
                'Intelligence Rating',
                'Group Tasks',
                'Personal Interview'
            ]
        });

    } catch (error) {
        console.error('Coaches page error:', error);
        req.flash('error', 'Unable to load coaches. Please try again.');
        
        res.render('pages/coaches/index', {
            title: 'Expert Coaches - SSB Coach 1A',
            page: 'coaches',
            coaches: [],
            pagination: {},
            filters: {},
            currentPage: 1,
            serviceBranches: ['Army', 'Navy', 'Air Force'],
            specializations: []
        });
    }
});

// GET /coaches/:id - View coach profile
router.get('/:id', async (req, res) => {
    try {
        const coachId = req.params.id;

        // Fetch coach details from backend
        const coachResponse = await axios.get(`${process.env.API_BASE_URL}/api/coaches/${coachId}`, {
            headers: req.user ? { 'Authorization': `Bearer ${req.session.access_token}` } : {}
        });

        const coach = coachResponse.data.data;

        // Fetch coach's reviews/testimonials if available
        let reviews = [];
        try {
            const reviewsResponse = await axios.get(`${process.env.API_BASE_URL}/api/coaches/${coachId}/reviews`, {
                params: { limit: 5 }
            });
            reviews = reviewsResponse.data.data || [];
        } catch (reviewError) {
            console.log('Could not fetch coach reviews:', reviewError.message);
        }

        res.render('pages/coaches/profile', {
            title: `${coach.name} - SSB Coach 1A`,
            page: 'coaches',
            coach,
            reviews,
            canBook: req.user && (req.user.role.includes('premium') || coach.pricing?.individual_session <= 0)
        });

    } catch (error) {
        console.error('Coach profile error:', error);
        
        if (error.status === 404) {
            return res.status(404).render('pages/error', {
                title: 'Coach Not Found - SSB Coach 1A',
                page: '404',
                error: {
                    status: 404,
                    message: 'The coach you are looking for could not be found.'
                }
            });
        }

        req.flash('error', 'Unable to load coach profile.');
        res.redirect('/coaches');
    }
});

// GET /coaches/:id/book - Book session with coach (requires authentication)
router.get('/:id/book', requireAuth, async (req, res) => {
    try {
        const coachId = req.params.id;

        // Fetch coach details for booking form
        const coachResponse = await axios.get(`${process.env.API_BASE_URL}/api/coaches/${coachId}`, {
            headers: { 'Authorization': `Bearer ${req.session.access_token}` }
        });

        const coach = coachResponse.data.data;

        // Check if user can book this coach
        const isPremium = req.user.role.includes('premium') || req.user.role.includes('admin');
        if (!isPremium && coach.pricing?.individual_session > 0) {
            req.flash('error', 'Premium membership required to book coaching sessions.');
            return res.redirect('/pricing');
        }

        res.render('pages/coaches/book', {
            title: `Book Session with ${coach.name} - SSB Coach 1A`,
            page: 'coaches',
            coach,
            errors: [],
            formData: {}
        });

    } catch (error) {
        console.error('Coach booking page error:', error);
        req.flash('error', 'Unable to load booking page.');
        res.redirect(`/coaches/${req.params.id}`);
    }
});

// POST /coaches/:id/book - Submit booking request
router.post('/:id/book', requireAuth, async (req, res) => {
    try {
        const coachId = req.params.id;
        const { session_type, preferred_date, preferred_time, duration, topic, message } = req.body;

        // Submit booking request to backend
        const response = await axios.post(`${process.env.API_BASE_URL}/api/coaches/${coachId}/book`, {
            session_type,
            preferred_date,
            preferred_time,
            duration: parseInt(duration),
            topic,
            message,
            user_id: req.user.id
        }, {
            headers: { 'Authorization': `Bearer ${req.session.access_token}` }
        });

        if (response.data.success) {
            req.flash('success', 'Booking request submitted successfully! The coach will contact you soon.');
            res.redirect('/dashboard/sessions');
        } else {
            req.flash('error', 'Unable to submit booking request. Please try again.');
            res.redirect(`/coaches/${coachId}/book`);
        }

    } catch (error) {
        console.error('Coach booking error:', error);
        
        const errorMessage = error.response?.data?.message || 'Unable to submit booking request.';
        
        // Get coach details for re-rendering the form
        try {
            const coachResponse = await axios.get(`${process.env.API_BASE_URL}/api/coaches/${req.params.id}`, {
                headers: { 'Authorization': `Bearer ${req.session.access_token}` }
            });

            res.render('pages/coaches/book', {
                title: `Book Session - SSB Coach 1A`,
                page: 'coaches',
                coach: coachResponse.data.data,
                errors: [{ msg: errorMessage }],
                formData: req.body
            });

        } catch (coachError) {
            req.flash('error', errorMessage);
            res.redirect('/coaches');
        }
    }
});

// GET /coaches/featured - Featured coaches
router.get('/featured', async (req, res) => {
    try {
        // Fetch featured coaches from backend
        const coachesResponse = await axios.get(`${process.env.API_BASE_URL}/api/coaches`, {
            params: {
                is_featured: true,
                limit: 6
            },
            headers: req.user ? { 'Authorization': `Bearer ${req.session.access_token}` } : {}
        });

        const coaches = coachesResponse.data.data || [];

        res.render('pages/coaches/featured', {
            title: 'Featured Coaches - SSB Coach 1A',
            page: 'coaches',
            coaches
        });

    } catch (error) {
        console.error('Featured coaches error:', error);
        req.flash('error', 'Unable to load featured coaches.');
        res.redirect('/coaches');
    }
});

// GET /coaches/service/:branch - Browse coaches by service branch
router.get('/service/:branch', async (req, res) => {
    try {
        const serviceBranch = req.params.branch;
        const { page = 1 } = req.query;
        const limit = 8;
        const skip = (page - 1) * limit;

        // Fetch coaches by service branch from backend
        const coachesResponse = await axios.get(`${process.env.API_BASE_URL}/api/coaches`, {
            params: {
                service_branch: serviceBranch,
                is_active: true,
                limit,
                skip
            },
            headers: req.user ? { 'Authorization': `Bearer ${req.session.access_token}` } : {}
        });

        const coaches = coachesResponse.data.data || [];
        const pagination = coachesResponse.data.pagination || {};

        res.render('pages/coaches/service', {
            title: `${serviceBranch} Coaches - SSB Coach 1A`,
            page: 'coaches',
            coaches,
            serviceBranch,
            pagination,
            currentPage: parseInt(page)
        });

    } catch (error) {
        console.error('Service coaches error:', error);
        req.flash('error', 'Unable to load coaches for this service.');
        res.redirect('/coaches');
    }
});

// GET /coaches/:id/reviews - View all reviews for a coach
router.get('/:id/reviews', async (req, res) => {
    try {
        const coachId = req.params.id;
        const { page = 1 } = req.query;
        const limit = 10;
        const skip = (page - 1) * limit;

        // Fetch coach details and reviews
        const [coachResponse, reviewsResponse] = await Promise.all([
            axios.get(`${process.env.API_BASE_URL}/api/coaches/${coachId}`),
            axios.get(`${process.env.API_BASE_URL}/api/coaches/${coachId}/reviews`, {
                params: { limit, skip }
            })
        ]);

        const coach = coachResponse.data.data;
        const reviews = reviewsResponse.data.data || [];
        const pagination = reviewsResponse.data.pagination || {};

        res.render('pages/coaches/reviews', {
            title: `${coach.name} Reviews - SSB Coach 1A`,
            page: 'coaches',
            coach,
            reviews,
            pagination,
            currentPage: parseInt(page)
        });

    } catch (error) {
        console.error('Coach reviews error:', error);
        req.flash('error', 'Unable to load coach reviews.');
        res.redirect(`/coaches/${req.params.id}`);
    }
});

module.exports = router;