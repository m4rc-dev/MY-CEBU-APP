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
SECRET_KEY = "cebu-city-services-secret-2025"
ALGORITHM = "HS256"

app = FastAPI()
api_router = APIRouter(prefix="/api")

# ============ MODELS ============

class UserRegister(BaseModel):
    email: EmailStr
    phone: str
    password: str
    name: str
    role: str = "resident"  # resident, staff, admin
    barangay: Optional[str] = None
    department: Optional[str] = None

class SendOTP(BaseModel):
    email: EmailStr

class VerifyOTP(BaseModel):
    email: EmailStr
    otp_code: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class CategoryCreate(BaseModel):
    name: str
    description: str
    icon: str = "folder"

class ServiceRequestCreate(BaseModel):
    title: str
    description: str
    category_id: str
    location_text: Optional[str] = None
    location_coords: Optional[dict] = None  # {lat, lng}
    photos: List[str] = []
    contact_phone: Optional[str] = None

class StatusUpdate(BaseModel):
    status: str
    notes: str = ""

class AssignStaff(BaseModel):
    staff_id: str

class DirectoryCreate(BaseModel):
    name: str
    department: str
    phone: str
    email: str
    type: str = "office"  # office or emergency
    active: bool = True

# ============ HELPERS ============

def generate_otp():
    return ''.join(random.choices(string.digits, k=6))

def create_token(user_id: str, email: str, role: str):
    payload = {
        "user_id": user_id,
        "email": email,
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
        "email": user["email"],
        "name": user["name"],
        "role": user["role"],
        "phone": user.get("phone"),
        "barangay": user.get("barangay"),
        "department": user.get("department"),
        "verified": user.get("verified", False)
    }

def require_role(allowed_roles: List[str]):
    async def role_checker(current_user = Depends(get_current_user)):
        if current_user["role"] not in allowed_roles:
            raise HTTPException(status_code=403, detail="Insufficient permissions")
        return current_user
    return role_checker

# ============ AUTH ROUTES ============

@api_router.post("/auth/register")
async def register(user_data: UserRegister):
    existing = await db.users.find_one({"email": user_data.email})
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    hashed_password = pwd_context.hash(user_data.password)
    otp_code = generate_otp()
    
    user_doc = {
        "email": user_data.email,
        "phone": user_data.phone,
        "password": hashed_password,
        "name": user_data.name,
        "role": user_data.role,
        "barangay": user_data.barangay,
        "department": user_data.department,
        "otp_code": otp_code,
        "otp_expiry": datetime.utcnow() + timedelta(minutes=10),
        "verified": False,
        "created_at": datetime.utcnow()
    }
    
    result = await db.users.insert_one(user_doc)
    user_id = str(result.inserted_id)
    
    # Simulate sending email (in production, use real email service)
    print(f"📧 OTP for {user_data.email}: {otp_code}")
    
    return {
        "message": "Registration successful. Check your email for OTP.",
        "email": user_data.email,
        "otp_code": otp_code  # In production, remove this!
    }

@api_router.post("/auth/send-otp")
async def send_otp(data: SendOTP):
    user = await db.users.find_one({"email": data.email})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    otp_code = generate_otp()
    await db.users.update_one(
        {"_id": user["_id"]},
        {"$set": {
            "otp_code": otp_code,
            "otp_expiry": datetime.utcnow() + timedelta(minutes=10)
        }}
    )
    
    print(f"📧 OTP for {data.email}: {otp_code}")
    
    return {
        "message": "OTP sent to your email",
        "otp_code": otp_code  # In production, remove this!
    }

@api_router.post("/auth/verify-otp")
async def verify_otp(data: VerifyOTP):
    user = await db.users.find_one({"email": data.email})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    if user.get("otp_code") != data.otp_code:
        raise HTTPException(status_code=400, detail="Invalid OTP")
    
    if user.get("otp_expiry") < datetime.utcnow():
        raise HTTPException(status_code=400, detail="OTP expired")
    
    await db.users.update_one(
        {"_id": user["_id"]},
        {"$set": {"verified": True}}
    )
    
    user_id = str(user["_id"])
    token = create_token(user_id, user["email"], user["role"])
    
    return {
        "token": token,
        "user": {
            "id": user_id,
            "email": user["email"],
            "name": user["name"],
            "role": user["role"],
            "phone": user.get("phone"),
            "barangay": user.get("barangay"),
            "department": user.get("department"),
            "verified": True
        }
    }

@api_router.post("/auth/login")
async def login(user_data: UserLogin):
    user = await db.users.find_one({"email": user_data.email})
    if not user or not pwd_context.verify(user_data.password, user["password"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    if not user.get("verified", False):
        raise HTTPException(status_code=403, detail="Please verify your email first")
    
    user_id = str(user["_id"])
    token = create_token(user_id, user["email"], user["role"])
    
    return {
        "token": token,
        "user": {
            "id": user_id,
            "email": user["email"],
            "name": user["name"],
            "role": user["role"],
            "phone": user.get("phone"),
            "barangay": user.get("barangay"),
            "department": user.get("department"),
            "verified": True
        }
    }

@api_router.get("/auth/me")
async def get_me(current_user = Depends(get_current_user)):
    return current_user

# ============ CATEGORY ROUTES ============

@api_router.get("/categories")
async def get_categories():
    categories = await db.categories.find({"active": True}).to_list(1000)
    return [{
        "id": str(cat["_id"]),
        "name": cat["name"],
        "description": cat.get("description", ""),
        "icon": cat.get("icon", "folder")
    } for cat in categories]

@api_router.post("/categories")
async def create_category(
    category_data: CategoryCreate,
    current_user = Depends(require_role(["admin"]))
):
    cat_doc = {
        "name": category_data.name,
        "description": category_data.description,
        "icon": category_data.icon,
        "active": True,
        "created_at": datetime.utcnow()
    }
    result = await db.categories.insert_one(cat_doc)
    return {"id": str(result.inserted_id), **cat_doc}

@api_router.patch("/categories/{category_id}")
async def update_category(
    category_id: str,
    category_data: CategoryCreate,
    current_user = Depends(require_role(["admin"]))
):
    await db.categories.update_one(
        {"_id": ObjectId(category_id)},
        {"$set": {
            "name": category_data.name,
            "description": category_data.description,
            "icon": category_data.icon
        }}
    )
    return {"message": "Category updated"}

@api_router.delete("/categories/{category_id}")
async def delete_category(
    category_id: str,
    current_user = Depends(require_role(["admin"]))
):
    await db.categories.update_one(
        {"_id": ObjectId(category_id)},
        {"$set": {"active": False}}
    )
    return {"message": "Category deleted"}

# ============ SERVICE REQUEST ROUTES ============

@api_router.post("/requests")
async def create_request(
    request_data: ServiceRequestCreate,
    current_user = Depends(require_role(["resident"]))
):
    req_doc = {
        "title": request_data.title,
        "description": request_data.description,
        "category_id": request_data.category_id,
        "location_text": request_data.location_text,
        "location_coords": request_data.location_coords,
        "photos": request_data.photos,
        "contact_phone": request_data.contact_phone or current_user["phone"],
        "resident_id": current_user["id"],
        "resident_name": current_user["name"],
        "resident_email": current_user["email"],
        "assigned_staff_id": None,
        "assigned_staff_name": None,
        "status": "submitted",
        "priority": "medium",
        "created_at": datetime.utcnow(),
        "updated_at": datetime.utcnow()
    }
    
    result = await db.service_requests.insert_one(req_doc)
    request_id = str(result.inserted_id)
    
    # Add to history
    await db.request_history.insert_one({
        "request_id": request_id,
        "status": "submitted",
        "notes": "Request submitted",
        "changed_by_id": current_user["id"],
        "changed_by_name": current_user["name"],
        "timestamp": datetime.utcnow()
    })
    
    return {
        "id": request_id,
        "message": "Request submitted successfully",
        "status": "submitted"
    }

@api_router.get("/requests")
async def get_requests(
    status_filter: Optional[str] = None,
    category_id: Optional[str] = None,
    current_user = Depends(get_current_user)
):
    query = {}
    
    # Role-based filtering
    if current_user["role"] == "resident":
        query["resident_id"] = current_user["id"]
    elif current_user["role"] == "staff":
        query["assigned_staff_id"] = current_user["id"]
    
    if status_filter:
        query["status"] = status_filter
    if category_id:
        query["category_id"] = category_id
    
    requests = await db.service_requests.find(query).sort("created_at", -1).to_list(1000)
    
    result = []
    for req in requests:
        # Get category name
        category = await db.categories.find_one({"_id": ObjectId(req["category_id"])})
        
        result.append({
            "id": str(req["_id"]),
            "title": req["title"],
            "description": req["description"],
            "category_id": req["category_id"],
            "category_name": category["name"] if category else "Unknown",
            "location_text": req.get("location_text"),
            "location_coords": req.get("location_coords"),
            "photos": req.get("photos", []),
            "contact_phone": req.get("contact_phone"),
            "resident_id": req["resident_id"],
            "resident_name": req["resident_name"],
            "assigned_staff_id": req.get("assigned_staff_id"),
            "assigned_staff_name": req.get("assigned_staff_name"),
            "status": req["status"],
            "priority": req.get("priority", "medium"),
            "created_at": req["created_at"].isoformat(),
            "updated_at": req["updated_at"].isoformat()
        })
    
    return result

@api_router.get("/requests/all")
async def get_all_requests(
    status_filter: Optional[str] = None,
    current_user = Depends(require_role(["staff", "admin"]))
):
    query = {}
    if status_filter:
        query["status"] = status_filter
    
    requests = await db.service_requests.find(query).sort("created_at", -1).to_list(1000)
    
    result = []
    for req in requests:
        category = await db.categories.find_one({"_id": ObjectId(req["category_id"])})
        
        result.append({
            "id": str(req["_id"]),
            "title": req["title"],
            "description": req["description"],
            "category_id": req["category_id"],
            "category_name": category["name"] if category else "Unknown",
            "location_text": req.get("location_text"),
            "location_coords": req.get("location_coords"),
            "photos": req.get("photos", []),
            "contact_phone": req.get("contact_phone"),
            "resident_id": req["resident_id"],
            "resident_name": req["resident_name"],
            "assigned_staff_id": req.get("assigned_staff_id"),
            "assigned_staff_name": req.get("assigned_staff_name"),
            "status": req["status"],
            "priority": req.get("priority", "medium"),
            "created_at": req["created_at"].isoformat(),
            "updated_at": req["updated_at"].isoformat()
        })
    
    return result

@api_router.get("/requests/{request_id}")
async def get_request(request_id: str, current_user = Depends(get_current_user)):
    req = await db.service_requests.find_one({"_id": ObjectId(request_id)})
    if not req:
        raise HTTPException(status_code=404, detail="Request not found")
    
    # Check permissions
    if current_user["role"] == "resident" and req["resident_id"] != current_user["id"]:
        raise HTTPException(status_code=403, detail="Access denied")
    elif current_user["role"] == "staff" and req.get("assigned_staff_id") != current_user["id"]:
        # Staff can only see assigned requests
        if not current_user["role"] == "admin":
            raise HTTPException(status_code=403, detail="Access denied")
    
    category = await db.categories.find_one({"_id": ObjectId(req["category_id"])})
    
    return {
        "id": str(req["_id"]),
        "title": req["title"],
        "description": req["description"],
        "category_id": req["category_id"],
        "category_name": category["name"] if category else "Unknown",
        "location_text": req.get("location_text"),
        "location_coords": req.get("location_coords"),
        "photos": req.get("photos", []),
        "contact_phone": req.get("contact_phone"),
        "resident_id": req["resident_id"],
        "resident_name": req["resident_name"],
        "resident_email": req.get("resident_email"),
        "assigned_staff_id": req.get("assigned_staff_id"),
        "assigned_staff_name": req.get("assigned_staff_name"),
        "status": req["status"],
        "priority": req.get("priority", "medium"),
        "created_at": req["created_at"].isoformat(),
        "updated_at": req["updated_at"].isoformat()
    }

@api_router.patch("/requests/{request_id}/status")
async def update_request_status(
    request_id: str,
    status_data: StatusUpdate,
    current_user = Depends(require_role(["staff", "admin"]))
):
    req = await db.service_requests.find_one({"_id": ObjectId(request_id)})
    if not req:
        raise HTTPException(status_code=404, detail="Request not found")
    
    # Staff can only update their assigned requests
    if current_user["role"] == "staff" and req.get("assigned_staff_id") != current_user["id"]:
        raise HTTPException(status_code=403, detail="Not assigned to you")
    
    await db.service_requests.update_one(
        {"_id": ObjectId(request_id)},
        {"$set": {
            "status": status_data.status,
            "updated_at": datetime.utcnow()
        }}
    )
    
    # Add to history
    await db.request_history.insert_one({
        "request_id": request_id,
        "status": status_data.status,
        "notes": status_data.notes,
        "changed_by_id": current_user["id"],
        "changed_by_name": current_user["name"],
        "timestamp": datetime.utcnow()
    })
    
    return {"message": "Status updated"}

@api_router.patch("/requests/{request_id}/assign")
async def assign_request(
    request_id: str,
    assign_data: AssignStaff,
    current_user = Depends(require_role(["admin"]))
):
    staff = await db.users.find_one({"_id": ObjectId(assign_data.staff_id)})
    if not staff or staff["role"] not in ["staff", "admin"]:
        raise HTTPException(status_code=400, detail="Invalid staff ID")
    
    await db.service_requests.update_one(
        {"_id": ObjectId(request_id)},
        {"$set": {
            "assigned_staff_id": assign_data.staff_id,
            "assigned_staff_name": staff["name"],
            "status": "assigned",
            "updated_at": datetime.utcnow()
        }}
    )
    
    # Add to history
    await db.request_history.insert_one({
        "request_id": request_id,
        "status": "assigned",
        "notes": f"Assigned to {staff['name']}",
        "changed_by_id": current_user["id"],
        "changed_by_name": current_user["name"],
        "timestamp": datetime.utcnow()
    })
    
    return {"message": "Request assigned"}

@api_router.get("/requests/{request_id}/history")
async def get_request_history(request_id: str, current_user = Depends(get_current_user)):
    history = await db.request_history.find({"request_id": request_id}).sort("timestamp", 1).to_list(1000)
    
    return [{
        "id": str(h["_id"]),
        "status": h["status"],
        "notes": h.get("notes", ""),
        "changed_by_name": h["changed_by_name"],
        "timestamp": h["timestamp"].isoformat()
    } for h in history]

# ============ STAFF MANAGEMENT ============

@api_router.get("/staff")
async def get_staff(current_user = Depends(require_role(["admin"]))):
    staff = await db.users.find({"role": {"$in": ["staff", "admin"]}}).to_list(1000)
    
    return [{
        "id": str(s["_id"]),
        "name": s["name"],
        "email": s["email"],
        "phone": s.get("phone"),
        "department": s.get("department"),
        "role": s["role"]
    } for s in staff]

# ============ DIRECTORY ROUTES ============

@api_router.get("/directory")
async def get_directory():
    entries = await db.directory.find({"active": True}).to_list(1000)
    
    return [{
        "id": str(e["_id"]),
        "name": e["name"],
        "department": e["department"],
        "phone": e["phone"],
        "email": e["email"],
        "type": e.get("type", "office")
    } for e in entries]

@api_router.post("/directory")
async def create_directory_entry(
    entry_data: DirectoryCreate,
    current_user = Depends(require_role(["admin"]))
):
    entry_doc = {
        "name": entry_data.name,
        "department": entry_data.department,
        "phone": entry_data.phone,
        "email": entry_data.email,
        "type": entry_data.type,
        "active": entry_data.active,
        "created_at": datetime.utcnow()
    }
    result = await db.directory.insert_one(entry_doc)
    return {"id": str(result.inserted_id), **entry_doc}

@api_router.patch("/directory/{entry_id}")
async def update_directory_entry(
    entry_id: str,
    entry_data: DirectoryCreate,
    current_user = Depends(require_role(["admin"]))
):
    await db.directory.update_one(
        {"_id": ObjectId(entry_id)},
        {"$set": {
            "name": entry_data.name,
            "department": entry_data.department,
            "phone": entry_data.phone,
            "email": entry_data.email,
            "type": entry_data.type,
            "active": entry_data.active
        }}
    )
    return {"message": "Entry updated"}

@api_router.delete("/directory/{entry_id}")
async def delete_directory_entry(
    entry_id: str,
    current_user = Depends(require_role(["admin"]))
):
    await db.directory.update_one(
        {"_id": ObjectId(entry_id)},
        {"$set": {"active": False}}
    )
    return {"message": "Entry deleted"}

# ============ DASHBOARD ============

@api_router.get("/dashboard/stats")
async def get_dashboard_stats(current_user = Depends(require_role(["admin"]))):
    total_requests = await db.service_requests.count_documents({})
    submitted = await db.service_requests.count_documents({"status": "submitted"})
    in_review = await db.service_requests.count_documents({"status": "in_review"})
    assigned = await db.service_requests.count_documents({"status": "assigned"})
    in_progress = await db.service_requests.count_documents({"status": "in_progress"})
    resolved = await db.service_requests.count_documents({"status": "resolved"})
    
    total_residents = await db.users.count_documents({"role": "resident"})
    total_staff = await db.users.count_documents({"role": "staff"})
    
    return {
        "total_requests": total_requests,
        "status_breakdown": {
            "submitted": submitted,
            "in_review": in_review,
            "assigned": assigned,
            "in_progress": in_progress,
            "resolved": resolved
        },
        "total_residents": total_residents,
        "total_staff": total_staff
    }

# ============ INIT DATA ============

@app.on_event("startup")
async def init_data():
    # Create default admin if not exists
    admin = await db.users.find_one({"email": "admin@cebu.gov"})
    if not admin:
        hashed_password = pwd_context.hash("admin123")
        await db.users.insert_one({
            "email": "admin@cebu.gov",
            "phone": "+63 32 000 0000",
            "password": hashed_password,
            "name": "System Admin",
            "role": "admin",
            "department": "IT Administration",
            "verified": True,
            "created_at": datetime.utcnow()
        })
        print("✅ Default admin created: admin@cebu.gov / admin123")
    
    # Create default categories if none exist
    cat_count = await db.categories.count_documents({})
    if cat_count == 0:
        categories = [
            {"name": "Road Repairs", "description": "Potholes, damaged roads", "icon": "road", "active": True},
            {"name": "Waste Management", "description": "Garbage collection issues", "icon": "trash", "active": True},
            {"name": "Street Lighting", "description": "Broken or missing lights", "icon": "bulb", "active": True},
            {"name": "Water Supply", "description": "Water issues", "icon": "water", "active": True},
            {"name": "Public Safety", "description": "Safety concerns", "icon": "shield", "active": True},
            {"name": "Permits & Documents", "description": "Document requests", "icon": "document", "active": True},
            {"name": "Others", "description": "Other requests", "icon": "ellipsis", "active": True}
        ]
        await db.categories.insert_many(categories)
        print("✅ Default categories created")
    
    # Create sample directory entries
    dir_count = await db.directory.count_documents({})
    if dir_count == 0:
        directory = [
            {"name": "Cebu City Hall", "department": "Main Office", "phone": "+63 32 255 8000", "email": "info@cebucity.gov.ph", "type": "office", "active": True},
            {"name": "Emergency Hotline", "department": "Emergency Response", "phone": "911", "email": "emergency@cebu.gov", "type": "emergency", "active": True},
            {"name": "Fire Department", "department": "Fire Services", "phone": "+63 32 254 4000", "email": "fire@cebu.gov", "type": "emergency", "active": True}
        ]
        await db.directory.insert_many(directory)
        print("✅ Directory entries created")

# Include router and middleware
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
