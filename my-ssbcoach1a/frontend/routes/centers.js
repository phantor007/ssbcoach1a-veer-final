// Frontend Route - Centers
// Express.js routes for SSB centers and selection boards

const express = require('express');
const axios = require('axios');
const { requireAuth } = require('../middleware/auth');
const router = express.Router();

// GET /centers - Browse SSB centers
router.get('/', async (req, res) => {
    try {
        const { service_branch, location, page = 1 } = req.query;
        const limit = 8;
        const skip = (page - 1) * limit;

        // Build query parameters
        const queryParams = {
            limit,
            skip,
            is_active: true
        };

        if (service_branch) queryParams.service_branch = service_branch;
        if (location) queryParams.location = location;

        // Fetch centers from backend
        const centersResponse = await axios.get(`${process.env.API_BASE_URL}/api/centers`, {
            params: queryParams,
            headers: req.user ? { 'Authorization': `Bearer ${req.session.access_token}` } : {}
        });

        const centers = centersResponse.data.data || [];
        const pagination = centersResponse.data.pagination || {};

        res.render('pages/centers/index', {
            title: 'SSB Centers - SSB Coach 1A',
            page: 'centers',
            centers,
            pagination,
            filters: { service_branch, location },
            currentPage: parseInt(page),
            serviceBranches: ['Army', 'Navy', 'Air Force'],
            locations: [
                'Allahabad', 'Dehradun', 'Bhopal', 'Bangalore', 
                'Coimbatore', 'Kapurthala', 'Mysore', 'Varanasi'
            ]
        });

    } catch (error) {
        console.error('Centers page error:', error);
        req.flash('error', 'Unable to load SSB centers. Please try again.');
        
        res.render('pages/centers/index', {
            title: 'SSB Centers - SSB Coach 1A',
            page: 'centers',
            centers: [],
            pagination: {},
            filters: {},
            currentPage: 1,
            serviceBranches: ['Army', 'Navy', 'Air Force'],
            locations: []
        });
    }
});

// GET /centers/:id - View center details
router.get('/:id', async (req, res) => {
    try {
        const centerId = req.params.id;

        // Fetch center details from backend
        const centerResponse = await axios.get(`${process.env.API_BASE_URL}/api/centers/${centerId}`, {
            headers: req.user ? { 'Authorization': `Bearer ${req.session.access_token}` } : {}
        });

        const center = centerResponse.data.data;

        // Fetch center statistics or additional data if available
        let centerStats = null;
        try {
            const statsResponse = await axios.get(`${process.env.API_BASE_URL}/api/centers/${centerId}/stats`);
            centerStats = statsResponse.data.data;
        } catch (statsError) {
            console.log('Could not fetch center stats:', statsError.message);
        }

        res.render('pages/centers/detail', {
            title: `${center.name} - SSB Coach 1A`,
            page: 'centers',
            center,
            centerStats
        });

    } catch (error) {
        console.error('Center detail error:', error);
        
        if (error.status === 404) {
            return res.status(404).render('pages/error', {
                title: 'Center Not Found - SSB Coach 1A',
                page: '404',
                error: {
                    status: 404,
                    message: 'The SSB center you are looking for could not be found.'
                }
            });
        }

        req.flash('error', 'Unable to load center details.');
        res.redirect('/centers');
    }
});

// GET /centers/service/:branch - Browse centers by service branch
router.get('/service/:branch', async (req, res) => {
    try {
        const serviceBranch = req.params.branch;
        const { page = 1 } = req.query;
        const limit = 8;
        const skip = (page - 1) * limit;

        // Fetch centers by service branch from backend
        const centersResponse = await axios.get(`${process.env.API_BASE_URL}/api/centers`, {
            params: {
                service_branch: serviceBranch,
                is_active: true,
                limit,
                skip
            },
            headers: req.user ? { 'Authorization': `Bearer ${req.session.access_token}` } : {}
        });

        const centers = centersResponse.data.data || [];
        const pagination = centersResponse.data.pagination || {};

        res.render('pages/centers/service', {
            title: `${serviceBranch} Centers - SSB Coach 1A`,
            page: 'centers',
            centers,
            serviceBranch,
            pagination,
            currentPage: parseInt(page)
        });

    } catch (error) {
        console.error('Service centers error:', error);
        req.flash('error', 'Unable to load centers for this service.');
        res.redirect('/centers');
    }
});

// GET /centers/location/:location - Browse centers by location
router.get('/location/:location', async (req, res) => {
    try {
        const location = req.params.location;
        const { page = 1 } = req.query;
        const limit = 8;
        const skip = (page - 1) * limit;

        // Fetch centers by location from backend
        const centersResponse = await axios.get(`${process.env.API_BASE_URL}/api/centers`, {
            params: {
                location: location,
                is_active: true,
                limit,
                skip
            },
            headers: req.user ? { 'Authorization': `Bearer ${req.session.access_token}` } : {}
        });

        const centers = centersResponse.data.data || [];
        const pagination = centersResponse.data.pagination || {};

        res.render('pages/centers/location', {
            title: `${location} Centers - SSB Coach 1A`,
            page: 'centers',
            centers,
            location,
            pagination,
            currentPage: parseInt(page)
        });

    } catch (error) {
        console.error('Location centers error:', error);
        req.flash('error', 'Unable to load centers for this location.');
        res.redirect('/centers');
    }
});

// GET /centers/:id/preparation - Center-specific preparation guide
router.get('/:id/preparation', async (req, res) => {
    try {
        const centerId = req.params.id;

        // Fetch center details for preparation guide
        const centerResponse = await axios.get(`${process.env.API_BASE_URL}/api/centers/${centerId}`, {
            headers: req.user ? { 'Authorization': `Bearer ${req.session.access_token}` } : {}
        });

        const center = centerResponse.data.data;

        // Fetch preparation tips specific to this center
        let preparationGuide = null;
        try {
            const guideResponse = await axios.get(`${process.env.API_BASE_URL}/api/centers/${centerId}/preparation-guide`);
            preparationGuide = guideResponse.data.data;
        } catch (guideError) {
            console.log('Could not fetch preparation guide:', guideError.message);
        }

        res.render('pages/centers/preparation', {
            title: `${center.name} Preparation Guide - SSB Coach 1A`,
            page: 'centers',
            center,
            preparationGuide,
            generalTips: [
                'Reach the center 1 day before your reporting date',
                'Carry all required documents in original and photocopy',
                'Maintain physical fitness and practice outdoor activities',
                'Be confident, honest, and maintain a positive attitude',
                'Practice current affairs and general knowledge',
                'Prepare for group discussions and personal interviews'
            ]
        });

    } catch (error) {
        console.error('Center preparation error:', error);
        req.flash('error', 'Unable to load preparation guide.');
        res.redirect(`/centers/${req.params.id}`);
    }
});

// GET /centers/:id/experience - Share/view experiences at the center
router.get('/:id/experience', async (req, res) => {
    try {
        const centerId = req.params.id;
        const { page = 1 } = req.query;
        const limit = 10;
        const skip = (page - 1) * limit;

        // Fetch center details and user experiences
        const [centerResponse, experiencesResponse] = await Promise.all([
            axios.get(`${process.env.API_BASE_URL}/api/centers/${centerId}`),
            axios.get(`${process.env.API_BASE_URL}/api/centers/${centerId}/experiences`, {
                params: { limit, skip }
            }).catch(() => ({ data: { data: [], pagination: {} } }))
        ]);

        const center = centerResponse.data.data;
        const experiences = experiencesResponse.data.data || [];
        const pagination = experiencesResponse.data.pagination || {};

        res.render('pages/centers/experience', {
            title: `${center.name} Experiences - SSB Coach 1A`,
            page: 'centers',
            center,
            experiences,
            pagination,
            currentPage: parseInt(page),
            canShare: !!req.user
        });

    } catch (error) {
        console.error('Center experience error:', error);
        req.flash('error', 'Unable to load center experiences.');
        res.redirect(`/centers/${req.params.id}`);
    }
});

// POST /centers/:id/experience - Share experience at the center (requires authentication)
router.post('/:id/experience', requireAuth, async (req, res) => {
    try {
        const centerId = req.params.id;
        const { title, content, rating, recommendation } = req.body;

        // Submit experience to backend
        const response = await axios.post(`${process.env.API_BASE_URL}/api/centers/${centerId}/experiences`, {
            title,
            content,
            rating: parseInt(rating),
            recommendation,
            user_id: req.user.id
        }, {
            headers: { 'Authorization': `Bearer ${req.session.access_token}` }
        });

        if (response.data.success) {
            req.flash('success', 'Thank you for sharing your experience! It will help other candidates.');
        } else {
            req.flash('error', 'Unable to submit your experience. Please try again.');
        }

        res.redirect(`/centers/${centerId}/experience`);

    } catch (error) {
        console.error('Share experience error:', error);
        const errorMessage = error.response?.data?.message || 'Unable to share experience.';
        req.flash('error', errorMessage);
        res.redirect(`/centers/${req.params.id}/experience`);
    }
});

// GET /centers/map - Interactive map view of all centers
router.get('/map', async (req, res) => {
    try {
        // Fetch all active centers for map display
        const centersResponse = await axios.get(`${process.env.API_BASE_URL}/api/centers`, {
            params: {
                is_active: true,
                limit: 100 // Get all centers for map
            },
            headers: req.user ? { 'Authorization': `Bearer ${req.session.access_token}` } : {}
        });

        const centers = centersResponse.data.data || [];

        res.render('pages/centers/map', {
            title: 'SSB Centers Map - SSB Coach 1A',
            page: 'centers',
            centers,
            centersJson: JSON.stringify(centers) // For JavaScript map initialization
        });

    } catch (error) {
        console.error('Centers map error:', error);
        req.flash('error', 'Unable to load centers map.');
        res.redirect('/centers');
    }
});

module.exports = router;