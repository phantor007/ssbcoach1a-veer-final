"""
SSB Coach 1A Backend - Analytics Routes
User analytics, platform statistics, and performance tracking
"""

from fastapi import APIRouter, HTTPException, Depends, Query
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta
from bson import ObjectId
import logging

from services.database import database
from routes.auth import get_current_user

logger = logging.getLogger(__name__)
router = APIRouter()

# Pydantic models
class AnalyticsEvent(BaseModel):
    event_type: str
    event_data: Dict[str, Any]
    page_url: Optional[str] = None
    user_agent: Optional[str] = None

class UserAnalytics(BaseModel):
    user_id: str
    performance_trend: List[Dict[str, Any]]
    subject_breakdown: List[Dict[str, Any]]
    study_time_distribution: List[Dict[str, Any]]

@router.post("/analytics/event")
async def track_event(
    event: AnalyticsEvent,
    current_user: Optional[dict] = Depends(get_current_user)
):
    """Track user analytics event."""
    try:
        # Create analytics document
        analytics_doc = {
            "user_id": ObjectId(current_user["_id"]) if current_user else None,
            "event_type": event.event_type,
            "event_data": event.event_data,
            "page_url": event.page_url,
            "user_agent": event.user_agent,
            "timestamp": datetime.utcnow(),
            "date": datetime.utcnow().strftime("%Y-%m-%d")
        }

        await database.db.analytics.insert_one(analytics_doc)

        return {
            "success": True,
            "message": "Event tracked successfully"
        }

    except Exception as e:
        logger.error(f"Error tracking analytics event: {str(e)}")
        # Don't raise exception as analytics should not break user experience
        return {
            "success": False,
            "message": "Failed to track event"
        }

@router.get("/analytics/users/{user_id}")
async def get_user_analytics(
    user_id: str,
    current_user: dict = Depends(get_current_user),
    days: int = Query(30, ge=1, le=365)
):
    """Get detailed analytics for a specific user."""
    try:
        # Check permissions
        if current_user["_id"] != user_id and current_user["role"] not in ["admin", "super_admin"]:
            raise HTTPException(status_code=403, detail="Access denied")

        # Date range for analysis
        end_date = datetime.utcnow()
        start_date = end_date - timedelta(days=days)

        # Get user's test attempts for performance trend
        test_attempts = await database.db.test_attempts.find({
            "user_id": ObjectId(user_id),
            "created_at": {"$gte": start_date, "$lte": end_date},
            "status": "completed"
        }).sort("created_at", 1).to_list(length=None)

        # Calculate performance trend
        performance_trend = []
        for attempt in test_attempts:
            test = await database.db.tests.find_one({"_id": attempt["test_id"]})
            performance_trend.append({
                "date": attempt["created_at"].strftime("%Y-%m-%d"),
                "score": attempt.get("percentage", 0),
                "test_type": test.get("type", "Unknown") if test else "Unknown",
                "test_title": test.get("title", "Unknown") if test else "Unknown"
            })

        # Calculate subject breakdown
        subject_breakdown = {}
        for attempt in test_attempts:
            test = await database.db.tests.find_one({"_id": attempt["test_id"]})
            if test:
                test_type = test.get("type", "Other")
                if test_type not in subject_breakdown:
                    subject_breakdown[test_type] = {
                        "total_attempts": 0,
                        "average_score": 0,
                        "total_score": 0
                    }
                
                subject_breakdown[test_type]["total_attempts"] += 1
                subject_breakdown[test_type]["total_score"] += attempt.get("percentage", 0)
                subject_breakdown[test_type]["average_score"] = round(
                    subject_breakdown[test_type]["total_score"] / subject_breakdown[test_type]["total_attempts"], 2
                )

        # Convert to list format
        subject_list = [
            {
                "subject": subject,
                "attempts": data["total_attempts"],
                "average_score": data["average_score"]
            }
            for subject, data in subject_breakdown.items()
        ]

        # Get study time distribution (mock data - would need actual time tracking)
        study_time_distribution = [
            {"day": "Monday", "minutes": 45},
            {"day": "Tuesday", "minutes": 60},
            {"day": "Wednesday", "minutes": 30},
            {"day": "Thursday", "minutes": 75},
            {"day": "Friday", "minutes": 50},
            {"day": "Saturday", "minutes": 90},
            {"day": "Sunday", "minutes": 40}
        ]

        # Identify weak areas based on performance
        weak_areas = []
        for subject, data in subject_breakdown.items():
            if data["average_score"] < 70:
                weak_areas.append({
                    "subject": subject,
                    "average_score": data["average_score"],
                    "attempts": data["total_attempts"],
                    "improvement_needed": 70 - data["average_score"]
                })

        weak_areas.sort(key=lambda x: x["improvement_needed"], reverse=True)

        return {
            "success": True,
            "data": {
                "performance_trend": performance_trend,
                "subject_breakdown": subject_list,
                "study_time_distribution": study_time_distribution,
                "weak_areas": weak_areas[:5],  # Top 5 weak areas
                "summary": {
                    "total_tests": len(test_attempts),
                    "average_score": round(sum(attempt.get("percentage", 0) for attempt in test_attempts) / len(test_attempts), 2) if test_attempts else 0,
                    "total_study_time": sum(item["minutes"] for item in study_time_distribution),
                    "date_range": {
                        "start": start_date.strftime("%Y-%m-%d"),
                        "end": end_date.strftime("%Y-%m-%d")
                    }
                }
            }
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting user analytics for {user_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get analytics")

@router.get("/analytics/platform")
async def get_platform_analytics(
    current_user: dict = Depends(get_current_user),
    days: int = Query(30, ge=1, le=365)
):
    """Get platform-wide analytics (admin only)."""
    try:
        # Check admin permissions
        if current_user["role"] not in ["admin", "super_admin"]:
            raise HTTPException(status_code=403, detail="Admin access required")

        # Date range for analysis
        end_date = datetime.utcnow()
        start_date = end_date - timedelta(days=days)

        # User registration trend
        daily_registrations = []
        current_date = start_date
        while current_date <= end_date:
            day_start = current_date.replace(hour=0, minute=0, second=0, microsecond=0)
            day_end = day_start + timedelta(days=1)
            
            count = await database.db.users.count_documents({
                "created_at": {"$gte": day_start, "$lt": day_end}
            })
            
            daily_registrations.append({
                "date": current_date.strftime("%Y-%m-%d"),
                "registrations": count
            })
            
            current_date += timedelta(days=1)

        # Test activity trend
        daily_tests = []
        current_date = start_date
        while current_date <= end_date:
            day_start = current_date.replace(hour=0, minute=0, second=0, microsecond=0)
            day_end = day_start + timedelta(days=1)
            
            count = await database.db.test_attempts.count_documents({
                "created_at": {"$gte": day_start, "$lt": day_end},
                "status": "completed"
            })
            
            daily_tests.append({
                "date": current_date.strftime("%Y-%m-%d"),
                "tests_completed": count
            })
            
            current_date += timedelta(days=1)

        # Overall platform statistics
        total_users = await database.db.users.count_documents({})
        active_users = await database.db.users.count_documents({
            "last_login": {"$gte": start_date}
        })
        total_tests = await database.db.test_attempts.count_documents({
            "status": "completed"
        })
        premium_users = await database.db.users.count_documents({
            "role": {"$regex": "premium"}
        })

        # Popular test types
        test_type_stats = await database.db.test_attempts.aggregate([
            {
                "$match": {
                    "created_at": {"$gte": start_date, "$lte": end_date},
                    "status": "completed"
                }
            },
            {
                "$lookup": {
                    "from": "tests",
                    "localField": "test_id",
                    "foreignField": "_id",
                    "as": "test_info"
                }
            },
            {
                "$unwind": "$test_info"
            },
            {
                "$group": {
                    "_id": "$test_info.type",
                    "count": {"$sum": 1},
                    "average_score": {"$avg": "$percentage"}
                }
            },
            {
                "$sort": {"count": -1}
            }
        ]).to_list(length=None)

        return {
            "success": True,
            "data": {
                "overview": {
                    "total_users": total_users,
                    "active_users": active_users,
                    "total_tests_completed": total_tests,
                    "premium_users": premium_users,
                    "conversion_rate": round((premium_users / total_users * 100), 2) if total_users > 0 else 0
                },
                "user_registration_trend": daily_registrations,
                "test_activity_trend": daily_tests,
                "popular_test_types": [
                    {
                        "type": stat["_id"],
                        "attempts": stat["count"],
                        "average_score": round(stat["average_score"], 2)
                    }
                    for stat in test_type_stats
                ],
                "date_range": {
                    "start": start_date.strftime("%Y-%m-%d"),
                    "end": end_date.strftime("%Y-%m-%d")
                }
            }
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting platform analytics: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get platform analytics")

@router.get("/stats")
async def get_platform_stats():
    """Get public platform statistics."""
    try:
        # Get basic platform statistics
        total_users = await database.db.users.count_documents({})
        total_tests = await database.db.tests.count_documents({"is_active": True})
        total_coaches = await database.db.coaches.count_documents({"is_active": True})
        completed_tests = await database.db.test_attempts.count_documents({"status": "completed"})

        # Calculate average success rate (mock calculation)
        avg_scores = await database.db.test_attempts.aggregate([
            {"$match": {"status": "completed"}},
            {"$group": {"_id": None, "average": {"$avg": "$percentage"}}}
        ]).to_list(length=1)

        success_rate = round(avg_scores[0]["average"], 0) if avg_scores else 87

        return {
            "success": True,
            "data": {
                "total_users": total_users,
                "total_tests": total_tests,
                "total_coaches": total_coaches,
                "completed_test_attempts": completed_tests,
                "success_rate": success_rate
            }
        }

    except Exception as e:
        logger.error(f"Error getting platform stats: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get platform statistics")

@router.get("/analytics/dashboard")
async def get_dashboard_analytics(
    current_user: dict = Depends(get_current_user)
):
    """Get analytics data for user dashboard."""
    try:
        user_id = current_user["_id"]
        
        # Get recent test performance
        recent_attempts = await database.db.test_attempts.find({
            "user_id": ObjectId(user_id),
            "status": "completed"
        }).sort("created_at", -1).limit(10).to_list(length=10)

        # Calculate trends
        if len(recent_attempts) >= 2:
            latest_scores = [attempt.get("percentage", 0) for attempt in recent_attempts[:5]]
            previous_scores = [attempt.get("percentage", 0) for attempt in recent_attempts[5:]]
            
            latest_avg = sum(latest_scores) / len(latest_scores) if latest_scores else 0
            previous_avg = sum(previous_scores) / len(previous_scores) if previous_scores else latest_avg
            
            trend = "improving" if latest_avg > previous_avg else "declining" if latest_avg < previous_avg else "stable"
            trend_percentage = round(abs(latest_avg - previous_avg), 1)
        else:
            trend = "insufficient_data"
            trend_percentage = 0

        # Get study streak
        gamification = await database.db.gamification.find_one({"user_id": ObjectId(user_id)})
        streak_days = gamification.get("streak_days", 0) if gamification else 0

        # Get upcoming goals (mock data)
        goals = [
            {
                "title": "Complete 5 more tests this month",
                "progress": min((len(recent_attempts) / 5) * 100, 100),
                "target": 5,
                "current": len(recent_attempts)
            },
            {
                "title": "Achieve 80% average score",
                "progress": min((latest_avg / 80) * 100, 100) if recent_attempts else 0,
                "target": 80,
                "current": round(latest_avg, 1) if recent_attempts else 0
            }
        ]

        return {
            "success": True,
            "data": {
                "performance_trend": {
                    "trend": trend,
                    "percentage": trend_percentage,
                    "latest_average": round(latest_avg, 1) if recent_attempts else 0
                },
                "study_streak": streak_days,
                "goals": goals,
                "recent_test_count": len(recent_attempts)
            }
        }

    except Exception as e:
        logger.error(f"Error getting dashboard analytics: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get dashboard analytics")