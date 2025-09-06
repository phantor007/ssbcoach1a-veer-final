"""
SSB Coach 1A Backend - Authentication Routes
User authentication, registration, login, and token management
"""

from fastapi import APIRouter, HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, EmailStr, Field
from typing import Optional
from datetime import datetime, timedelta
import bcrypt
import jwt
import logging
from bson import ObjectId

from services.database import database
from config.settings import settings

logger = logging.getLogger(__name__)
router = APIRouter()
security = HTTPBearer()

# Pydantic models
class UserRegister(BaseModel):
    first_name: str = Field(..., min_length=2, max_length=50)
    last_name: str = Field(..., min_length=2, max_length=50)
    username: str = Field(..., min_length=3, max_length=30)
    email: EmailStr
    password: str = Field(..., min_length=8)
    phone: Optional[str] = None
    date_of_birth: Optional[str] = None

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int

class UserResponse(BaseModel):
    id: str
    username: str
    email: str
    first_name: str
    last_name: str
    role: str
    status: str
    created_at: datetime

# Helper functions
def hash_password(password: str) -> str:
    """Hash password using bcrypt."""
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def verify_password(password: str, hashed: str) -> bool:
    """Verify password against hash."""
    return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))

def create_access_token(user_id: str, email: str) -> str:
    """Create JWT access token."""
    expire = datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    payload = {
        "user_id": user_id,
        "email": email,
        "exp": expire,
        "iat": datetime.utcnow(),
        "type": "access"
    }
    return jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.ALGORITHM)

def create_refresh_token(user_id: str) -> str:
    """Create JWT refresh token."""
    expire = datetime.utcnow() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    payload = {
        "user_id": user_id,
        "exp": expire,
        "iat": datetime.utcnow(),
        "type": "refresh"
    }
    return jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.ALGORITHM)

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """Get current user from JWT token."""
    try:
        # Decode JWT token
        payload = jwt.decode(credentials.credentials, settings.JWT_SECRET, algorithms=[settings.ALGORITHM])
        
        if payload.get("type") != "access":
            raise HTTPException(status_code=401, detail="Invalid token type")
        
        user_id = payload.get("user_id")
        if user_id is None:
            raise HTTPException(status_code=401, detail="Invalid token")
        
        # Get user from database
        user = await database.db.users.find_one({"_id": ObjectId(user_id)})
        if user is None:
            raise HTTPException(status_code=401, detail="User not found")
        
        if user.get("status") != "active":
            raise HTTPException(status_code=401, detail="User account is inactive")
        
        # Convert ObjectId to string
        user["_id"] = str(user["_id"])
        return user
        
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired")
    except jwt.JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")

# Authentication routes
@router.post("/register", response_model=dict)
async def register_user(user_data: UserRegister):
    """Register a new user."""
    try:
        # Check if user already exists
        existing_user = await database.db.users.find_one({
            "$or": [
                {"email": user_data.email},
                {"username": user_data.username}
            ]
        })
        
        if existing_user:
            if existing_user.get("email") == user_data.email:
                raise HTTPException(status_code=400, detail="Email already registered")
            else:
                raise HTTPException(status_code=400, detail="Username already taken")
        
        # Hash password
        hashed_password = hash_password(user_data.password)
        
        # Create user document
        user_doc = {
            "username": user_data.username,
            "email": user_data.email,
            "first_name": user_data.first_name,
            "last_name": user_data.last_name,
            "password": hashed_password,
            "phone": user_data.phone,
            "date_of_birth": user_data.date_of_birth,
            "role": "student",
            "status": "active",
            "email_verified": False,
            "profile_image": None,
            "preferences": {
                "notifications": True,
                "newsletter": True
            },
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow()
        }
        
        # Insert user
        result = await database.db.users.insert_one(user_doc)
        user_id = str(result.inserted_id)
        
        # Create tokens
        access_token = create_access_token(user_id, user_data.email)
        refresh_token = create_refresh_token(user_id)
        
        # Initialize user gamification record
        gamification_doc = {
            "user_id": ObjectId(user_id),
            "points": 0,
            "level": 1,
            "badges": [],
            "streak_days": 0,
            "tests_completed": 0,
            "total_study_time": 0,
            "achievements": [],
            "created_at": datetime.utcnow()
        }
        await database.db.gamification.insert_one(gamification_doc)
        
        logger.info(f"New user registered: {user_data.email}")
        
        return {
            "success": True,
            "message": "User registered successfully",
            "data": {
                "user": {
                    "id": user_id,
                    "username": user_data.username,
                    "email": user_data.email,
                    "first_name": user_data.first_name,
                    "last_name": user_data.last_name,
                    "role": "student"
                },
                "tokens": {
                    "access_token": access_token,
                    "refresh_token": refresh_token,
                    "token_type": "bearer",
                    "expires_in": settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
                }
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Registration error: {str(e)}")
        raise HTTPException(status_code=500, detail="Registration failed")

@router.post("/login", response_model=dict)
async def login_user(user_data: UserLogin):
    """Authenticate user and return tokens."""
    try:
        # Find user by email
        user = await database.db.users.find_one({"email": user_data.email})
        
        if not user or not verify_password(user_data.password, user["password"]):
            raise HTTPException(status_code=401, detail="Invalid email or password")
        
        if user.get("status") != "active":
            raise HTTPException(status_code=401, detail="Account is inactive")
        
        user_id = str(user["_id"])
        
        # Create tokens
        access_token = create_access_token(user_id, user["email"])
        refresh_token = create_refresh_token(user_id)
        
        # Update last login
        await database.db.users.update_one(
            {"_id": user["_id"]},
            {"$set": {"last_login": datetime.utcnow()}}
        )
        
        logger.info(f"User logged in: {user['email']}")
        
        return {
            "success": True,
            "message": "Login successful",
            "data": {
                "user": {
                    "id": user_id,
                    "username": user["username"],
                    "email": user["email"],
                    "first_name": user["first_name"],
                    "last_name": user["last_name"],
                    "role": user["role"]
                },
                "tokens": {
                    "access_token": access_token,
                    "refresh_token": refresh_token,
                    "token_type": "bearer",
                    "expires_in": settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
                }
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Login error: {str(e)}")
        raise HTTPException(status_code=500, detail="Login failed")

@router.post("/refresh", response_model=dict)
async def refresh_token(refresh_token: str):
    """Refresh access token using refresh token."""
    try:
        # Decode refresh token
        payload = jwt.decode(refresh_token, settings.JWT_SECRET, algorithms=[settings.ALGORITHM])
        
        if payload.get("type") != "refresh":
            raise HTTPException(status_code=401, detail="Invalid token type")
        
        user_id = payload.get("user_id")
        if user_id is None:
            raise HTTPException(status_code=401, detail="Invalid token")
        
        # Get user from database
        user = await database.db.users.find_one({"_id": ObjectId(user_id)})
        if user is None or user.get("status") != "active":
            raise HTTPException(status_code=401, detail="User not found or inactive")
        
        # Create new tokens
        new_access_token = create_access_token(user_id, user["email"])
        new_refresh_token = create_refresh_token(user_id)
        
        return {
            "success": True,
            "data": {
                "access_token": new_access_token,
                "refresh_token": new_refresh_token,
                "token_type": "bearer",
                "expires_in": settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
            }
        }
        
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Refresh token has expired")
    except jwt.JWTError:
        raise HTTPException(status_code=401, detail="Invalid refresh token")
    except Exception as e:
        logger.error(f"Token refresh error: {str(e)}")
        raise HTTPException(status_code=500, detail="Token refresh failed")

@router.get("/me", response_model=dict)
async def get_current_user_info(current_user: dict = Depends(get_current_user)):
    """Get current user information."""
    return {
        "success": True,
        "data": {
            "id": current_user["_id"],
            "username": current_user["username"],
            "email": current_user["email"],
            "first_name": current_user["first_name"],
            "last_name": current_user["last_name"],
            "role": current_user["role"],
            "status": current_user["status"],
            "profile_image": current_user.get("profile_image"),
            "phone": current_user.get("phone"),
            "created_at": current_user["created_at"]
        }
    }

@router.post("/logout", response_model=dict)
async def logout_user(current_user: dict = Depends(get_current_user)):
    """Logout user (client should discard tokens)."""
    logger.info(f"User logged out: {current_user['email']}")
    
    return {
        "success": True,
        "message": "Logged out successfully"
    }

@router.post("/forgot-password", response_model=dict)
async def forgot_password(email: EmailStr):
    """Send password reset email."""
    try:
        user = await database.db.users.find_one({"email": email})
        
        if user:
            # In a real implementation, send password reset email
            logger.info(f"Password reset requested for: {email}")
        
        # Always return success for security (don't reveal if email exists)
        return {
            "success": True,
            "message": "If your email is registered, you will receive password reset instructions"
        }
        
    except Exception as e:
        logger.error(f"Forgot password error: {str(e)}")
        raise HTTPException(status_code=500, detail="Password reset failed")

@router.post("/verify-email", response_model=dict)
async def verify_email(token: str):
    """Verify user email address."""
    try:
        # Decode verification token
        payload = jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.ALGORITHM])
        
        user_id = payload.get("user_id")
        if user_id is None:
            raise HTTPException(status_code=400, detail="Invalid verification token")
        
        # Update user email verification status
        result = await database.db.users.update_one(
            {"_id": ObjectId(user_id)},
            {"$set": {"email_verified": True, "updated_at": datetime.utcnow()}}
        )
        
        if result.modified_count == 0:
            raise HTTPException(status_code=404, detail="User not found")
        
        logger.info(f"Email verified for user: {user_id}")
        
        return {
            "success": True,
            "message": "Email verified successfully"
        }
        
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=400, detail="Verification token has expired")
    except jwt.JWTError:
        raise HTTPException(status_code=400, detail="Invalid verification token")
    except Exception as e:
        logger.error(f"Email verification error: {str(e)}")
        raise HTTPException(status_code=500, detail="Email verification failed")