"""
SSB Coach 1A Backend - Centers Routes
SSB selection centers information and reviews management
"""

from fastapi import APIRouter, HTTPException, Depends, Query
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
from bson import ObjectId
import logging

from services.database import database
from routes.auth import get_current_user

logger = logging.getLogger(__name__)
router = APIRouter()

# Pydantic models
class CenterResponse(BaseModel):
    id: str
    name: str
    location: str
    service_branch: str
    address: str
    facilities: List[str]
    rating: float
    total_reviews: int

class CenterReview(BaseModel):
    center_id: str
    rating: int
    review_text: str
    experience_date: Optional[str] = None

@router.get("/centers")
async def get_centers(
    limit: int = Query(20, ge=1, le=100),
    skip: int = Query(0, ge=0),
    service_branch: Optional[str] = Query(None),
    location: Optional[str] = Query(None),
    search: Optional[str] = Query(None)
):
    """Get list of SSB centers with filters."""
    try:
        # Build query filters
        query = {"is_active": True}
        
        if service_branch:
            query["service_branch"] = service_branch
        if location:
            query["location"] = {"$regex": location, "$options": "i"}
        if search:
            query["$or"] = [
                {"name": {"$regex": search, "$options": "i"}},
                {"location": {"$regex": search, "$options": "i"}},
                {"address": {"$regex": search, "$options": "i"}}
            ]

        # Get centers from database
        centers = await database.db.centers.find(query).sort("rating", -1).skip(skip).limit(limit).to_list(length=limit)
        
        # Format response
        formatted_centers = []
        for center in centers:
            center["_id"] = str(center["_id"])
            formatted_centers.append(center)

        total_centers = await database.db.centers.count_documents(query)

        return {
            "success": True,
            "data": formatted_centers,
            "pagination": {
                "skip": skip,
                "limit": limit,
                "total": total_centers
            }
        }

    except Exception as e:
        logger.error(f"Error getting centers: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get centers")

@router.get("/centers/{center_id}")
async def get_center(center_id: str):
    """Get detailed center information."""
    try:
        # Get center from database
        center = await database.db.centers.find_one({"_id": ObjectId(center_id), "is_active": True})
        if not center:
            raise HTTPException(status_code=404, detail="Center not found")

        # Get recent reviews
        reviews = await database.db.center_reviews.find(
            {"center_id": ObjectId(center_id)}
        ).sort("created_at", -1).limit(10).to_list(length=10)

        # Format reviews
        formatted_reviews = []
        for review in reviews:
            user = await database.db.users.find_one({"_id": review["user_id"]})
            formatted_reviews.append({
                "id": str(review["_id"]),
                "user_name": f"{user['first_name']} {user['last_name'][0]}." if user else "Anonymous",
                "rating": review["rating"],
                "review_text": review["review_text"],
                "experience_date": review.get("experience_date"),
                "created_at": review["created_at"]
            })

        # Format response
        center["_id"] = str(center["_id"])
        center["reviews"] = formatted_reviews

        return {
            "success": True,
            "data": center
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting center {center_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get center")

@router.post("/centers/{center_id}/reviews")
async def add_center_review(
    center_id: str,
    review_data: CenterReview,
    current_user: dict = Depends(get_current_user)
):
    """Add a review for an SSB center."""
    try:
        # Verify center exists
        center = await database.db.centers.find_one({"_id": ObjectId(center_id), "is_active": True})
        if not center:
            raise HTTPException(status_code=404, detail="Center not found")

        # Check if user has already reviewed this center
        existing_review = await database.db.center_reviews.find_one({
            "user_id": ObjectId(current_user["_id"]),
            "center_id": ObjectId(center_id)
        })

        if existing_review:
            raise HTTPException(status_code=400, detail="You have already reviewed this center")

        # Validate rating
        if not 1 <= review_data.rating <= 5:
            raise HTTPException(status_code=400, detail="Rating must be between 1 and 5")

        # Create review
        review_doc = {
            "user_id": ObjectId(current_user["_id"]),
            "center_id": ObjectId(center_id),
            "rating": review_data.rating,
            "review_text": review_data.review_text,
            "experience_date": review_data.experience_date,
            "created_at": datetime.utcnow()
        }

        result = await database.db.center_reviews.insert_one(review_doc)

        # Update center's average rating
        await update_center_rating(center_id)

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
        logger.error(f"Error adding review for center {center_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to add review")

@router.get("/centers/search")
async def search_centers(
    q: str = Query(..., min_length=2),
    limit: int = Query(10, ge=1, le=50)
):
    """Search centers by name, location, or service branch."""
    try:
        query = {
            "is_active": True,
            "$or": [
                {"name": {"$regex": q, "$options": "i"}},
                {"location": {"$regex": q, "$options": "i"}},
                {"service_branch": {"$regex": q, "$options": "i"}},
                {"address": {"$regex": q, "$options": "i"}}
            ]
        }

        centers = await database.db.centers.find(query).limit(limit).to_list(length=limit)
        
        # Format results
        results = []
        for center in centers:
            results.append({
                "id": str(center["_id"]),
                "name": center.get("name", ""),
                "location": center.get("location", ""),
                "service_branch": center.get("service_branch", ""),
                "rating": center.get("rating", 0),
                "total_reviews": center.get("total_reviews", 0)
            })

        return {
            "success": True,
            "data": results
        }

    except Exception as e:
        logger.error(f"Error searching centers: {str(e)}")
        raise HTTPException(status_code=500, detail="Search failed")

# Helper functions
async def update_center_rating(center_id: str):
    """Update center's average rating based on all reviews."""
    try:
        # Get all reviews for this center
        reviews = await database.db.center_reviews.find({"center_id": ObjectId(center_id)}).to_list(length=None)
        
        if reviews:
            total_rating = sum(review["rating"] for review in reviews)
            average_rating = round(total_rating / len(reviews), 1)
            total_reviews = len(reviews)
            
            # Update center document
            await database.db.centers.update_one(
                {"_id": ObjectId(center_id)},
                {
                    "$set": {
                        "rating": average_rating,
                        "total_reviews": total_reviews,
                        "updated_at": datetime.utcnow()
                    }
                }
            )
            
            logger.info(f"Updated center {center_id} rating to {average_rating} based on {total_reviews} reviews")
            
    except Exception as e:
        logger.error(f"Error updating center rating for {center_id}: {str(e)}")