"""
SSB Coach 1A Backend - Coaches Routes
Expert coaches management, booking sessions, and reviews
"""

from fastapi import APIRouter, HTTPException, Depends, Query
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime, timedelta
from bson import ObjectId
import logging

from services.database import database
from routes.auth import get_current_user

logger = logging.getLogger(__name__)
router = APIRouter()

# Pydantic models
class CoachResponse(BaseModel):
    id: str
    name: str
    rank: str
    service_branch: str
    specialization: str
    experience_years: int
    rating: float
    total_reviews: int
    hourly_rate: int
    is_featured: bool

class SessionBooking(BaseModel):
    coach_id: str
    session_type: str
    preferred_date: str
    preferred_time: str
    message: Optional[str] = None

class CoachReview(BaseModel):
    coach_id: str
    rating: int
    review_text: str

@router.get("/coaches")
async def get_coaches(
    limit: int = Query(20, ge=1, le=100),
    skip: int = Query(0, ge=0),
    service_branch: Optional[str] = Query(None),
    specialization: Optional[str] = Query(None),
    min_rating: Optional[float] = Query(None),
    max_rate: Optional[int] = Query(None),
    is_featured: Optional[bool] = Query(None),
    search: Optional[str] = Query(None)
):
    """Get list of available coaches with filters."""
    try:
        # Build query filters
        query = {"is_active": True}
        
        if service_branch:
            query["service_branch"] = service_branch
        if specialization:
            query["specialization"] = {"$regex": specialization, "$options": "i"}
        if min_rating is not None:
            query["rating"] = {"$gte": min_rating}
        if max_rate is not None:
            query["hourly_rate"] = {"$lte": max_rate}
        if is_featured is not None:
            query["is_featured"] = is_featured
        if search:
            query["$or"] = [
                {"name": {"$regex": search, "$options": "i"}},
                {"specialization": {"$regex": search, "$options": "i"}},
                {"bio": {"$regex": search, "$options": "i"}}
            ]

        # Get coaches from database
        coaches = await database.db.coaches.find(query).sort("rating", -1).skip(skip).limit(limit).to_list(length=limit)
        
        # Format response
        formatted_coaches = []
        for coach in coaches:
            coach["_id"] = str(coach["_id"])
            formatted_coaches.append(coach)

        total_coaches = await database.db.coaches.count_documents(query)

        return {
            "success": True,
            "data": formatted_coaches,
            "pagination": {
                "skip": skip,
                "limit": limit,
                "total": total_coaches
            }
        }

    except Exception as e:
        logger.error(f"Error getting coaches: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get coaches")

@router.get("/coaches/{coach_id}")
async def get_coach(coach_id: str):
    """Get detailed coach information."""
    try:
        # Get coach from database
        coach = await database.db.coaches.find_one({"_id": ObjectId(coach_id), "is_active": True})
        if not coach:
            raise HTTPException(status_code=404, detail="Coach not found")

        # Get recent reviews
        reviews = await database.db.coach_reviews.find(
            {"coach_id": ObjectId(coach_id)}
        ).sort("created_at", -1).limit(5).to_list(length=5)

        # Format reviews
        formatted_reviews = []
        for review in reviews:
            user = await database.db.users.find_one({"_id": review["user_id"]})
            formatted_reviews.append({
                "id": str(review["_id"]),
                "user_name": f"{user['first_name']} {user['last_name'][0]}." if user else "Anonymous",
                "rating": review["rating"],
                "review_text": review["review_text"],
                "created_at": review["created_at"]
            })

        # Format response
        coach["_id"] = str(coach["_id"])
        coach["reviews"] = formatted_reviews

        return {
            "success": True,
            "data": coach
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting coach {coach_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get coach")

@router.post("/coaches/{coach_id}/book")
async def book_coach_session(
    coach_id: str,
    booking_data: SessionBooking,
    current_user: dict = Depends(get_current_user)
):
    """Book a session with a coach."""
    try:
        # Verify coach exists
        coach = await database.db.coaches.find_one({"_id": ObjectId(coach_id), "is_active": True})
        if not coach:
            raise HTTPException(status_code=404, detail="Coach not found")

        # Check if user has premium access for coach sessions
        user_role = current_user.get("role", "student")
        if not user_role.endswith("premium_student") and user_role not in ["admin", "super_admin"]:
            raise HTTPException(status_code=403, detail="Premium membership required for coach sessions")

        # Create booking
        booking_doc = {
            "user_id": ObjectId(current_user["_id"]),
            "coach_id": ObjectId(coach_id),
            "session_type": booking_data.session_type,
            "preferred_date": booking_data.preferred_date,
            "preferred_time": booking_data.preferred_time,
            "message": booking_data.message,
            "status": "pending",
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow()
        }

        result = await database.db.coach_bookings.insert_one(booking_doc)
        booking_id = str(result.inserted_id)

        return {
            "success": True,
            "data": {
                "booking_id": booking_id,
                "coach_name": coach["name"],
                "status": "pending"
            },
            "message": "Session booking request submitted successfully. The coach will contact you soon."
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error booking session with coach {coach_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to book session")

@router.post("/coaches/{coach_id}/reviews")
async def add_coach_review(
    coach_id: str,
    review_data: CoachReview,
    current_user: dict = Depends(get_current_user)
):
    """Add a review for a coach."""
    try:
        # Verify coach exists
        coach = await database.db.coaches.find_one({"_id": ObjectId(coach_id), "is_active": True})
        if not coach:
            raise HTTPException(status_code=404, detail="Coach not found")

        # Check if user has already reviewed this coach
        existing_review = await database.db.coach_reviews.find_one({
            "user_id": ObjectId(current_user["_id"]),
            "coach_id": ObjectId(coach_id)
        })

        if existing_review:
            raise HTTPException(status_code=400, detail="You have already reviewed this coach")

        # Validate rating
        if not 1 <= review_data.rating <= 5:
            raise HTTPException(status_code=400, detail="Rating must be between 1 and 5")

        # Create review
        review_doc = {
            "user_id": ObjectId(current_user["_id"]),
            "coach_id": ObjectId(coach_id),
            "rating": review_data.rating,
            "review_text": review_data.review_text,
            "created_at": datetime.utcnow()
        }

        result = await database.db.coach_reviews.insert_one(review_doc)

        # Update coach's average rating
        await update_coach_rating(coach_id)

        return {
            "success": True,
            "message": "Review added successfully",
            "data": {
                "review_id": str(result.inserted_id)
            }
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error adding review for coach {coach_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to add review")

@router.get("/coaches/search")
async def search_coaches(
    q: str = Query(..., min_length=2),
    limit: int = Query(10, ge=1, le=50)
):
    """Search coaches by name, specialization, or service branch."""
    try:
        query = {
            "is_active": True,
            "$or": [
                {"name": {"$regex": q, "$options": "i"}},
                {"specialization": {"$regex": q, "$options": "i"}},
                {"service_branch": {"$regex": q, "$options": "i"}},
                {"bio": {"$regex": q, "$options": "i"}}
            ]
        }

        coaches = await database.db.coaches.find(query).limit(limit).to_list(length=limit)
        
        # Format results
        results = []
        for coach in coaches:
            results.append({
                "id": str(coach["_id"]),
                "name": coach.get("name", ""),
                "rank": coach.get("rank", ""),
                "service_branch": coach.get("service_branch", ""),
                "specialization": coach.get("specialization", ""),
                "rating": coach.get("rating", 0),
                "hourly_rate": coach.get("hourly_rate", 0)
            })

        return {
            "success": True,
            "data": results
        }

    except Exception as e:
        logger.error(f"Error searching coaches: {str(e)}")
        raise HTTPException(status_code=500, detail="Search failed")

@router.get("/coach-bookings")
async def get_user_bookings(
    current_user: dict = Depends(get_current_user),
    limit: int = Query(10, ge=1, le=100),
    skip: int = Query(0, ge=0),
    status: Optional[str] = Query(None)
):
    """Get user's coach session bookings."""
    try:
        # Build query
        query = {"user_id": ObjectId(current_user["_id"])}
        if status:
            query["status"] = status

        # Get bookings
        bookings = await database.db.coach_bookings.find(query).sort("created_at", -1).skip(skip).limit(limit).to_list(length=limit)
        
        # Get coach details for each booking
        formatted_bookings = []
        for booking in bookings:
            coach = await database.db.coaches.find_one({"_id": booking["coach_id"]})
            if coach:
                booking["coach_name"] = coach.get("name", "Unknown Coach")
                booking["coach_rank"] = coach.get("rank", "")
                booking["coach_service_branch"] = coach.get("service_branch", "")
            
            # Convert ObjectIds to strings
            booking["_id"] = str(booking["_id"])
            booking["user_id"] = str(booking["user_id"])
            booking["coach_id"] = str(booking["coach_id"])
            
            formatted_bookings.append(booking)

        total_bookings = await database.db.coach_bookings.count_documents(query)

        return {
            "success": True,
            "data": formatted_bookings,
            "pagination": {
                "skip": skip,
                "limit": limit,
                "total": total_bookings
            }
        }

    except Exception as e:
        logger.error(f"Error getting user bookings: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get bookings")

# Helper functions
async def update_coach_rating(coach_id: str):
    """Update coach's average rating based on all reviews."""
    try:
        # Get all reviews for this coach
        reviews = await database.db.coach_reviews.find({"coach_id": ObjectId(coach_id)}).to_list(length=None)
        
        if reviews:
            total_rating = sum(review["rating"] for review in reviews)
            average_rating = round(total_rating / len(reviews), 1)
            total_reviews = len(reviews)
            
            # Update coach document
            await database.db.coaches.update_one(
                {"_id": ObjectId(coach_id)},
                {
                    "$set": {
                        "rating": average_rating,
                        "total_reviews": total_reviews,
                        "updated_at": datetime.utcnow()
                    }
                }
            )
            
            logger.info(f"Updated coach {coach_id} rating to {average_rating} based on {total_reviews} reviews")
            
    except Exception as e:
        logger.error(f"Error updating coach rating for {coach_id}: {str(e)}")