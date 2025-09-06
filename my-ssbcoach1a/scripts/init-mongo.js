// SSB Coach 1A - MongoDB Initialization Script
// Creates database, collections, and initial data for production deployment

print('Starting MongoDB initialization...');

// Connect to admin database for authentication
db = db.getSiblingDB('admin');

// Authenticate with root user
db.auth(
    process.env.MONGO_INITDB_ROOT_USERNAME,
    process.env.MONGO_INITDB_ROOT_PASSWORD
);

print('Authenticated as root user');

// Switch to application database
const dbName = process.env.MONGODB_DATABASE || 'ssbcoach1a';
db = db.getSiblingDB(dbName);

print('Switched to database: ' + dbName);

// Create application user with read/write access
const appUser = process.env.MONGO_USER || 'ssbcoach1a_user';
const appPassword = process.env.MONGO_PASSWORD || 'ssbcoach1a_pass';

try {
    db.createUser({
        user: appUser,
        pwd: appPassword,
        roles: [
            { role: 'readWrite', db: dbName },
            { role: 'dbAdmin', db: dbName }
        ]
    });
    print('Created application user: ' + appUser);
} catch (error) {
    if (error.code === 11000) {
        print('Application user already exists: ' + appUser);
    } else {
        throw error;
    }
}

// Create collections with validation
print('Creating collections...');

// Users collection
db.createCollection('users', {
    validator: {
        $jsonSchema: {
            bsonType: 'object',
            required: ['email', 'username', 'password_hash', 'role'],
            properties: {
                email: { bsonType: 'string', pattern: '^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$' },
                username: { bsonType: 'string', minLength: 3, maxLength: 50 },
                password_hash: { bsonType: 'string' },
                role: { enum: ['student', 'premium_student', 'pro_student', 'coach', 'admin'] },
                is_verified: { bsonType: 'bool' },
                created_at: { bsonType: 'date' }
            }
        }
    }
});

// Tests collection
db.createCollection('tests', {
    validator: {
        $jsonSchema: {
            bsonType: 'object',
            required: ['title', 'test_type', 'difficulty_level', 'questions'],
            properties: {
                title: { bsonType: 'string', minLength: 1, maxLength: 200 },
                test_type: { enum: ['OIR', 'PPDT', 'SRT', 'WAT', 'TAT'] },
                difficulty_level: { enum: ['beginner', 'intermediate', 'advanced'] },
                questions: { bsonType: 'array' },
                is_active: { bsonType: 'bool' },
                created_at: { bsonType: 'date' }
            }
        }
    }
});

// Test attempts collection
db.createCollection('test_attempts', {
    validator: {
        $jsonSchema: {
            bsonType: 'object',
            required: ['user_id', 'test_id', 'status'],
            properties: {
                user_id: { bsonType: 'objectId' },
                test_id: { bsonType: 'objectId' },
                status: { enum: ['in_progress', 'completed', 'abandoned'] },
                score: { bsonType: 'int', minimum: 0 },
                percentage: { bsonType: 'double', minimum: 0, maximum: 100 },
                time_taken: { bsonType: 'int' },
                started_at: { bsonType: 'date' },
                completed_at: { bsonType: 'date' }
            }
        }
    }
});

// Coaches collection
db.createCollection('coaches', {
    validator: {
        $jsonSchema: {
            bsonType: 'object',
            required: ['name', 'service_branch', 'experience_years'],
            properties: {
                name: { bsonType: 'string', minLength: 1, maxLength: 100 },
                service_branch: { enum: ['Army', 'Navy', 'Air Force'] },
                experience_years: { bsonType: 'int', minimum: 0 },
                rating: { bsonType: 'double', minimum: 0, maximum: 5 },
                is_featured: { bsonType: 'bool' },
                is_active: { bsonType: 'bool' },
                created_at: { bsonType: 'date' }
            }
        }
    }
});

// SSB Centers collection
db.createCollection('ssb_centers', {
    validator: {
        $jsonSchema: {
            bsonType: 'object',
            required: ['name', 'location', 'service_branch'],
            properties: {
                name: { bsonType: 'string', minLength: 1, maxLength: 200 },
                location: { bsonType: 'string', minLength: 1, maxLength: 200 },
                service_branch: { enum: ['Army', 'Navy', 'Air Force'] },
                contact_details: { bsonType: 'object' },
                is_active: { bsonType: 'bool' },
                created_at: { bsonType: 'date' }
            }
        }
    }
});

// Blog posts collection
db.createCollection('blog_posts', {
    validator: {
        $jsonSchema: {
            bsonType: 'object',
            required: ['title', 'content', 'author_id', 'category'],
            properties: {
                title: { bsonType: 'string', minLength: 1, maxLength: 300 },
                content: { bsonType: 'string', minLength: 1 },
                author_id: { bsonType: 'objectId' },
                category: { enum: ['Preparation Tips', 'Success Stories', 'SSB Process', 'Interview Techniques', 'General'] },
                is_published: { bsonType: 'bool' },
                created_at: { bsonType: 'date' },
                updated_at: { bsonType: 'date' }
            }
        }
    }
});

print('Collections created successfully');

// Create indexes for performance
print('Creating indexes...');

// Users indexes
db.users.createIndex({ email: 1 }, { unique: true });
db.users.createIndex({ username: 1 }, { unique: true });
db.users.createIndex({ role: 1 });
db.users.createIndex({ is_verified: 1 });
db.users.createIndex({ created_at: -1 });

// Tests indexes
db.tests.createIndex({ test_type: 1 });
db.tests.createIndex({ difficulty_level: 1 });
db.tests.createIndex({ is_active: 1 });
db.tests.createIndex({ created_at: -1 });

// Test attempts indexes
db.test_attempts.createIndex({ user_id: 1, created_at: -1 });
db.test_attempts.createIndex({ test_id: 1 });
db.test_attempts.createIndex({ status: 1 });
db.test_attempts.createIndex({ completed_at: -1 });

// Coaches indexes
db.coaches.createIndex({ service_branch: 1 });
db.coaches.createIndex({ is_featured: 1 });
db.coaches.createIndex({ is_active: 1 });
db.coaches.createIndex({ rating: -1 });

// SSB Centers indexes
db.ssb_centers.createIndex({ service_branch: 1 });
db.ssb_centers.createIndex({ location: 1 });
db.ssb_centers.createIndex({ is_active: 1 });

// Blog posts indexes
db.blog_posts.createIndex({ category: 1 });
db.blog_posts.createIndex({ is_published: 1 });
db.blog_posts.createIndex({ created_at: -1 });
db.blog_posts.createIndex({ author_id: 1 });

print('Indexes created successfully');

// Insert initial test data
print('Inserting initial test data...');

// Insert default admin user (change password in production)
const adminUserId = new ObjectId();
db.users.insertOne({
    _id: adminUserId,
    email: 'admin@ssbcoach1a.com',
    username: 'admin',
    password_hash: '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LevehtPQKQ7N1Xz0.', // password: admin123
    role: 'admin',
    is_verified: true,
    created_at: new Date(),
    updated_at: new Date()
});

print('Admin user created with email: admin@ssbcoach1a.com, password: admin123');

// Insert sample test data
const sampleTests = [
    {
        title: 'Basic OIR Test - Beginner Level',
        test_type: 'OIR',
        difficulty_level: 'beginner',
        description: 'Introduction to Officer Intelligence Rating test',
        time_limit: 30,
        total_questions: 50,
        questions: [
            {
                question: 'Complete the series: 2, 4, 8, 16, ?',
                options: ['24', '32', '30', '28'],
                correct_answer: 1,
                explanation: 'Each number is doubled: 2×2=4, 4×2=8, 8×2=16, 16×2=32'
            }
        ],
        is_active: true,
        created_at: new Date(),
        created_by: adminUserId
    },
    {
        title: 'PPDT Sample Test',
        test_type: 'PPDT',
        difficulty_level: 'intermediate',
        description: 'Picture Perception and Discussion Test',
        time_limit: 45,
        total_questions: 1,
        questions: [
            {
                image_url: '/images/ppdt/sample1.jpg',
                question: 'Write a story based on the given picture',
                type: 'narrative',
                guidelines: 'Include what led to the situation, what is happening, and what will be the outcome'
            }
        ],
        is_active: true,
        created_at: new Date(),
        created_by: adminUserId
    }
];

db.tests.insertMany(sampleTests);

// Insert sample coaches
const sampleCoaches = [
    {
        name: 'Col. Rajesh Kumar (Retd.)',
        service_branch: 'Army',
        experience_years: 25,
        specialization: ['OIR', 'SRT', 'Personal Interview'],
        rating: 4.8,
        bio: 'Retired Army Colonel with extensive experience in SSB selection process.',
        hourly_rate: 1500,
        is_featured: true,
        is_active: true,
        availability: {
            monday: ['09:00', '17:00'],
            tuesday: ['09:00', '17:00'],
            wednesday: ['09:00', '17:00'],
            thursday: ['09:00', '17:00'],
            friday: ['09:00', '17:00'],
            saturday: ['10:00', '14:00']
        },
        created_at: new Date()
    },
    {
        name: 'Wg Cdr. Priya Sharma (Retd.)',
        service_branch: 'Air Force',
        experience_years: 20,
        specialization: ['PPDT', 'WAT', 'TAT'],
        rating: 4.9,
        bio: 'Retired Wing Commander specializing in psychological tests preparation.',
        hourly_rate: 1800,
        is_featured: true,
        is_active: true,
        availability: {
            tuesday: ['10:00', '16:00'],
            wednesday: ['10:00', '16:00'],
            thursday: ['10:00', '16:00'],
            friday: ['10:00', '16:00'],
            saturday: ['09:00', '15:00'],
            sunday: ['11:00', '15:00']
        },
        created_at: new Date()
    }
];

db.coaches.insertMany(sampleCoaches);

// Insert sample SSB centers
const sampleCenters = [
    {
        name: 'Services Selection Board, Allahabad',
        location: 'Allahabad, Uttar Pradesh',
        service_branch: 'Army',
        address: 'SSB Allahabad, Uttar Pradesh - 211013',
        contact_details: {
            phone: '+91-532-2460XXX',
            email: 'ssb-allahabad@gov.in'
        },
        facilities: ['Medical Examination', 'Psychological Tests', 'Group Testing', 'Interview'],
        is_active: true,
        created_at: new Date()
    },
    {
        name: 'Air Force Selection Board, Dehradun',
        location: 'Dehradun, Uttarakhand',
        service_branch: 'Air Force',
        address: 'AFSB Dehradun, Uttarakhand - 248001',
        contact_details: {
            phone: '+91-135-2715XXX',
            email: 'afsb-dehradun@gov.in'
        },
        facilities: ['PILOT Testing', 'Medical Examination', 'Psychological Tests', 'Interview'],
        is_active: true,
        created_at: new Date()
    }
];

db.ssb_centers.insertMany(sampleCenters);

print('Sample data inserted successfully');

// Create system settings collection
db.createCollection('system_settings');
db.system_settings.insertOne({
    _id: 'app_config',
    version: '1.0.0',
    maintenance_mode: false,
    features: {
        user_registration: true,
        payment_gateway: true,
        coach_booking: true,
        blog_comments: true,
        email_notifications: true
    },
    limits: {
        free_tests_per_day: 3,
        premium_tests_per_day: 20,
        pro_tests_per_day: -1
    },
    created_at: new Date(),
    updated_at: new Date()
});

print('System configuration inserted');

print('MongoDB initialization completed successfully!');
print('Database: ' + dbName);
print('Application user: ' + appUser);
print('Admin user: admin@ssbcoach1a.com (password: admin123)');
print('Collections created: users, tests, test_attempts, coaches, ssb_centers, blog_posts, system_settings');
print('Ready for production deployment!');