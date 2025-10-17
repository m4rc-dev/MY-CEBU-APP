from fastapi import FastAPI, APIRouter, HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, EmailStr
from typing import List, Optional
import uuid
from datetime import datetime, timedelta
from passlib.context import CryptContext
import jwt
from bson import ObjectId
import random
import string

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Security
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security = HTTPBearer()
SECRET_KEY = "cebu-city-services-secret-key-change-in-production"
ALGORITHM = "HS256"

# Create the main app without a prefix
app = FastAPI()

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# ============ MODELS ============

class UserRegister(BaseModel):
    username: str
    password: str
    barangay: str
    role: str = "user"  # user or admin

class UserLogin(BaseModel):
    username: str
    password: str

class User(BaseModel):
    id: str
    username: str
    barangay: str
    role: str
    created_at: datetime

class PostCreate(BaseModel):
    title: str
    description: str
    barangay: str
    category: str  # Infrastructure, Safety, Cleanliness, Utilities, Others
    images: List[str] = []  # base64 images

class Post(BaseModel):
    id: str
    title: str
    description: str
    barangay: str
    category: str
    images: List[str]
    author_id: str
    author_username: str
    upvotes: List[str] = []  # user IDs who upvoted
    upvote_count: int = 0
    comment_count: int = 0
    status: str = "pending"  # pending, in_progress, resolved
    created_at: datetime

class CommentCreate(BaseModel):
    text: str

class Comment(BaseModel):
    id: str
    post_id: str
    author_id: str
    author_username: str
    text: str
    created_at: datetime

class StatusUpdate(BaseModel):
    status: str

# ============ AUTH HELPERS ============

def create_token(user_id: str, username: str, role: str):
    payload = {
        "user_id": user_id,
        "username": username,
        "role": role,
        "exp": datetime.utcnow() + timedelta(days=30)
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)

def verify_token(token: str):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except:
        raise HTTPException(status_code=401, detail="Invalid token")

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    token = credentials.credentials
    payload = verify_token(token)
    user = await db.users.find_one({"_id": ObjectId(payload["user_id"])})
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    return {
        "id": str(user["_id"]),
        "username": user["username"],
        "role": user["role"],
        "barangay": user["barangay"]
    }

# ============ AUTH ROUTES ============

@api_router.post("/auth/register")
async def register(user_data: UserRegister):
    # Check if user exists
    existing = await db.users.find_one({"username": user_data.username})
    if existing:
        raise HTTPException(status_code=400, detail="Username already exists")
    
    # Hash password
    hashed_password = pwd_context.hash(user_data.password)
    
    # Create user
    user_doc = {
        "username": user_data.username,
        "password": hashed_password,
        "barangay": user_data.barangay,
        "role": user_data.role,
        "created_at": datetime.utcnow()
    }
    
    result = await db.users.insert_one(user_doc)
    user_id = str(result.inserted_id)
    
    token = create_token(user_id, user_data.username, user_data.role)
    
    return {
        "token": token,
        "user": {
            "id": user_id,
            "username": user_data.username,
            "barangay": user_data.barangay,
            "role": user_data.role
        }
    }

@api_router.post("/auth/login")
async def login(user_data: UserLogin):
    user = await db.users.find_one({"username": user_data.username})
    if not user or not pwd_context.verify(user_data.password, user["password"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    user_id = str(user["_id"])
    token = create_token(user_id, user["username"], user["role"])
    
    return {
        "token": token,
        "user": {
            "id": user_id,
            "username": user["username"],
            "barangay": user["barangay"],
            "role": user["role"]
        }
    }

@api_router.get("/auth/me")
async def get_me(current_user = Depends(get_current_user)):
    return current_user

# ============ POST ROUTES ============

@api_router.get("/posts")
async def get_posts(
    barangay: Optional[str] = None,
    category: Optional[str] = None,
    status_filter: Optional[str] = None
):
    query = {}
    if barangay:
        query["barangay"] = barangay
    if category:
        query["category"] = category
    if status_filter:
        query["status"] = status_filter
    
    posts = await db.posts.find(query).sort("created_at", -1).to_list(1000)
    
    result = []
    for post in posts:
        result.append({
            "id": str(post["_id"]),
            "title": post["title"],
            "description": post["description"],
            "barangay": post["barangay"],
            "category": post["category"],
            "images": post.get("images", []),
            "author_id": post["author_id"],
            "author_username": post["author_username"],
            "upvotes": post.get("upvotes", []),
            "upvote_count": len(post.get("upvotes", [])),
            "comment_count": post.get("comment_count", 0),
            "status": post.get("status", "pending"),
            "created_at": post["created_at"].isoformat()
        })
    
    return result

@api_router.post("/posts")
async def create_post(post_data: PostCreate, current_user = Depends(get_current_user)):
    post_doc = {
        "title": post_data.title,
        "description": post_data.description,
        "barangay": post_data.barangay,
        "category": post_data.category,
        "images": post_data.images,
        "author_id": current_user["id"],
        "author_username": current_user["username"],
        "upvotes": [],
        "comment_count": 0,
        "status": "pending",
        "created_at": datetime.utcnow()
    }
    
    result = await db.posts.insert_one(post_doc)
    
    return {
        "id": str(result.inserted_id),
        "title": post_data.title,
        "description": post_data.description,
        "barangay": post_data.barangay,
        "category": post_data.category,
        "images": post_data.images,
        "author_id": current_user["id"],
        "author_username": current_user["username"],
        "upvotes": [],
        "upvote_count": 0,
        "comment_count": 0,
        "status": "pending",
        "created_at": post_doc["created_at"].isoformat()
    }

@api_router.get("/posts/{post_id}")
async def get_post(post_id: str):
    try:
        post = await db.posts.find_one({"_id": ObjectId(post_id)})
        if not post:
            raise HTTPException(status_code=404, detail="Post not found")
        
        return {
            "id": str(post["_id"]),
            "title": post["title"],
            "description": post["description"],
            "barangay": post["barangay"],
            "category": post["category"],
            "images": post.get("images", []),
            "author_id": post["author_id"],
            "author_username": post["author_username"],
            "upvotes": post.get("upvotes", []),
            "upvote_count": len(post.get("upvotes", [])),
            "comment_count": post.get("comment_count", 0),
            "status": post.get("status", "pending"),
            "created_at": post["created_at"].isoformat()
        }
    except:
        raise HTTPException(status_code=400, detail="Invalid post ID")

@api_router.post("/posts/{post_id}/upvote")
async def upvote_post(post_id: str, current_user = Depends(get_current_user)):
    try:
        post = await db.posts.find_one({"_id": ObjectId(post_id)})
        if not post:
            raise HTTPException(status_code=404, detail="Post not found")
        
        upvotes = post.get("upvotes", [])
        user_id = current_user["id"]
        
        # Toggle upvote
        if user_id in upvotes:
            upvotes.remove(user_id)
        else:
            upvotes.append(user_id)
        
        await db.posts.update_one(
            {"_id": ObjectId(post_id)},
            {"$set": {"upvotes": upvotes}}
        )
        
        return {"upvote_count": len(upvotes), "upvoted": user_id in upvotes}
    except:
        raise HTTPException(status_code=400, detail="Invalid post ID")

@api_router.patch("/posts/{post_id}/status")
async def update_post_status(
    post_id: str,
    status_data: StatusUpdate,
    current_user = Depends(get_current_user)
):
    if current_user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Only admins can update status")
    
    try:
        await db.posts.update_one(
            {"_id": ObjectId(post_id)},
            {"$set": {"status": status_data.status}}
        )
        return {"message": "Status updated"}
    except:
        raise HTTPException(status_code=400, detail="Invalid post ID")

# ============ COMMENT ROUTES ============

@api_router.get("/posts/{post_id}/comments")
async def get_comments(post_id: str):
    comments = await db.comments.find({"post_id": post_id}).sort("created_at", 1).to_list(1000)
    
    result = []
    for comment in comments:
        result.append({
            "id": str(comment["_id"]),
            "post_id": comment["post_id"],
            "author_id": comment["author_id"],
            "author_username": comment["author_username"],
            "text": comment["text"],
            "created_at": comment["created_at"].isoformat()
        })
    
    return result

@api_router.post("/posts/{post_id}/comments")
async def create_comment(
    post_id: str,
    comment_data: CommentCreate,
    current_user = Depends(get_current_user)
):
    try:
        # Verify post exists
        post = await db.posts.find_one({"_id": ObjectId(post_id)})
        if not post:
            raise HTTPException(status_code=404, detail="Post not found")
        
        comment_doc = {
            "post_id": post_id,
            "author_id": current_user["id"],
            "author_username": current_user["username"],
            "text": comment_data.text,
            "created_at": datetime.utcnow()
        }
        
        result = await db.comments.insert_one(comment_doc)
        
        # Update comment count
        await db.posts.update_one(
            {"_id": ObjectId(post_id)},
            {"$inc": {"comment_count": 1}}
        )
        
        return {
            "id": str(result.inserted_id),
            "post_id": post_id,
            "author_id": current_user["id"],
            "author_username": current_user["username"],
            "text": comment_data.text,
            "created_at": comment_doc["created_at"].isoformat()
        }
    except:
        raise HTTPException(status_code=400, detail="Invalid post ID")

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
