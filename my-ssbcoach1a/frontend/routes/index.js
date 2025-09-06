/**
 * SSB Coach 1A Frontend - Fixed Main Routes File
 * Ensures all routes are properly registered and error handling works
 */

const express = require('express');
const router = express.Router();

// Import individual route modules with error handling
let authRoutes, dashboardRoutes;

try {
    authRoutes = require('./auth');
} catch (error) {
    console.warn('Auth routes not found, creating placeholder...');
    authRoutes = express.Router();
    authRoutes.get('/login', (req, res) => res.render('pages/auth/login', { title: 'Login' }));
    authRoutes.get('/register', (req, res) => res.render('pages/auth/register', { title: 'Register' }));
    authRoutes.get('/forgot-password', (req, res) => res.render('pages/auth/forgot-password', { title: 'Forgot Password' }));
}

try {
    dashboardRoutes = require('./dashboard');
} catch (error) {
    console.warn('Dashboard routes not found, creating placeholder...');
    dashboardRoutes = express.Router();
    
    // Create basic dashboard routes
    dashboardRoutes.get('/', (req, res) => {
        res.render('dashboard/index', {
            title: 'Dashboard',
            user: req.session.user || { name: 'User', role: 'student' },
            stats: {
                testsCompleted: 0,
                averageScore: 0,
                totalTimeSpent: 0,
                currentStreak: 0
            },
            recentTests: [],
            upcomingCoachingSessions: [],
            achievements: []
        });
    });
    
    dashboardRoutes.get('/profile', (req, res) => {
        res.render('dashboard/profile', {
            title: 'My Profile',
            user: req.session.user || {
                name: 'User',
                email: 'user@example.com',
                phone: '',
                role: 'student',
                joined_date: new Date(),
                profile_image: null
            }
        });
    });
    
    dashboardRoutes.get('/tests', (req, res) => {
        res.render('dashboard/tests', {
            title: 'Test History',
            testAttempts: [],
            currentPage: 1,
            totalPages: 1
        });
    });
    
    dashboardRoutes.get('/analytics', (req, res) => {
        res.render('dashboard/analytics', {
            title: 'Analytics',
            performanceData: {
                overall_score: 0,
                improvement_rate: 0,
                weak_areas: [],
                strong_areas: [],
                monthly_progress: []
            }
        });
    });
    
    dashboardRoutes.get('/settings', (req, res) => {
        res.render('dashboard/settings', {
            title: 'Account Settings',
            user: req.session.user || { name: 'User', email: 'user@example.com' }
        });
    });
}

// Home page
router.get('/', async (req, res) => {
    try {
        // You can add API calls here to get stats
        const stats = {
            totalStudents: 10000,
            successRate: 85,
            practiceTests: 500,
            expertCoaches: 50
        };
        
        const testimonials = [
            {
                name: 'Arjun Kumar',
                rank: 'Lieutenant',
                service: 'Indian Army',
                message: 'SSB Coach 1A helped me crack the SSB interview in my first attempt!'
            },
            {
                name: 'Priya Singh',
                rank: 'Flying Officer',
                service: 'Indian Air Force',
                message: 'The practice tests were exactly like the real SSB. Highly recommended!'
            }
        ];
        
        res.render('index', {
            title: 'SSB Coach 1A - Your Path to Armed Forces',
            stats,
            testimonials,
            user: req.session.user
        });
    } catch (error) {
        console.error('Home page error:', error);
        res.render('index', {
            title: 'SSB Coach 1A',
            stats: { totalStudents: 0, successRate: 0, practiceTests: 0, expertCoaches: 0 },
            testimonials: [],
            user: req.session.user
        });
    }
});

// Static pages
router.get('/about', (req, res) => {
    res.render('pages/about', {
        title: 'About SSB Coach 1A',
        user: req.session.user
    });
});

router.get('/features', (req, res) => {
    res.render('pages/features', {
        title: 'Platform Features',
        user: req.session.user
    });
});

router.get('/pricing', (req, res) => {
    const pricingPlans = [
        {
            name: 'Basic',
            price: 0,
            period: 'month',
            features: ['3 practice tests per day', 'Basic performance analytics', 'Community access'],
            popular: false
        },
        {
            name: 'Premium',
            price: 299,
            period: 'month',
            features: ['Unlimited practice tests', 'Detailed analytics', 'Expert doubt solving', 'Previous year papers'],
            popular: true
        },
        {
            name: 'Pro',
            price: 999,
            period: 'month',
            features: ['Everything in Premium', '1-on-1 coaching sessions', 'Mock interviews', 'Personalized study plan'],
            popular: false
        }
    ];
    
    res.render('pages/pricing', {
        title: 'Pricing Plans',
        pricingPlans,
        user: req.session.user
    });
});

router.get('/success-stories', (req, res) => {
    res.render('pages/success-stories', {
        title: 'Success Stories',
        user: req.session.user
    });
});

router.get('/contact', (req, res) => {
    res.render('pages/contact', {
        title: 'Contact Us',
        user: req.session.user
    });
});

router.get('/help', (req, res) => {
    res.render('pages/help', {
        title: 'Help Center',
        user: req.session.user
    });
});

router.get('/privacy', (req, res) => {
    res.render('pages/privacy', {
        title: 'Privacy Policy',
        user: req.session.user
    });
});

router.get('/terms', (req, res) => {
    res.render('pages/terms', {
        title: 'Terms of Service',
        user: req.session.user
    });
});

router.get('/sitemap', (req, res) => {
    res.render('pages/sitemap', {
        title: 'Site Map',
        user: req.session.user
    });
});

// Tests routes
router.get('/tests', async (req, res) => {
    try {
        // Mock test data - replace with actual API call
        const tests = [
            {
                _id: '1',
                title: 'Basic OIR Test',
                test_type: 'OIR',
                difficulty_level: 'beginner',
                description: 'Introduction to Officer Intelligence Rating',
                time_limit: 30,
                total_questions: 50
            },
            {
                _id: '2',
                title: 'PPDT Sample Test',
                test_type: 'PPDT',
                difficulty_level: 'intermediate',
                description: 'Picture Perception and Discussion Test',
                time_limit: 45,
                total_questions: 1
            }
        ];
        
        res.render('tests/index', {
            title: 'Practice Tests',
            tests,
            user: req.session.user
        });
    } catch (error) {
        console.error('Tests page error:', error);
        res.render('tests/index', {
            title: 'Practice Tests',
            tests: [],
            user: req.session.user
        });
    }
});

// Coaches routes
router.get('/coaches', async (req, res) => {
    try {
        // Mock coaches data
        const coaches = [
            {
                _id: '1',
                name: 'Col. Rajesh Kumar (Retd.)',
                service_branch: 'Army',
                experience_years: 25,
                rating: 4.8,
                hourly_rate: 1500,
                specialization: ['OIR', 'SRT', 'Personal Interview'],
                is_featured: true
            },
            {
                _id: '2',
                name: 'Wg Cdr. Priya Sharma (Retd.)',
                service_branch: 'Air Force',
                experience_years: 20,
                rating: 4.9,
                hourly_rate: 1800,
                specialization: ['PPDT', 'WAT', 'TAT'],
                is_featured: true
            }
        ];
        
        res.render('coaches/index', {
            title: 'Expert Coaches',
            coaches,
            user: req.session.user
        });
    } catch (error) {
        console.error('Coaches page error:', error);
        res.render('coaches/index', {
            title: 'Expert Coaches',
            coaches: [],
            user: req.session.user
        });
    }
});

// Centers routes
router.get('/centers', async (req, res) => {
    try {
        // Mock centers data
        const centers = [
            {
                _id: '1',
                name: 'Services Selection Board, Allahabad',
                location: 'Allahabad, Uttar Pradesh',
                service_branch: 'Army',
                facilities: ['Medical Examination', 'Psychological Tests', 'Group Testing']
            },
            {
                _id: '2',
                name: 'Air Force Selection Board, Dehradun',
                location: 'Dehradun, Uttarakhand',
                service_branch: 'Air Force',
                facilities: ['PILOT Testing', 'Medical Examination', 'Interview']
            }
        ];
        
        res.render('centers/index', {
            title: 'SSB Centers',
            centers,
            user: req.session.user
        });
    } catch (error) {
        console.error('Centers page error:', error);
        res.render('centers/index', {
            title: 'SSB Centers',
            centers: [],
            user: req.session.user
        });
    }
});

// Blog routes
router.get('/blog', async (req, res) => {
    try {
        // Mock blog posts
        const posts = [
            {
                _id: '1',
                title: '10 Essential Tips for SSB Interview Preparation',
                excerpt: 'Master the SSB interview with these proven strategies...',
                category: 'Preparation Tips',
                created_at: new Date(),
                read_time: 5
            },
            {
                _id: '2',
                title: 'From Rejection to Selection: A Success Story',
                excerpt: 'How persistence and right preparation led to success...',
                category: 'Success Stories',
                created_at: new Date(),
                read_time: 8
            }
        ];
        
        res.render('blog/index', {
            title: 'SSB Preparation Blog',
            posts,
            user: req.session.user
        });
    } catch (error) {
        console.error('Blog page error:', error);
        res.render('blog/index', {
            title: 'SSB Preparation Blog',
            posts: [],
            user: req.session.user
        });
    }
});

// Health check endpoint
router.get('/health', (req, res) => {
    res.json({
        status: 'healthy',
        timestamp: new Date().toISOString(),
        service: 'frontend',
        version: '1.0.0'
    });
});

// Export routes
module.exports = { router, authRoutes, dashboardRoutes };