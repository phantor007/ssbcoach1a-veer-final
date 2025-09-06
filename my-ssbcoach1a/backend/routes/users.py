"""
SSB Coach 1A Backend - User Management Routes
User profile management, statistics, and user-related operations
"""

from fastapi import APIRouter, HTTPException, Depends, Query
from pydantic import BaseModel, EmailStr
from typing import Optional, List
from datetime import datetime, timedelta
from bson import ObjectId
import logging

from services.database import database
from routes.auth import get_current_user

logger = logging.getLogger(__name__)
router = APIRouter()

# Pydantic models
class UserUpdate(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    phone: Optional[str] = None
    date_of_birth: Optional[str] = None
    bio: Optional[str] = None

class UserStats(BaseModel):
    tests_taken: int
    tests_completed: int
    average_score: float
    total_study_time: int
    points: int
    level: int
    badges: List[str]
    streak_days: int

@router.get("/users/{user_id}")
async def get_user(user_id: str, current_user: dict = Depends(get_current_user)):
    """Get user profile information."""
    try:
        # Check if user is accessing their own profile or is admin
        if current_user["_id"] != user_id and current_user["role"] not in ["admin", "super_admin"]:
            raise HTTPException(status_code=403, detail="Access denied")

        # Get user from database
        user = await database.db.users.find_one({"_id": ObjectId(user_id)})
        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        # Remove sensitive information
        user.pop("password", None)
        user["_id"] = str(user["_id"])

        return {
            "success": True,
            "data": user
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting user {user_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get user")

@router.put("/users/{user_id}")
async def update_user(user_id: str, user_data: UserUpdate, current_user: dict = Depends(get_current_user)):
    """Update user profile information."""
    try:
        # Check if user is updating their own profile or is admin
        if current_user["_id"] != user_id and current_user["role"] not in ["admin", "super_admin"]:
            raise HTTPException(status_code=403, detail="Access denied")

        # Prepare update data
        update_data = {k: v for k, v in user_data.dict().items() if v is not None}
        update_data["updated_at"] = datetime.utcnow()

        # Update user
        result = await database.db.users.update_one(
            {"_id": ObjectId(user_id)},
            {"$set": update_data}
        )

        if result.matched_count == 0:
            raise HTTPException(status_code=404, detail="User not found")

        return {
            "success": True,
            "message": "Profile updated successfully"
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating user {user_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to update user")

@router.get("/users/{user_id}/stats")
async def get_user_stats(user_id: str, current_user: dict = Depends(get_current_user)):
    """Get comprehensive user statistics."""
    try:
        # Check access permissions
        if current_user["_id"] != user_id and current_user["role"] not in ["admin", "super_admin"]:
            raise HTTPException(status_code=403, detail="Access denied")

        # Get test attempts statistics
        test_attempts = await database.db.test_attempts.find({"user_id": ObjectId(user_id)}).to_list(length=None)
        
        # Calculate stats
        tests_taken = len(test_attempts)
        completed_attempts = [attempt for attempt in test_attempts if attempt.get("status") == "completed"]
        tests_completed = len(completed_attempts)
        
        average_score = 0
        if completed_attempts:
            total_score = sum(attempt.get("percentage", 0) for attempt in completed_attempts)
            average_score = round(total_score / len(completed_attempts), 1)

        # Get gamification data
        gamification = await database.db.gamification.find_one({"user_id": ObjectId(user_id)})
        if not gamification:
            gamification = {
                "points": 0,
                "level": 1,
                "badges": [],
                "streak_days": 0,
                "total_study_time": 0
            }

        stats = {
            "tests_taken": tests_taken,
            "tests_completed": tests_completed,
            "average_score": average_score,
            "total_study_time": gamification.get("total_study_time", 0),
            "points": gamification.get("points", 0),
            "level": gamification.get("level", 1),
            "badges": gamification.get("badges", []),
            "streak_days": gamification.get("streak_days", 0)
        }

        return {
            "success": True,
            "data": stats
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting user stats {user_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get user statistics")

@router.get("/users/{user_id}/test-attempts")
async def get_user_test_attempts(
    user_id: str, 
    current_user: dict = Depends(get_current_user),
    limit: int = Query(10, ge=1, le=100),
    skip: int = Query(0, ge=0)
):
    """Get user's test attempts with pagination."""
    try:
        # Check access permissions
        if current_user["_id"] != user_id and current_user["role"] not in ["admin", "super_admin"]:
            raise HTTPException(status_code=403, detail="Access denied")

        # Get test attempts
        attempts = await database.db.test_attempts.find(
            {"user_id": ObjectId(user_id)}
        ).sort("created_at", -1).skip(skip).limit(limit).to_list(length=limit)

        # Get test details for each attempt
        for attempt in attempts:
            test = await database.db.tests.find_one({"_id": attempt["test_id"]})
            if test:
                attempt["test_title"] = test.get("title", "Unknown Test")
                attempt["test_type"] = test.get("type", "Unknown")
            
            # Convert ObjectIds to strings
            attempt["_id"] = str(attempt["_id"])
            attempt["user_id"] = str(attempt["user_id"])
            attempt["test_id"] = str(attempt["test_id"])

        return {
            "success": True,
            "data": attempts,
            "pagination": {
                "skip": skip,
                "limit": limit,
                "total": await database.db.test_attempts.count_documents({"user_id": ObjectId(user_id)})
            }
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting user test attempts {user_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get test attempts")

@router.post("/users/{user_id}/upload-avatar")
async def upload_avatar(user_id: str, current_user: dict = Depends(get_current_user)):
    """Upload user avatar image."""
    try:
        # Check if user is updating their own profile or is admin
        if current_user["_id"] != user_id and current_user["role"] not in ["admin", "super_admin"]:
            raise HTTPException(status_code=403, detail="Access denied")

        # TODO: Implement file upload logic
        # For now, return success message
        return {
            "success": True,
            "message": "Avatar upload feature coming soon"
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error uploading avatar for user {user_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to upload avatar")

# Admin only endpoints
@router.get("/users")
async def get_all_users(
    current_user: dict = Depends(get_current_user),
    limit: int = Query(20, ge=1, le=100),
    skip: int = Query(0, ge=0),
    search: Optional[str] = Query(None)
):
    """Get all users (admin only)."""
    try:
        # Check admin access
        if current_user["role"] not in ["admin", "super_admin"]:
            raise HTTPException(status_code=403, detail="Admin access required")

        # Build query
        query = {}
        if search:
            query["$or"] = [
                {"first_name": {"$regex": search, "$options": "i"}},
                {"last_name": {"$regex": search, "$options": "i"}},
                {"email": {"$regex": search, "$options": "i"}},
                {"username": {"$regex": search, "$options": "i"}}
            ]

        # Get users
        users = await database.db.users.find(query).sort("created_at", -1).skip(skip).limit(limit).to_list(length=limit)

        # Remove sensitive information
        for user in users:
            user.pop("password", None)
            user["_id"] = str(user["_id"])

        total_users = await database.db.users.count_documents(query)

        return {
            "success": True,
            "data": users,
            "pagination": {
                "skip": skip,
                "limit": limit,
                "total": total_users
            }
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting all users: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get users")

@router.delete("/users/{user_id}")
async def delete_user(user_id: str, current_user: dict = Depends(get_current_user)):
    """Delete user (admin only)."""
    try:
        # Check admin access
        if current_user["role"] not in ["super_admin"]:
            raise HTTPException(status_code=403, detail="Super admin access required")

        # Don't allow deleting self
        if current_user["_id"] == user_id:
            raise HTTPException(status_code=400, detail="Cannot delete your own account")

        # Soft delete by updating status
        result = await database.db.users.update_one(
            {"_id": ObjectId(user_id)},
            {
                "$set": {
                    "status": "deleted",
                    "deleted_at": datetime.utcnow()
                }
            }
        )

        if result.matched_count == 0:
            raise HTTPException(status_code=404, detail="User not found")

        return {
            "success": True,
            "message": "User deleted successfully"
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting user {user_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to delete user")

@router.get("/users/check-username/{username}")
async def check_username_availability(username: str):
    """Check if username is available."""
    try:
        existing_user = await database.db.users.find_one({"username": username})
        
        return {
            "available": existing_user is None,
            "message": "Username is available" if existing_user is None else "Username is already taken"
        }

    except Exception as e:
        logger.error(f"Error checking username availability: {str(e)}")
        return {
            "available": False,
            "message": "Unable to check username availability"
        }

@router.get("/users/check-email/{email}")
async def check_email_availability(email: str):
    """Check if email is available."""
    try:
        existing_user = await database.db.users.find_one({"email": email})
        
        return {
            "available": existing_user is None,
            "message": "Email is available" if existing_user is None else "Email is already registered"
        }

    except Exception as e:
        logger.error(f"Error checking email availability: {str(e)}")
        return {
            "available": False,
            "message": "Unable to check email availability"
        }