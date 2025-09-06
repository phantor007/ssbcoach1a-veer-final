"""
SSB Coach 1A Backend - Tests Routes
Practice tests management, test attempts, and scoring system
"""

from fastapi import APIRouter, HTTPException, Depends, Query
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta
from bson import ObjectId
import logging
import random

from services.database import database
from routes.auth import get_current_user

logger = logging.getLogger(__name__)
router = APIRouter()

# Pydantic models
class TestResponse(BaseModel):
    id: str
    title: str
    description: str
    type: str
    category: str
    difficulty: str
    time_limit: int
    total_questions: int
    is_premium: bool

class TestAttemptCreate(BaseModel):
    test_id: str
    answers: Dict[str, str]

class TestAttemptResponse(BaseModel):
    id: str
    test_id: str
    user_id: str
    status: str
    score: int
    percentage: float
    time_taken: int
    created_at: datetime

@router.get("/tests")
async def get_tests(
    limit: int = Query(20, ge=1, le=100),
    skip: int = Query(0, ge=0),
    type: Optional[str] = Query(None),
    difficulty: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
    is_premium: Optional[bool] = Query(None),
    is_featured: Optional[bool] = Query(None),
    search: Optional[str] = Query(None)
):
    """Get list of available tests with filters."""
    try:
        # Build query filters
        query = {"is_active": True}
        
        if type:
            query["type"] = type
        if difficulty:
            query["difficulty"] = difficulty
        if category:
            query["category"] = category
        if is_premium is not None:
            query["is_premium"] = is_premium
        if is_featured is not None:
            query["is_featured"] = is_featured
        if search:
            query["$or"] = [
                {"title": {"$regex": search, "$options": "i"}},
                {"description": {"$regex": search, "$options": "i"}},
                {"tags": {"$regex": search, "$options": "i"}}
            ]

        # Get tests from database
        tests = await database.db.tests.find(query).sort("created_at", -1).skip(skip).limit(limit).to_list(length=limit)
        
        # Format response
        formatted_tests = []
        for test in tests:
            test["_id"] = str(test["_id"])
            # Don't include questions in list view
            test.pop("questions", None)
            formatted_tests.append(test)

        total_tests = await database.db.tests.count_documents(query)

        return {
            "success": True,
            "data": formatted_tests,
            "pagination": {
                "skip": skip,
                "limit": limit,
                "total": total_tests
            }
        }

    except Exception as e:
        logger.error(f"Error getting tests: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get tests")

@router.get("/tests/{test_id}")
async def get_test(test_id: str, current_user: dict = Depends(get_current_user)):
    """Get detailed test information including questions."""
    try:
        # Get test from database
        test = await database.db.tests.find_one({"_id": ObjectId(test_id), "is_active": True})
        if not test:
            raise HTTPException(status_code=404, detail="Test not found")

        # Check if user has access to premium tests
        if test.get("is_premium", False):
            user_role = current_user.get("role", "student")
            if not user_role.endswith("premium_student") and user_role not in ["admin", "super_admin"]:
                raise HTTPException(status_code=403, detail="Premium membership required")

        # Format response
        test["_id"] = str(test["_id"])
        
        # Include questions for authenticated users
        if not test.get("questions"):
            test["questions"] = []

        return {
            "success": True,
            "data": test
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting test {test_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get test")

@router.post("/tests/{test_id}/start")
async def start_test(test_id: str, current_user: dict = Depends(get_current_user)):
    """Start a test attempt."""
    try:
        # Get test from database
        test = await database.db.tests.find_one({"_id": ObjectId(test_id), "is_active": True})
        if not test:
            raise HTTPException(status_code=404, detail="Test not found")

        # Check if user has access to premium tests
        if test.get("is_premium", False):
            user_role = current_user.get("role", "student")
            if not user_role.endswith("premium_student") and user_role not in ["admin", "super_admin"]:
                raise HTTPException(status_code=403, detail="Premium membership required")

        # Check for existing incomplete attempt
        existing_attempt = await database.db.test_attempts.find_one({
            "user_id": ObjectId(current_user["_id"]),
            "test_id": ObjectId(test_id),
            "status": "in_progress"
        })

        if existing_attempt:
            existing_attempt["_id"] = str(existing_attempt["_id"])
            existing_attempt["user_id"] = str(existing_attempt["user_id"])
            existing_attempt["test_id"] = str(existing_attempt["test_id"])
            return {
                "success": True,
                "data": existing_attempt,
                "message": "Continuing existing test attempt"
            }

        # Create new test attempt
        attempt_doc = {
            "user_id": ObjectId(current_user["_id"]),
            "test_id": ObjectId(test_id),
            "status": "in_progress",
            "started_at": datetime.utcnow(),
            "answers": {},
            "score": 0,
            "percentage": 0,
            "time_taken": 0,
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow()
        }

        result = await database.db.test_attempts.insert_one(attempt_doc)
        attempt_id = str(result.inserted_id)

        return {
            "success": True,
            "data": {
                "attempt_id": attempt_id,
                "test_id": test_id,
                "time_limit": test.get("time_limit", 60),
                "total_questions": test.get("total_questions", len(test.get("questions", []))),
                "started_at": attempt_doc["started_at"]
            },
            "message": "Test started successfully"
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error starting test {test_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to start test")

@router.post("/tests/{test_id}/submit")
async def submit_test(test_id: str, answers: Dict[str, str], current_user: dict = Depends(get_current_user)):
    """Submit test answers and calculate score."""
    try:
        # Get test from database
        test = await database.db.tests.find_one({"_id": ObjectId(test_id), "is_active": True})
        if not test:
            raise HTTPException(status_code=404, detail="Test not found")

        # Get active test attempt
        attempt = await database.db.test_attempts.find_one({
            "user_id": ObjectId(current_user["_id"]),
            "test_id": ObjectId(test_id),
            "status": "in_progress"
        })

        if not attempt:
            raise HTTPException(status_code=404, detail="No active test attempt found")

        # Calculate score
        correct_answers = 0
        total_questions = len(test.get("questions", []))
        
        if total_questions > 0:
            for question in test.get("questions", []):
                question_id = str(question.get("id", ""))
                user_answer = answers.get(question_id, "")
                correct_answer = question.get("correct_answer", "")
                
                if user_answer.strip().lower() == correct_answer.strip().lower():
                    correct_answers += 1

        score = correct_answers
        percentage = round((correct_answers / total_questions * 100), 2) if total_questions > 0 else 0
        
        # Calculate time taken
        time_taken = int((datetime.utcnow() - attempt["started_at"]).total_seconds() / 60)  # in minutes

        # Generate AI feedback (simplified)
        ai_feedback = generate_ai_feedback(percentage, test.get("type", ""), test.get("difficulty", ""))

        # Update test attempt
        update_data = {
            "status": "completed",
            "answers": answers,
            "score": score,
            "percentage": percentage,
            "time_taken": time_taken,
            "ai_feedback": ai_feedback,
            "completed_at": datetime.utcnow(),
            "updated_at": datetime.utcnow()
        }

        await database.db.test_attempts.update_one(
            {"_id": attempt["_id"]},
            {"$set": update_data}
        )

        # Update user gamification
        await update_user_gamification(current_user["_id"], score, percentage)

        return {
            "success": True,
            "data": {
                "score": score,
                "total_questions": total_questions,
                "percentage": percentage,
                "time_taken": time_taken,
                "ai_feedback": ai_feedback,
                "passed": percentage >= test.get("passing_score", 70)
            },
            "message": "Test submitted successfully"
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error submitting test {test_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to submit test")

@router.get("/test-attempts")
async def get_test_attempts(
    current_user: dict = Depends(get_current_user),
    limit: int = Query(10, ge=1, le=100),
    skip: int = Query(0, ge=0),
    status: Optional[str] = Query(None)
):
    """Get user's test attempts."""
    try:
        # Build query
        query = {"user_id": ObjectId(current_user["_id"])}
        if status:
            query["status"] = status

        # Get attempts
        attempts = await database.db.test_attempts.find(query).sort("created_at", -1).skip(skip).limit(limit).to_list(length=limit)
        
        # Get test details for each attempt
        formatted_attempts = []
        for attempt in attempts:
            test = await database.db.tests.find_one({"_id": attempt["test_id"]})
            if test:
                attempt["test_title"] = test.get("title", "Unknown Test")
                attempt["test_type"] = test.get("type", "Unknown")
                attempt["test_difficulty"] = test.get("difficulty", "Unknown")
            
            # Convert ObjectIds to strings
            attempt["_id"] = str(attempt["_id"])
            attempt["user_id"] = str(attempt["user_id"])
            attempt["test_id"] = str(attempt["test_id"])
            
            formatted_attempts.append(attempt)

        total_attempts = await database.db.test_attempts.count_documents(query)

        return {
            "success": True,
            "data": formatted_attempts,
            "pagination": {
                "skip": skip,
                "limit": limit,
                "total": total_attempts
            }
        }

    except Exception as e:
        logger.error(f"Error getting test attempts: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get test attempts")

@router.get("/tests/search")
async def search_tests(
    q: str = Query(..., min_length=2),
    limit: int = Query(10, ge=1, le=50)
):
    """Search tests by title, description, or tags."""
    try:
        query = {
            "is_active": True,
            "$or": [
                {"title": {"$regex": q, "$options": "i"}},
                {"description": {"$regex": q, "$options": "i"}},
                {"tags": {"$regex": q, "$options": "i"}},
                {"category": {"$regex": q, "$options": "i"}}
            ]
        }

        tests = await database.db.tests.find(query).limit(limit).to_list(length=limit)
        
        # Format results
        results = []
        for test in tests:
            results.append({
                "id": str(test["_id"]),
                "title": test.get("title", ""),
                "description": test.get("description", "")[:100] + "...",
                "type": test.get("type", ""),
                "difficulty": test.get("difficulty", ""),
                "is_premium": test.get("is_premium", False)
            })

        return {
            "success": True,
            "data": results
        }

    except Exception as e:
        logger.error(f"Error searching tests: {str(e)}")
        raise HTTPException(status_code=500, detail="Search failed")

# Helper functions
def generate_ai_feedback(percentage: float, test_type: str, difficulty: str) -> str:
    """Generate AI-powered feedback based on test performance."""
    
    if percentage >= 90:
        feedback_templates = [
            "Exceptional performance! You demonstrate strong analytical skills and excellent preparation.",
            "Outstanding result! Your understanding of the concepts is clearly evident.",
            "Excellent work! You're well-prepared for the actual SSB interview process."
        ]
    elif percentage >= 80:
        feedback_templates = [
            "Very good performance! Focus on reviewing the questions you missed for even better results.",
            "Strong showing! A bit more practice in weak areas will boost your confidence.",
            "Good job! You're on the right track. Keep practicing regularly."
        ]
    elif percentage >= 70:
        feedback_templates = [
            "Decent performance. Focus on understanding the underlying concepts better.",
            "You're making progress. Regular practice will help improve your scores.",
            "Fair attempt. Consider reviewing study materials and taking more practice tests."
        ]
    elif percentage >= 60:
        feedback_templates = [
            "Needs improvement. Focus on fundamental concepts and regular practice.",
            "Below expectations. Consider seeking guidance from our expert coaches.",
            "Room for significant improvement. Dedicate more time to preparation."
        ]
    else:
        feedback_templates = [
            "Requires significant improvement. Consider enrolling in our comprehensive preparation program.",
            "Focus on building strong fundamentals. Our coaches can help you improve.",
            "Substantial preparation needed. Regular practice and expert guidance are recommended."
        ]
    
    base_feedback = random.choice(feedback_templates)
    
    # Add specific suggestions based on test type
    if test_type == "OIR":
        base_feedback += " Pay special attention to logical reasoning and mathematical problems."
    elif test_type == "PPDT":
        base_feedback += " Work on your observation skills and story-writing abilities."
    elif test_type == "SRT":
        base_feedback += " Focus on developing practical problem-solving approaches."
    
    return base_feedback

async def update_user_gamification(user_id: str, score: int, percentage: float):
    """Update user's gamification data based on test performance."""
    try:
        # Calculate points based on performance
        points = 0
        if percentage >= 90:
            points = 50
        elif percentage >= 80:
            points = 40
        elif percentage >= 70:
            points = 30
        elif percentage >= 60:
            points = 20
        else:
            points = 10

        # Update gamification record
        await database.db.gamification.update_one(
            {"user_id": ObjectId(user_id)},
            {
                "$inc": {
                    "points": points,
                    "tests_completed": 1,
                    "total_study_time": 60  # Assume 60 minutes study time per test
                }
            }
        )
        
        # Check for level up (every 500 points)
        gamification = await database.db.gamification.find_one({"user_id": ObjectId(user_id)})
        if gamification:
            new_level = (gamification.get("points", 0) // 500) + 1
            if new_level > gamification.get("level", 1):
                await database.db.gamification.update_one(
                    {"user_id": ObjectId(user_id)},
                    {"$set": {"level": new_level}}
                )

    except Exception as e:
        logger.error(f"Error updating gamification for user {user_id}: {str(e)}")
        # Don't raise exception as this is not critical