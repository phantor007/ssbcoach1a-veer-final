// SSB Coach 1A Frontend - Dashboard Routes
// User dashboard with statistics, recent activity, and quick actions

const express = require('express');
const router = express.Router();
const { apiClient } = require('../utils/apiClient');

// GET /dashboard - Main dashboard page
router.get('/', async (req, res) => {
    try {
        const user = req.user;
        
        // Fetch user statistics
        let userStats = {
            tests_taken: 0,
            tests_completed: 0,
            average_score: 0,
            total_study_time: 0,
            points: 0,
            level: 1,
            badges: [],
            streak_days: 0
        };

        try {
            const statsResponse = await apiClient.getUserStats(req, user.id);
            if (statsResponse.success) {
                userStats = statsResponse.data;
            }
        } catch (error) {
            console.log('Could not fetch user stats, using defaults');
        }

        // Fetch recent test attempts
        let recentAttempts = [];
        try {
            const attemptsResponse = await apiClient.getUserTestAttempts(req, user.id, { limit: 5 });
            if (attemptsResponse.success) {
                recentAttempts = attemptsResponse.data;
            }
        } catch (error) {
            console.log('Could not fetch recent test attempts');
        }

        // Fetch recommended tests
        let recommendedTests = [];
        try {
            const testsResponse = await apiClient.getTests(req, { limit: 3, is_featured: true });
            if (testsResponse.success) {
                recommendedTests = testsResponse.data;
            }
        } catch (error) {
            console.log('Could not fetch recommended tests');
        }

        // Fetch upcoming coach sessions (mock data for now)
        const upcomingSessions = [
            {
                coach_name: "Col. Rajesh Verma",
                session_type: "Mock Interview",
                date: "2025-09-10",
                time: "14:00",
                status: "confirmed"
            }
        ];

        // Calculate progress and insights
        const insights = generateUserInsights(userStats, recentAttempts);

        res.render('pages/dashboard/index', {
            title: `Dashboard - ${user.first_name}'s SSB Preparation`,
            page: 'dashboard',
            user,
            userStats,
            recentAttempts,
            recommendedTests,
            upcomingSessions,
            insights
        });

    } catch (error) {
        console.error('Dashboard error:', error);
        req.flash('error', 'Unable to load dashboard. Please try again.');
        res.redirect('/');
    }
});

// GET /dashboard/profile - User profile page
router.get('/profile', async (req, res) => {
    try {
        const user = req.user;
        
        // Fetch complete user profile
        let userProfile = user;
        try {
            const profileResponse = await apiClient.getUser(req, user.id);
            if (profileResponse.success) {
                userProfile = profileResponse.data;
            }
        } catch (error) {
            console.log('Could not fetch complete profile, using session data');
        }

        res.render('pages/dashboard/profile', {
            title: 'My Profile - SSB Coach 1A',
            page: 'dashboard',
            subpage: 'profile',
            user,
            userProfile
        });

    } catch (error) {
        console.error('Profile page error:', error);
        req.flash('error', 'Unable to load profile. Please try again.');
        res.redirect('/dashboard');
    }
});

// POST /dashboard/profile - Update user profile
router.post('/profile', async (req, res) => {
    try {
        const user = req.user;
        const { first_name, last_name, phone, date_of_birth, bio } = req.body;

        // Validate input
        if (!first_name || !last_name) {
            req.flash('error', 'First name and last name are required.');
            return res.redirect('/dashboard/profile');
        }

        // Update profile via API
        const updateData = {
            first_name,
            last_name,
            phone: phone || null,
            date_of_birth: date_of_birth || null,
            bio: bio || null
        };

        const response = await apiClient.updateUser(req, user.id, updateData);
        
        if (response.success) {
            // Update session user data
            req.session.user = { ...req.session.user, ...updateData };
            req.flash('success', 'Profile updated successfully!');
        } else {
            req.flash('error', response.message || 'Failed to update profile');
        }

        res.redirect('/dashboard/profile');

    } catch (error) {
        console.error('Profile update error:', error);
        req.flash('error', 'Unable to update profile. Please try again.');
        res.redirect('/dashboard/profile');
    }
});

// GET /dashboard/tests - User's test history
router.get('/tests', async (req, res) => {
    try {
        const user = req.user;
        const page = parseInt(req.query.page) || 1;
        const limit = 10;
        const skip = (page - 1) * limit;

        // Fetch user's test attempts
        let testAttempts = [];
        let totalAttempts = 0;

        try {
            const attemptsResponse = await apiClient.getUserTestAttempts(req, user.id, { limit, skip });
            if (attemptsResponse.success) {
                testAttempts = attemptsResponse.data;
                totalAttempts = attemptsResponse.pagination.total;
            }
        } catch (error) {
            console.log('Could not fetch test attempts');
        }

        const totalPages = Math.ceil(totalAttempts / limit);

        res.render('pages/dashboard/tests', {
            title: 'My Test History - SSB Coach 1A',
            page: 'dashboard',
            subpage: 'tests',
            user,
            testAttempts,
            currentPage: page,
            totalPages,
            totalAttempts
        });

    } catch (error) {
        console.error('Dashboard tests error:', error);
        req.flash('error', 'Unable to load test history. Please try again.');
        res.redirect('/dashboard');
    }
});

// GET /dashboard/analytics - User analytics and insights
router.get('/analytics', async (req, res) => {
    try {
        const user = req.user;

        // Fetch user analytics
        let analyticsData = {
            performance_trend: [],
            subject_breakdown: [],
            time_distribution: [],
            weak_areas: []
        };

        try {
            const analyticsResponse = await apiClient.getUserAnalytics(req, user.id);
            if (analyticsResponse.success) {
                analyticsData = analyticsResponse.data;
            }
        } catch (error) {
            console.log('Could not fetch analytics data');
        }

        res.render('pages/dashboard/analytics', {
            title: 'My Analytics - SSB Coach 1A',
            page: 'dashboard',
            subpage: 'analytics',
            user,
            analyticsData
        });

    } catch (error) {
        console.error('Dashboard analytics error:', error);
        req.flash('error', 'Unable to load analytics. Please try again.');
        res.redirect('/dashboard');
    }
});

// GET /dashboard/settings - User account settings
router.get('/settings', (req, res) => {
    try {
        res.render('pages/dashboard/settings', {
            title: 'Account Settings - SSB Coach 1A',
            page: 'dashboard',
            subpage: 'settings',
            user: req.user
        });

    } catch (error) {
        console.error('Dashboard settings error:', error);
        req.flash('error', 'Unable to load settings. Please try again.');
        res.redirect('/dashboard');
    }
});

// POST /dashboard/settings - Update account settings
router.post('/settings', async (req, res) => {
    try {
        const { notifications, newsletter, theme } = req.body;

        // Update user preferences
        const updateData = {
            preferences: {
                notifications: !!notifications,
                newsletter: !!newsletter,
                theme: theme || 'light'
            }
        };

        const response = await apiClient.updateUser(req, req.user.id, updateData);
        
        if (response.success) {
            req.flash('success', 'Settings updated successfully!');
        } else {
            req.flash('error', response.message || 'Failed to update settings');
        }

        res.redirect('/dashboard/settings');

    } catch (error) {
        console.error('Settings update error:', error);
        req.flash('error', 'Unable to update settings. Please try again.');
        res.redirect('/dashboard/settings');
    }
});

// Helper function to generate user insights
function generateUserInsights(userStats, recentAttempts) {
    const insights = [];

    // Performance insights
    if (userStats.average_score > 80) {
        insights.push({
            type: 'success',
            title: 'Excellent Performance',
            message: `Your average score of ${userStats.average_score}% is outstanding! Keep up the great work.`
        });
    } else if (userStats.average_score > 60) {
        insights.push({
            type: 'info',
            title: 'Good Progress',
            message: `Your average score is ${userStats.average_score}%. Focus on weak areas to improve further.`
        });
    } else if (userStats.tests_completed > 0) {
        insights.push({
            type: 'warning',
            title: 'Room for Improvement',
            message: `Your current average is ${userStats.average_score}%. Regular practice will help you improve.`
        });
    }

    // Activity insights
    if (userStats.streak_days >= 7) {
        insights.push({
            type: 'success',
            title: 'Consistent Learner',
            message: `Amazing! You've maintained a ${userStats.streak_days}-day study streak.`
        });
    } else if (userStats.tests_completed === 0) {
        insights.push({
            type: 'info',
            title: 'Get Started',
            message: 'Take your first practice test to begin your SSB preparation journey!'
        });
    }

    // Study time insights
    if (userStats.total_study_time > 600) { // 10+ hours
        insights.push({
            type: 'success',
            title: 'Dedicated Student',
            message: `You've invested ${Math.floor(userStats.total_study_time / 60)} hours in preparation. Dedication pays off!`
        });
    }

    // Recent performance insights
    if (recentAttempts.length >= 2) {
        const latestScore = recentAttempts[0].percentage;
        const previousScore = recentAttempts[1].percentage;
        
        if (latestScore > previousScore + 10) {
            insights.push({
                type: 'success',
                title: 'Improving Fast',
                message: `Your latest score improved by ${(latestScore - previousScore).toFixed(1)} points!`
            });
        } else if (latestScore < previousScore - 10) {
            insights.push({
                type: 'warning',
                title: 'Focus Needed',
                message: 'Your recent performance dipped. Review the topics you struggled with.'
            });
        }
    }

    return insights;
}

module.exports = router;