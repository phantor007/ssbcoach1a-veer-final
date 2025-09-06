// Frontend Route - Blog
// Express.js routes for blog posts and articles

const express = require('express');
const axios = require('axios');
const { requireAuth } = require('../middleware/auth');
const router = express.Router();

// GET /blog - Browse blog posts
router.get('/', async (req, res) => {
    try {
        const { category, tag, page = 1, search } = req.query;
        const limit = 9;
        const skip = (page - 1) * limit;

        // Build query parameters
        const queryParams = {
            limit,
            skip,
            status: 'published'
        };

        if (category) queryParams.category = category;
        if (tag) queryParams.tag = tag;
        if (search) queryParams.search = search;

        // Fetch blog posts from backend
        const blogResponse = await axios.get(`${process.env.API_BASE_URL}/api/blog`, {
            params: queryParams,
            headers: req.user ? { 'Authorization': `Bearer ${req.session.access_token}` } : {}
        });

        const posts = blogResponse.data.data || [];
        const pagination = blogResponse.data.pagination || {};

        // Fetch featured posts for sidebar
        let featuredPosts = [];
        try {
            const featuredResponse = await axios.get(`${process.env.API_BASE_URL}/api/blog`, {
                params: { is_featured: true, limit: 3, status: 'published' }
            });
            featuredPosts = featuredResponse.data.data || [];
        } catch (error) {
            console.log('Could not fetch featured posts:', error.message);
        }

        // Fetch categories
        let categories = [];
        try {
            const categoriesResponse = await axios.get(`${process.env.API_BASE_URL}/api/blog/categories`);
            categories = categoriesResponse.data.data || [];
        } catch (error) {
            console.log('Could not fetch categories:', error.message);
            categories = [
                'Test Preparation', 'Interview Tips', 'Success Stories', 
                'Study Guides', 'Current Affairs', 'Motivational'
            ];
        }

        res.render('pages/blog/index', {
            title: 'Blog - SSB Coach 1A',
            page: 'blog',
            posts,
            pagination,
            featuredPosts,
            categories,
            filters: { category, tag, search },
            currentPage: parseInt(page)
        });

    } catch (error) {
        console.error('Blog page error:', error);
        req.flash('error', 'Unable to load blog posts. Please try again.');
        
        res.render('pages/blog/index', {
            title: 'Blog - SSB Coach 1A',
            page: 'blog',
            posts: [],
            pagination: {},
            featuredPosts: [],
            categories: [],
            filters: {},
            currentPage: 1
        });
    }
});

// GET /blog/:slug - View single blog post
router.get('/:slug', async (req, res) => {
    try {
        const slug = req.params.slug;

        // Fetch blog post by slug from backend
        const postResponse = await axios.get(`${process.env.API_BASE_URL}/api/blog/slug/${slug}`, {
            headers: req.user ? { 'Authorization': `Bearer ${req.session.access_token}` } : {}
        });

        const post = postResponse.data.data;

        // Increment view count
        try {
            await axios.post(`${process.env.API_BASE_URL}/api/blog/${post._id}/view`);
        } catch (viewError) {
            console.log('Could not increment view count:', viewError.message);
        }

        // Fetch related posts
        let relatedPosts = [];
        try {
            const relatedResponse = await axios.get(`${process.env.API_BASE_URL}/api/blog`, {
                params: { 
                    category: post.category, 
                    limit: 3, 
                    exclude: post._id,
                    status: 'published'
                }
            });
            relatedPosts = relatedResponse.data.data || [];
        } catch (error) {
            console.log('Could not fetch related posts:', error.message);
        }

        // Fetch comments if available
        let comments = [];
        try {
            const commentsResponse = await axios.get(`${process.env.API_BASE_URL}/api/blog/${post._id}/comments`, {
                params: { limit: 20 }
            });
            comments = commentsResponse.data.data || [];
        } catch (error) {
            console.log('Could not fetch comments:', error.message);
        }

        res.render('pages/blog/post', {
            title: `${post.title} - SSB Coach 1A Blog`,
            page: 'blog',
            post,
            relatedPosts,
            comments,
            canComment: !!req.user
        });

    } catch (error) {
        console.error('Blog post error:', error);
        
        if (error.status === 404) {
            return res.status(404).render('pages/error', {
                title: 'Post Not Found - SSB Coach 1A',
                page: '404',
                error: {
                    status: 404,
                    message: 'The blog post you are looking for could not be found.'
                }
            });
        }

        req.flash('error', 'Unable to load blog post.');
        res.redirect('/blog');
    }
});

// POST /blog/:id/comment - Add comment to blog post (requires authentication)
router.post('/:id/comment', requireAuth, async (req, res) => {
    try {
        const postId = req.params.id;
        const { content } = req.body;

        // Validate content
        if (!content || content.trim().length < 10) {
            req.flash('error', 'Comment must be at least 10 characters long.');
            return res.redirect('back');
        }

        // Submit comment to backend
        const response = await axios.post(`${process.env.API_BASE_URL}/api/blog/${postId}/comments`, {
            content: content.trim(),
            user_id: req.user.id,
            author_name: `${req.user.first_name} ${req.user.last_name}`
        }, {
            headers: { 'Authorization': `Bearer ${req.session.access_token}` }
        });

        if (response.data.success) {
            req.flash('success', 'Comment added successfully!');
        } else {
            req.flash('error', 'Unable to add comment. Please try again.');
        }

        res.redirect('back');

    } catch (error) {
        console.error('Add comment error:', error);
        const errorMessage = error.response?.data?.message || 'Unable to add comment.';
        req.flash('error', errorMessage);
        res.redirect('back');
    }
});

// GET /blog/category/:category - Browse posts by category
router.get('/category/:category', async (req, res) => {
    try {
        const category = req.params.category;
        const { page = 1 } = req.query;
        const limit = 9;
        const skip = (page - 1) * limit;

        // Fetch posts by category from backend
        const postsResponse = await axios.get(`${process.env.API_BASE_URL}/api/blog`, {
            params: {
                category: category,
                status: 'published',
                limit,
                skip
            },
            headers: req.user ? { 'Authorization': `Bearer ${req.session.access_token}` } : {}
        });

        const posts = postsResponse.data.data || [];
        const pagination = postsResponse.data.pagination || {};

        res.render('pages/blog/category', {
            title: `${category} - SSB Coach 1A Blog`,
            page: 'blog',
            posts,
            category,
            pagination,
            currentPage: parseInt(page)
        });

    } catch (error) {
        console.error('Category posts error:', error);
        req.flash('error', 'Unable to load category posts.');
        res.redirect('/blog');
    }
});

// GET /blog/tag/:tag - Browse posts by tag
router.get('/tag/:tag', async (req, res) => {
    try {
        const tag = req.params.tag;
        const { page = 1 } = req.query;
        const limit = 9;
        const skip = (page - 1) * limit;

        // Fetch posts by tag from backend
        const postsResponse = await axios.get(`${process.env.API_BASE_URL}/api/blog`, {
            params: {
                tag: tag,
                status: 'published',
                limit,
                skip
            },
            headers: req.user ? { 'Authorization': `Bearer ${req.session.access_token}` } : {}
        });

        const posts = postsResponse.data.data || [];
        const pagination = postsResponse.data.pagination || {};

        res.render('pages/blog/tag', {
            title: `#${tag} - SSB Coach 1A Blog`,
            page: 'blog',
            posts,
            tag,
            pagination,
            currentPage: parseInt(page)
        });

    } catch (error) {
        console.error('Tag posts error:', error);
        req.flash('error', 'Unable to load tagged posts.');
        res.redirect('/blog');
    }
});

// GET /blog/search - Search blog posts
router.get('/search', async (req, res) => {
    try {
        const { q: query, page = 1 } = req.query;
        const limit = 9;
        const skip = (page - 1) * limit;

        if (!query || query.trim().length < 3) {
            req.flash('error', 'Search query must be at least 3 characters long.');
            return res.redirect('/blog');
        }

        // Search posts via backend
        const searchResponse = await axios.get(`${process.env.API_BASE_URL}/api/blog/search`, {
            params: {
                q: query.trim(),
                limit,
                skip
            },
            headers: req.user ? { 'Authorization': `Bearer ${req.session.access_token}` } : {}
        });

        const posts = searchResponse.data.data || [];
        const pagination = searchResponse.data.pagination || {};

        res.render('pages/blog/search', {
            title: `Search: "${query}" - SSB Coach 1A Blog`,
            page: 'blog',
            posts,
            query,
            pagination,
            currentPage: parseInt(page)
        });

    } catch (error) {
        console.error('Blog search error:', error);
        req.flash('error', 'Unable to perform search.');
        res.redirect('/blog');
    }
});

// GET /blog/featured - Featured blog posts
router.get('/featured', async (req, res) => {
    try {
        const { page = 1 } = req.query;
        const limit = 9;
        const skip = (page - 1) * limit;

        // Fetch featured posts from backend
        const postsResponse = await axios.get(`${process.env.API_BASE_URL}/api/blog`, {
            params: {
                is_featured: true,
                status: 'published',
                limit,
                skip
            },
            headers: req.user ? { 'Authorization': `Bearer ${req.session.access_token}` } : {}
        });

        const posts = postsResponse.data.data || [];
        const pagination = postsResponse.data.pagination || {};

        res.render('pages/blog/featured', {
            title: 'Featured Posts - SSB Coach 1A Blog',
            page: 'blog',
            posts,
            pagination,
            currentPage: parseInt(page)
        });

    } catch (error) {
        console.error('Featured posts error:', error);
        req.flash('error', 'Unable to load featured posts.');
        res.redirect('/blog');
    }
});

// GET /blog/author/:authorId - Browse posts by author
router.get('/author/:authorId', async (req, res) => {
    try {
        const authorId = req.params.authorId;
        const { page = 1 } = req.query;
        const limit = 9;
        const skip = (page - 1) * limit;

        // Fetch posts by author from backend
        const postsResponse = await axios.get(`${process.env.API_BASE_URL}/api/blog`, {
            params: {
                author_id: authorId,
                status: 'published',
                limit,
                skip
            },
            headers: req.user ? { 'Authorization': `Bearer ${req.session.access_token}` } : {}
        });

        const posts = postsResponse.data.data || [];
        const pagination = postsResponse.data.pagination || {};

        // Get author information from first post or fetch separately
        let authorName = 'Unknown Author';
        if (posts.length > 0) {
            authorName = posts[0].author_name || authorName;
        }

        res.render('pages/blog/author', {
            title: `Posts by ${authorName} - SSB Coach 1A Blog`,
            page: 'blog',
            posts,
            authorId,
            authorName,
            pagination,
            currentPage: parseInt(page)
        });

    } catch (error) {
        console.error('Author posts error:', error);
        req.flash('error', 'Unable to load author posts.');
        res.redirect('/blog');
    }
});

module.exports = router;