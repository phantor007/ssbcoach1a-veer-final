"""
SSB Coach 1A Backend - Blog Routes
Blog posts, articles, and comments management
"""

from fastapi import APIRouter, HTTPException, Depends, Query
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
from bson import ObjectId
import logging
import re

from services.database import database
from routes.auth import get_current_user

logger = logging.getLogger(__name__)
router = APIRouter()

# Pydantic models
class BlogPostResponse(BaseModel):
    id: str
    title: str
    slug: str
    excerpt: str
    category: str
    tags: List[str]
    author: str
    status: str
    views: int
    likes: int
    created_at: datetime

class BlogComment(BaseModel):
    post_id: str
    comment_text: str
    parent_id: Optional[str] = None

@router.get("/blog")
async def get_blog_posts(
    limit: int = Query(10, ge=1, le=50),
    skip: int = Query(0, ge=0),
    category: Optional[str] = Query(None),
    tag: Optional[str] = Query(None),
    author: Optional[str] = Query(None),
    is_featured: Optional[bool] = Query(None),
    search: Optional[str] = Query(None)
):
    """Get list of blog posts with filters."""
    try:
        # Build query filters
        query = {"status": "published"}
        
        if category:
            query["category"] = category
        if tag:
            query["tags"] = {"$in": [tag]}
        if author:
            query["author"] = {"$regex": author, "$options": "i"}
        if is_featured is not None:
            query["is_featured"] = is_featured
        if search:
            query["$or"] = [
                {"title": {"$regex": search, "$options": "i"}},
                {"excerpt": {"$regex": search, "$options": "i"}},
                {"content": {"$regex": search, "$options": "i"}},
                {"tags": {"$regex": search, "$options": "i"}}
            ]

        # Get blog posts from database
        posts = await database.db.blog.find(query).sort("created_at", -1).skip(skip).limit(limit).to_list(length=limit)
        
        # Format response (exclude full content for list view)
        formatted_posts = []
        for post in posts:
            post["_id"] = str(post["_id"])
            # Remove full content for performance
            post.pop("content", None)
            formatted_posts.append(post)

        total_posts = await database.db.blog.count_documents(query)

        return {
            "success": True,
            "data": formatted_posts,
            "pagination": {
                "skip": skip,
                "limit": limit,
                "total": total_posts
            }
        }

    except Exception as e:
        logger.error(f"Error getting blog posts: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get blog posts")

@router.get("/blog/{slug}")
async def get_blog_post(slug: str):
    """Get detailed blog post by slug."""
    try:
        # Get blog post from database
        post = await database.db.blog.find_one({"slug": slug, "status": "published"})
        if not post:
            raise HTTPException(status_code=404, detail="Blog post not found")

        # Increment view count
        await database.db.blog.update_one(
            {"_id": post["_id"]},
            {"$inc": {"views": 1}}
        )
        
        # Get comments for this post
        comments = await database.db.blog_comments.find(
            {"post_id": post["_id"], "status": "approved"}
        ).sort("created_at", -1).to_list(length=None)

        # Format comments with user information
        formatted_comments = []
        for comment in comments:
            user = await database.db.users.find_one({"_id": comment["user_id"]})
            formatted_comments.append({
                "id": str(comment["_id"]),
                "user_name": f"{user['first_name']} {user['last_name']}" if user else "Anonymous",
                "comment_text": comment["comment_text"],
                "parent_id": str(comment["parent_id"]) if comment.get("parent_id") else None,
                "created_at": comment["created_at"]
            })

        # Format response
        post["_id"] = str(post["_id"])
        post["comments"] = formatted_comments
        post["comment_count"] = len(formatted_comments)

        return {
            "success": True,
            "data": post
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting blog post {slug}: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get blog post")

@router.post("/blog/{post_id}/comments")
async def add_blog_comment(
    post_id: str,
    comment_data: BlogComment,
    current_user: dict = Depends(get_current_user)
):
    """Add a comment to a blog post."""
    try:
        # Verify blog post exists
        post = await database.db.blog.find_one({"_id": ObjectId(post_id), "status": "published"})
        if not post:
            raise HTTPException(status_code=404, detail="Blog post not found")

        # Validate comment text
        if not comment_data.comment_text or len(comment_data.comment_text.strip()) < 10:
            raise HTTPException(status_code=400, detail="Comment must be at least 10 characters long")

        # Create comment
        comment_doc = {
            "post_id": ObjectId(post_id),
            "user_id": ObjectId(current_user["_id"]),
            "comment_text": comment_data.comment_text.strip(),
            "parent_id": ObjectId(comment_data.parent_id) if comment_data.parent_id else None,
            "status": "approved",  # Auto-approve for now, could add moderation later
            "created_at": datetime.utcnow()
        }

        result = await database.db.blog_comments.insert_one(comment_doc)

        return {
            "success": True,
            "message": "Comment added successfully",
            "data": {
                "comment_id": str(result.inserted_id)
            }
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error adding comment to blog post {post_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to add comment")

@router.post("/blog/{post_id}/like")
async def like_blog_post(
    post_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Like or unlike a blog post."""
    try:
        # Verify blog post exists
        post = await database.db.blog.find_one({"_id": ObjectId(post_id), "status": "published"})
        if not post:
            raise HTTPException(status_code=404, detail="Blog post not found")

        # Check if user has already liked this post
        existing_like = await database.db.blog_likes.find_one({
            "post_id": ObjectId(post_id),
            "user_id": ObjectId(current_user["_id"])
        })

        if existing_like:
            # Unlike the post
            await database.db.blog_likes.delete_one({"_id": existing_like["_id"]})
            await database.db.blog.update_one(
                {"_id": ObjectId(post_id)},
                {"$inc": {"likes": -1}}
            )
            message = "Post unliked successfully"
            liked = False
        else:
            # Like the post
            like_doc = {
                "post_id": ObjectId(post_id),
                "user_id": ObjectId(current_user["_id"]),
                "created_at": datetime.utcnow()
            }
            await database.db.blog_likes.insert_one(like_doc)
            await database.db.blog.update_one(
                {"_id": ObjectId(post_id)},
                {"$inc": {"likes": 1}}
            )
            message = "Post liked successfully"
            liked = True

        return {
            "success": True,
            "message": message,
            "data": {
                "liked": liked
            }
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error liking blog post {post_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to like post")

@router.get("/blog/search")
async def search_blog_posts(
    q: str = Query(..., min_length=2),
    limit: int = Query(10, ge=1, le=50)
):
    """Search blog posts by title, content, or tags."""
    try:
        query = {
            "status": "published",
            "$or": [
                {"title": {"$regex": q, "$options": "i"}},
                {"excerpt": {"$regex": q, "$options": "i"}},
                {"content": {"$regex": q, "$options": "i"}},
                {"tags": {"$regex": q, "$options": "i"}},
                {"category": {"$regex": q, "$options": "i"}}
            ]
        }

        posts = await database.db.blog.find(query).limit(limit).to_list(length=limit)
        
        # Format results
        results = []
        for post in posts:
            results.append({
                "id": str(post["_id"]),
                "title": post.get("title", ""),
                "slug": post.get("slug", ""),
                "excerpt": post.get("excerpt", ""),
                "category": post.get("category", ""),
                "author": post.get("author", ""),
                "created_at": post.get("created_at")
            })

        return {
            "success": True,
            "data": results
        }

    except Exception as e:
        logger.error(f"Error searching blog posts: {str(e)}")
        raise HTTPException(status_code=500, detail="Search failed")

@router.get("/blog/categories")
async def get_blog_categories():
    """Get list of all blog categories."""
    try:
        # Get distinct categories from published posts
        categories = await database.db.blog.distinct("category", {"status": "published"})
        
        # Count posts in each category
        category_counts = []
        for category in categories:
            count = await database.db.blog.count_documents({
                "category": category,
                "status": "published"
            })
            category_counts.append({
                "name": category,
                "count": count
            })

        # Sort by post count
        category_counts.sort(key=lambda x: x["count"], reverse=True)

        return {
            "success": True,
            "data": category_counts
        }

    except Exception as e:
        logger.error(f"Error getting blog categories: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get categories")

@router.get("/blog/tags")
async def get_blog_tags():
    """Get list of all blog tags."""
    try:
        # Get all tags from published posts
        posts = await database.db.blog.find(
            {"status": "published"}, 
            {"tags": 1}
        ).to_list(length=None)
        
        # Count tag usage
        tag_counts = {}
        for post in posts:
            for tag in post.get("tags", []):
                tag_counts[tag] = tag_counts.get(tag, 0) + 1

        # Convert to list and sort by usage
        tag_list = [{"name": tag, "count": count} for tag, count in tag_counts.items()]
        tag_list.sort(key=lambda x: x["count"], reverse=True)

        return {
            "success": True,
            "data": tag_list
        }

    except Exception as e:
        logger.error(f"Error getting blog tags: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get tags")

# Helper functions
def generate_slug(title: str) -> str:
    """Generate URL-friendly slug from title."""
    # Convert to lowercase and replace spaces with hyphens
    slug = re.sub(r'[^\w\s-]', '', title.lower())
    slug = re.sub(r'[-\s]+', '-', slug)
    return slug.strip('-')