"""
SSB Coach 1A Backend - Sample Data Initialization
Creates sample data for development and testing
"""

import logging
from datetime import datetime, timedelta
from bson import ObjectId
import bcrypt

from services.database import database

logger = logging.getLogger(__name__)

def hash_password(password: str) -> str:
    """Hash password using bcrypt."""
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

async def initialize_sample_data():
    """Initialize sample data for development and testing."""
    try:
        logger.info("Initializing sample data...")
        
        # Check if data already exists
        user_count = await database.db.users.count_documents({})
        if user_count > 0:
            logger.info("Sample data already exists, skipping initialization")
            return
        
        # Create sample users
        await create_sample_users()
        
        # Create sample tests
        await create_sample_tests()
        
        # Create sample coaches
        await create_sample_coaches()
        
        # Create sample SSB centers
        await create_sample_centers()
        
        # Create sample blog posts
        await create_sample_blog_posts()
        
        # Create sample test attempts
        await create_sample_test_attempts()
        
        logger.info("✅ Sample data initialization completed successfully!")
        
    except Exception as e:
        logger.error(f"❌ Sample data initialization failed: {str(e)}")
        raise

async def create_sample_users():
    """Create sample users."""
    logger.info("Creating sample users...")
    
    users = [
        {
            "username": "admin",
            "email": "admin@ssbcoach1a.com",
            "first_name": "Admin",
            "last_name": "User",
            "password": hash_password("admin123"),
            "role": "super_admin",
            "status": "active",
            "email_verified": True,
            "created_at": datetime.utcnow() - timedelta(days=365),
            "updated_at": datetime.utcnow()
        },
        {
            "username": "arjun_student",
            "email": "arjun@ssbcoach1a.com", 
            "first_name": "Arjun",
            "last_name": "Sharma",
            "password": hash_password("admin123"),
            "role": "student",
            "status": "active",
            "email_verified": True,
            "phone": "+91-9876543210",
            "date_of_birth": "1998-05-15",
            "created_at": datetime.utcnow() - timedelta(days=180),
            "updated_at": datetime.utcnow()
        },
        {
            "username": "priya_premium",
            "email": "priya@ssbcoach1a.com",
            "first_name": "Priya",
            "last_name": "Patel", 
            "password": hash_password("admin123"),
            "role": "premium_student",
            "status": "active",
            "email_verified": True,
            "phone": "+91-8765432109",
            "date_of_birth": "1997-08-22",
            "created_at": datetime.utcnow() - timedelta(days=120),
            "updated_at": datetime.utcnow()
        },
        {
            "username": "rahul_demo",
            "email": "rahul@ssbcoach1a.com",
            "first_name": "Rahul", 
            "last_name": "Kumar",
            "password": hash_password("admin123"),
            "role": "student",
            "status": "active",
            "email_verified": True,
            "created_at": datetime.utcnow() - timedelta(days=90),
            "updated_at": datetime.utcnow()
        }
    ]
    
    # Insert users and collect IDs
    result = await database.db.users.insert_many(users)
    user_ids = result.inserted_ids
    
    # Create gamification records for each user
    for i, user_id in enumerate(user_ids):
        gamification_doc = {
            "user_id": user_id,
            "points": [0, 150, 520, 80][i],  # Different point values
            "level": [1, 2, 4, 1][i],
            "badges": [[], ["first_test"], ["first_test", "test_master", "streak_7"], ["first_test"]][i],
            "streak_days": [0, 5, 15, 2][i],
            "tests_completed": [0, 8, 25, 3][i],
            "total_study_time": [0, 240, 1200, 90][i],  # in minutes
            "achievements": [],
            "created_at": datetime.utcnow()
        }
        await database.db.gamification.insert_one(gamification_doc)
    
    logger.info(f"Created {len(users)} sample users")

async def create_sample_tests():
    """Create sample tests."""
    logger.info("Creating sample tests...")
    
    tests = [
        {
            "title": "SSB OIR Test - Reasoning & Logic",
            "description": "Comprehensive Officer Intelligence Rating test focusing on reasoning, logic, and problem-solving abilities.",
            "type": "OIR",
            "category": "Intelligence",
            "difficulty": "Medium",
            "time_limit": 60,
            "total_questions": 50,
            "passing_score": 70,
            "is_premium": False,
            "is_active": True,
            "is_featured": True,
            "tags": ["reasoning", "logic", "intelligence"],
            "questions": [
                {
                    "question": "If A = 1, B = 2, C = 3... then what is the sum of letters in 'DEFENCE'?",
                    "options": ["45", "52", "48", "50"],
                    "correct_answer": "52",
                    "explanation": "D(4)+E(5)+F(6)+E(5)+N(14)+C(3)+E(5) = 52"
                }
            ],
            "created_at": datetime.utcnow() - timedelta(days=30),
            "updated_at": datetime.utcnow()
        },
        {
            "title": "Picture Perception & Description Test", 
            "description": "Evaluate your ability to perceive and describe pictures accurately for SSB interview preparation.",
            "type": "PPDT",
            "category": "Psychology",
            "difficulty": "Easy", 
            "time_limit": 30,
            "total_questions": 12,
            "passing_score": 60,
            "is_premium": False,
            "is_active": True,
            "is_featured": True,
            "tags": ["picture", "perception", "psychology"],
            "questions": [],
            "created_at": datetime.utcnow() - timedelta(days=25),
            "updated_at": datetime.utcnow()
        },
        {
            "title": "Situation Reaction Test - Leadership",
            "description": "Test your leadership qualities and decision-making skills in various situational scenarios.",
            "type": "SRT", 
            "category": "Leadership",
            "difficulty": "Hard",
            "time_limit": 45,
            "total_questions": 30,
            "passing_score": 75,
            "is_premium": True,
            "is_active": True,
            "is_featured": False,
            "tags": ["leadership", "situation", "reaction"],
            "questions": [],
            "created_at": datetime.utcnow() - timedelta(days=20),
            "updated_at": datetime.utcnow()
        }
    ]
    
    await database.db.tests.insert_many(tests)
    logger.info(f"Created {len(tests)} sample tests")

async def create_sample_coaches():
    """Create sample coaches.""" 
    logger.info("Creating sample coaches...")
    
    coaches = [
        {
            "name": "Colonel Rajesh Verma",
            "rank": "Colonel",
            "service_branch": "Indian Army",
            "specialization": "SSB Interview Preparation",
            "experience_years": 15,
            "bio": "Former SSB interviewing officer with 15+ years of experience. Specialized in OIR tests and psychological assessment.",
            "qualifications": ["NDA Graduate", "Staff College", "SSB Interviewing Officer Course"],
            "rating": 4.8,
            "total_reviews": 127,
            "hourly_rate": 2500,
            "availability": ["Mon", "Wed", "Fri", "Sat"],
            "is_featured": True,
            "is_active": True,
            "profile_image": "https://images.unsplash.com/photo-1560250097-0b93528c311a?w=150&h=150&fit=crop&crop=face",
            "created_at": datetime.utcnow() - timedelta(days=200),
            "updated_at": datetime.utcnow()
        },
        {
            "name": "Wing Commander Priya Singh",
            "rank": "Wing Commander", 
            "service_branch": "Indian Air Force",
            "specialization": "Group Discussion & Personal Interview",
            "experience_years": 12,
            "bio": "Expert in aviation psychology and group dynamics. Helps candidates excel in GD and PI rounds.",
            "qualifications": ["Air Force Academy", "Psychology Masters", "SSB Board Member"],
            "rating": 4.9,
            "total_reviews": 89,
            "hourly_rate": 3000,
            "availability": ["Tue", "Thu", "Sun"],
            "is_featured": True,
            "is_active": True,
            "profile_image": "https://images.unsplash.com/photo-1594736797933-d0c9900d7e01?w=150&h=150&fit=crop&crop=face",
            "created_at": datetime.utcnow() - timedelta(days=150),
            "updated_at": datetime.utcnow()
        },
        {
            "name": "Captain Arjun Nair",
            "rank": "Captain",
            "service_branch": "Indian Navy", 
            "specialization": "TAT & WAT Preparation",
            "experience_years": 8,
            "bio": "Naval officer turned coach specializing in Thematic Apperception Test and Word Association Test preparation.",
            "qualifications": ["Naval Academy", "Psychology Certification", "SSB Preparation Expert"],
            "rating": 4.7,
            "total_reviews": 156,
            "hourly_rate": 2000,
            "availability": ["Mon", "Tue", "Wed", "Thu", "Fri"],
            "is_featured": False,
            "is_active": True,
            "profile_image": "https://images.unsplash.com/photo-1472099645785-5658abf4ff4e?w=150&h=150&fit=crop&crop=face",
            "created_at": datetime.utcnow() - timedelta(days=100),
            "updated_at": datetime.utcnow()
        }
    ]
    
    await database.db.coaches.insert_many(coaches)
    logger.info(f"Created {len(coaches)} sample coaches")

async def create_sample_centers():
    """Create sample SSB centers."""
    logger.info("Creating sample SSB centers...")
    
    centers = [
        {
            "name": "Service Selection Board Allahabad",
            "location": "Allahabad, Uttar Pradesh",
            "service_branch": "Army",
            "address": "SSB Allahabad, Uttar Pradesh - 211001",
            "facilities": ["Medical Center", "Accommodation", "Sports Ground", "Library", "Mess"],
            "contact_info": {
                "phone": "+91-532-2408234",
                "email": "ssballahabad@gov.in"
            },
            "rating": 4.2,
            "total_reviews": 234,
            "is_active": True,
            "created_at": datetime.utcnow() - timedelta(days=300),
            "updated_at": datetime.utcnow()
        },
        {
            "name": "Air Force Selection Board Dehradun", 
            "location": "Dehradun, Uttarakhand",
            "service_branch": "Air Force",
            "address": "AFSB Dehradun, Uttarakhand - 248001",
            "facilities": ["Medical Facilities", "Candidate Accommodation", "Testing Halls", "Recreation Center"],
            "contact_info": {
                "phone": "+91-135-2752341",
                "email": "afsbdehradun@gov.in"
            },
            "rating": 4.5,
            "total_reviews": 189,
            "is_active": True,
            "created_at": datetime.utcnow() - timedelta(days=280),
            "updated_at": datetime.utcnow()
        },
        {
            "name": "Naval Selection Board Coimbatore",
            "location": "Coimbatore, Tamil Nadu", 
            "service_branch": "Navy",
            "address": "NSB Coimbatore, Tamil Nadu - 641001",
            "facilities": ["Interview Rooms", "Group Task Area", "Medical Wing", "Candidates Mess"],
            "contact_info": {
                "phone": "+91-422-2432567", 
                "email": "nsbcoimbatore@navy.gov.in"
            },
            "rating": 4.3,
            "total_reviews": 167,
            "is_active": True,
            "created_at": datetime.utcnow() - timedelta(days=250),
            "updated_at": datetime.utcnow()
        }
    ]
    
    await database.db.centers.insert_many(centers)
    logger.info(f"Created {len(centers)} sample SSB centers")

async def create_sample_blog_posts():
    """Create sample blog posts."""
    logger.info("Creating sample blog posts...")
    
    posts = [
        {
            "title": "10 Essential Tips for SSB Interview Success",
            "slug": "10-essential-tips-ssb-interview-success",
            "content": "The SSB interview is a comprehensive assessment that evaluates your potential as an officer...",
            "excerpt": "Discover the top 10 tips that can significantly improve your chances of success in the SSB interview process.",
            "category": "Preparation Tips",
            "tags": ["SSB", "interview", "tips", "preparation"],
            "author": "Admin User",
            "status": "published",
            "is_featured": True,
            "views": 1250,
            "likes": 89,
            "created_at": datetime.utcnow() - timedelta(days=15),
            "updated_at": datetime.utcnow()
        },
        {
            "title": "Understanding the Psychology Behind SSB Tests",
            "slug": "understanding-psychology-behind-ssb-tests", 
            "content": "The psychological tests in SSB are designed to assess your personality traits, leadership qualities...",
            "excerpt": "Deep dive into the psychological aspects of SSB testing and what assessors are really looking for.",
            "category": "Psychology",
            "tags": ["psychology", "SSB", "personality", "assessment"],
            "author": "Admin User",
            "status": "published",
            "is_featured": True,
            "views": 890,
            "likes": 67,
            "created_at": datetime.utcnow() - timedelta(days=22),
            "updated_at": datetime.utcnow()
        },
        {
            "title": "Success Story: From Rejection to Selection",
            "slug": "success-story-rejection-to-selection",
            "content": "Meet Arjun Sharma, who was rejected twice before finally getting selected in the Indian Army...", 
            "excerpt": "An inspiring journey of perseverance and determination that led to ultimate success in SSB.",
            "category": "Success Stories",
            "tags": ["success", "motivation", "army", "perseverance"],
            "author": "Arjun Sharma",
            "status": "published", 
            "is_featured": False,
            "views": 567,
            "likes": 45,
            "created_at": datetime.utcnow() - timedelta(days=8),
            "updated_at": datetime.utcnow()
        }
    ]
    
    await database.db.blog.insert_many(posts)
    logger.info(f"Created {len(posts)} sample blog posts")

async def create_sample_test_attempts():
    """Create sample test attempts."""
    logger.info("Creating sample test attempts...")
    
    # Get user and test IDs
    users = await database.db.users.find({}).to_list(length=None)
    tests = await database.db.tests.find({}).to_list(length=None)
    
    if not users or not tests:
        logger.warning("No users or tests found, skipping test attempts creation")
        return
    
    attempts = []
    for user in users[1:]:  # Skip admin user
        for test in tests[:2]:  # Create attempts for first 2 tests
            attempt = {
                "user_id": user["_id"],
                "test_id": test["_id"],
                "status": "completed",
                "score": 35,  # Sample score
                "total_questions": test.get("total_questions", 50),
                "percentage": 70.0,  # Sample percentage
                "time_taken": test.get("time_limit", 60) - 10,  # Sample time
                "answers": {},  # Sample answers would be here
                "ai_feedback": "Good performance overall. Focus on improving logical reasoning sections.",
                "created_at": datetime.utcnow() - timedelta(days=5),
                "updated_at": datetime.utcnow()
            }
            attempts.append(attempt)
    
    if attempts:
        await database.db.test_attempts.insert_many(attempts)
        logger.info(f"Created {len(attempts)} sample test attempts")

# Helper function to create indexes (called from database service)
async def create_additional_indexes():
    """Create additional indexes for sample data collections."""
    try:
        # These indexes might be useful for the sample data
        await database.db.coaches.create_index([("rating", -1), ("is_featured", 1)])
        await database.db.blog.create_index([("views", -1)])
        await database.db.centers.create_index([("service_branch", 1), ("location", 1)])
        
        logger.info("Additional indexes created for sample data")
        
    except Exception as e:
        logger.warning(f"Could not create additional indexes: {str(e)}")

if __name__ == "__main__":
    # For testing purposes
    import asyncio
    from services.database import database
    
    async def main():
        await database.connect()
        await initialize_sample_data()
        await database.disconnect()
    
    asyncio.run(main())