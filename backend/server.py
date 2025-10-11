from fastapi import FastAPI, APIRouter, HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict, EmailStr
from typing import List, Optional
import uuid
from datetime import datetime, timezone, timedelta
from passlib.context import CryptContext
import jwt

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Security
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security = HTTPBearer()
SECRET_KEY = os.environ.get('SECRET_KEY', 'your-secret-key-change-in-production')
ALGORITHM = "HS256"

# Create the main app without a prefix
app = FastAPI(title="FocusLog API")

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# ==================== Models ====================

# User Models
class User(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    username: str
    email: EmailStr
    password_hash: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    theme: str = "light"
    language: str = "ar"

class UserCreate(BaseModel):
    username: str
    email: EmailStr
    password: str

class UserLogin(BaseModel):
    username: str
    password: str

class UserResponse(BaseModel):
    id: str
    username: str
    email: str
    theme: str
    language: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse

# Task Models
class Task(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    title: str
    color_tag: str = "blue"  # red, blue, green, yellow, purple
    status: str = "pending"  # pending, completed, deleted
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    completed_at: Optional[datetime] = None
    is_deleted: bool = False
    order_index: int = 0

class TaskCreate(BaseModel):
    title: str
    color_tag: str = "blue"

class TaskUpdate(BaseModel):
    title: Optional[str] = None
    color_tag: Optional[str] = None
    order_index: Optional[int] = None

class TaskResponse(BaseModel):
    id: str
    title: str
    color_tag: str
    status: str
    created_at: datetime
    completed_at: Optional[datetime] = None
    order_index: int

# Focus Session Models
class FocusSession(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    task_id: str
    user_id: str
    start_time: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    end_time: Optional[datetime] = None
    duration_minutes: Optional[int] = None
    session_type: str = "pomodoro"  # pomodoro, custom

class FocusSessionStart(BaseModel):
    task_id: str
    session_type: str = "pomodoro"

class FocusSessionResponse(BaseModel):
    id: str
    task_id: str
    start_time: datetime
    end_time: Optional[datetime]
    duration_minutes: Optional[int]
    session_type: str

# Project Models
class Project(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    name: str
    color: str = "blue"
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    task_ids: List[str] = []

class ProjectCreate(BaseModel):
    name: str
    color: str = "blue"

class ProjectResponse(BaseModel):
    id: str
    name: str
    color: str
    created_at: datetime
    task_count: int

# ==================== Helper Functions ====================

def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

def create_access_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(days=7)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> User:
    try:
        token = credentials.credentials
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = payload.get("sub")
        if user_id is None:
            raise HTTPException(status_code=401, detail="Invalid token")
        
        user_doc = await db.users.find_one({"id": user_id}, {"_id": 0})
        if user_doc is None:
            raise HTTPException(status_code=401, detail="User not found")
        
        # Convert datetime strings back to datetime objects
        if isinstance(user_doc.get('created_at'), str):
            user_doc['created_at'] = datetime.fromisoformat(user_doc['created_at'])
        
        return User(**user_doc)
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")

# ==================== Auth Routes ====================

@api_router.post("/auth/register", response_model=TokenResponse)
async def register(user_data: UserCreate):
    # Check if username exists
    existing_user = await db.users.find_one({"username": user_data.username})
    if existing_user:
        raise HTTPException(status_code=400, detail="اسم المستخدم موجود بالفعل")
    
    # Check if email exists
    existing_email = await db.users.find_one({"email": user_data.email})
    if existing_email:
        raise HTTPException(status_code=400, detail="البريد الإلكتروني مسجل بالفعل")
    
    # Create user
    user = User(
        username=user_data.username,
        email=user_data.email,
        password_hash=hash_password(user_data.password)
    )
    
    user_doc = user.model_dump()
    user_doc['created_at'] = user_doc['created_at'].isoformat()
    await db.users.insert_one(user_doc)
    
    # Create token
    access_token = create_access_token({"sub": user.id})
    
    user_response = UserResponse(
        id=user.id,
        username=user.username,
        email=user.email,
        theme=user.theme,
        language=user.language
    )
    
    return TokenResponse(access_token=access_token, user=user_response)

@api_router.post("/auth/login", response_model=TokenResponse)
async def login(credentials: UserLogin):
    # Find user
    user_doc = await db.users.find_one({"username": credentials.username}, {"_id": 0})
    if not user_doc:
        raise HTTPException(status_code=401, detail="اسم المستخدم أو كلمة المرور غير صحيحة")
    
    # Convert datetime string back to datetime
    if isinstance(user_doc.get('created_at'), str):
        user_doc['created_at'] = datetime.fromisoformat(user_doc['created_at'])
    
    user = User(**user_doc)
    
    # Verify password
    if not verify_password(credentials.password, user.password_hash):
        raise HTTPException(status_code=401, detail="اسم المستخدم أو كلمة المرور غير صحيحة")
    
    # Create token
    access_token = create_access_token({"sub": user.id})
    
    user_response = UserResponse(
        id=user.id,
        username=user.username,
        email=user.email,
        theme=user.theme,
        language=user.language
    )
    
    return TokenResponse(access_token=access_token, user=user_response)

@api_router.get("/auth/me", response_model=UserResponse)
async def get_me(current_user: User = Depends(get_current_user)):
    return UserResponse(
        id=current_user.id,
        username=current_user.username,
        email=current_user.email,
        theme=current_user.theme,
        language=current_user.language
    )

# ==================== Task Routes ====================

@api_router.get("/tasks/today", response_model=List[TaskResponse])
async def get_today_tasks(current_user: User = Depends(get_current_user)):
    # Get today's date range
    today_start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    today_end = today_start + timedelta(days=1)
    
    tasks = await db.tasks.find({
        "user_id": current_user.id,
        "is_deleted": False,
        "status": "pending",
        "created_at": {
            "$gte": today_start.isoformat(),
            "$lt": today_end.isoformat()
        }
    }, {"_id": 0}).sort("order_index", 1).to_list(1000)
    
    # Convert datetime strings
    for task in tasks:
        if isinstance(task.get('created_at'), str):
            task['created_at'] = datetime.fromisoformat(task['created_at'])
        if task.get('completed_at') and isinstance(task.get('completed_at'), str):
            task['completed_at'] = datetime.fromisoformat(task['completed_at'])
    
    return [TaskResponse(**task) for task in tasks]

@api_router.post("/tasks", response_model=TaskResponse)
async def create_task(task_data: TaskCreate, current_user: User = Depends(get_current_user)):
    # Get max order_index
    last_task = await db.tasks.find_one(
        {"user_id": current_user.id, "is_deleted": False},
        {"_id": 0},
        sort=[("order_index", -1)]
    )
    next_order = (last_task.get('order_index', -1) + 1) if last_task else 0
    
    task = Task(
        user_id=current_user.id,
        title=task_data.title,
        color_tag=task_data.color_tag,
        order_index=next_order
    )
    
    task_doc = task.model_dump()
    task_doc['created_at'] = task_doc['created_at'].isoformat()
    await db.tasks.insert_one(task_doc)
    
    return TaskResponse(**task.model_dump())

@api_router.patch("/tasks/{task_id}", response_model=TaskResponse)
async def update_task(
    task_id: str,
    task_data: TaskUpdate,
    current_user: User = Depends(get_current_user)
):
    task_doc = await db.tasks.find_one({"id": task_id, "user_id": current_user.id}, {"_id": 0})
    if not task_doc:
        raise HTTPException(status_code=404, detail="المهمة غير موجودة")
    
    update_data = {k: v for k, v in task_data.model_dump().items() if v is not None}
    
    if update_data:
        await db.tasks.update_one({"id": task_id}, {"$set": update_data})
        task_doc.update(update_data)
    
    # Convert datetime strings
    if isinstance(task_doc.get('created_at'), str):
        task_doc['created_at'] = datetime.fromisoformat(task_doc['created_at'])
    if task_doc.get('completed_at') and isinstance(task_doc.get('completed_at'), str):
        task_doc['completed_at'] = datetime.fromisoformat(task_doc['completed_at'])
    
    return TaskResponse(**task_doc)

@api_router.patch("/tasks/{task_id}/complete", response_model=TaskResponse)
async def complete_task(task_id: str, current_user: User = Depends(get_current_user)):
    task_doc = await db.tasks.find_one({"id": task_id, "user_id": current_user.id}, {"_id": 0})
    if not task_doc:
        raise HTTPException(status_code=404, detail="المهمة غير موجودة")
    
    completed_at = datetime.now(timezone.utc)
    await db.tasks.update_one(
        {"id": task_id},
        {"$set": {"status": "completed", "completed_at": completed_at.isoformat()}}
    )
    
    task_doc['status'] = "completed"
    task_doc['completed_at'] = completed_at
    
    # Convert datetime strings
    if isinstance(task_doc.get('created_at'), str):
        task_doc['created_at'] = datetime.fromisoformat(task_doc['created_at'])
    
    return TaskResponse(**task_doc)

@api_router.delete("/tasks/{task_id}")
async def delete_task(task_id: str, current_user: User = Depends(get_current_user)):
    task_doc = await db.tasks.find_one({"id": task_id, "user_id": current_user.id}, {"_id": 0})
    if not task_doc:
        raise HTTPException(status_code=404, detail="المهمة غير موجودة")
    
    await db.tasks.update_one({"id": task_id}, {"$set": {"is_deleted": True}})
    return {"message": "تم حذف المهمة بنجاح"}

@api_router.get("/tasks/completed", response_model=List[TaskResponse])
async def get_completed_tasks(current_user: User = Depends(get_current_user)):
    tasks = await db.tasks.find({
        "user_id": current_user.id,
        "status": "completed",
        "is_deleted": False
    }, {"_id": 0}).sort("completed_at", -1).to_list(1000)
    
    # Convert datetime strings
    for task in tasks:
        if isinstance(task.get('created_at'), str):
            task['created_at'] = datetime.fromisoformat(task['created_at'])
        if task.get('completed_at') and isinstance(task.get('completed_at'), str):
            task['completed_at'] = datetime.fromisoformat(task['completed_at'])
    
    return [TaskResponse(**task) for task in tasks]

# ==================== Focus Session Routes ====================

@api_router.post("/focus/start", response_model=FocusSessionResponse)
async def start_focus_session(
    session_data: FocusSessionStart,
    current_user: User = Depends(get_current_user)
):
    # Verify task exists
    task = await db.tasks.find_one({"id": session_data.task_id, "user_id": current_user.id})
    if not task:
        raise HTTPException(status_code=404, detail="المهمة غير موجودة")
    
    session = FocusSession(
        task_id=session_data.task_id,
        user_id=current_user.id,
        session_type=session_data.session_type
    )
    
    session_doc = session.model_dump()
    session_doc['start_time'] = session_doc['start_time'].isoformat()
    await db.focus_sessions.insert_one(session_doc)
    
    return FocusSessionResponse(**session.model_dump())

@api_router.patch("/focus/{session_id}/stop", response_model=FocusSessionResponse)
async def stop_focus_session(session_id: str, current_user: User = Depends(get_current_user)):
    session_doc = await db.focus_sessions.find_one(
        {"id": session_id, "user_id": current_user.id},
        {"_id": 0}
    )
    if not session_doc:
        raise HTTPException(status_code=404, detail="الجلسة غير موجودة")
    
    end_time = datetime.now(timezone.utc)
    start_time = datetime.fromisoformat(session_doc['start_time'])
    duration = int((end_time - start_time).total_seconds() / 60)
    
    await db.focus_sessions.update_one(
        {"id": session_id},
        {"$set": {"end_time": end_time.isoformat(), "duration_minutes": duration}}
    )
    
    session_doc['end_time'] = end_time
    session_doc['duration_minutes'] = duration
    
    # Convert datetime strings
    if isinstance(session_doc.get('start_time'), str):
        session_doc['start_time'] = datetime.fromisoformat(session_doc['start_time'])
    
    return FocusSessionResponse(**session_doc)

@api_router.get("/focus/task/{task_id}", response_model=List[FocusSessionResponse])
async def get_task_sessions(task_id: str, current_user: User = Depends(get_current_user)):
    sessions = await db.focus_sessions.find({
        "task_id": task_id,
        "user_id": current_user.id
    }, {"_id": 0}).to_list(1000)
    
    # Convert datetime strings
    for session in sessions:
        if isinstance(session.get('start_time'), str):
            session['start_time'] = datetime.fromisoformat(session['start_time'])
        if session.get('end_time') and isinstance(session.get('end_time'), str):
            session['end_time'] = datetime.fromisoformat(session['end_time'])
    
    return [FocusSessionResponse(**session) for session in sessions]

# ==================== Project Routes ====================

@api_router.get("/projects", response_model=List[ProjectResponse])
async def get_projects(current_user: User = Depends(get_current_user)):
    projects = await db.projects.find({"user_id": current_user.id}, {"_id": 0}).to_list(1000)
    
    result = []
    for project in projects:
        if isinstance(project.get('created_at'), str):
            project['created_at'] = datetime.fromisoformat(project['created_at'])
        
        result.append(ProjectResponse(
            id=project['id'],
            name=project['name'],
            color=project['color'],
            created_at=project['created_at'],
            task_count=len(project.get('task_ids', []))
        ))
    
    return result

@api_router.post("/projects", response_model=ProjectResponse)
async def create_project(
    project_data: ProjectCreate,
    current_user: User = Depends(get_current_user)
):
    project = Project(
        user_id=current_user.id,
        name=project_data.name,
        color=project_data.color
    )
    
    project_doc = project.model_dump()
    project_doc['created_at'] = project_doc['created_at'].isoformat()
    await db.projects.insert_one(project_doc)
    
    return ProjectResponse(
        id=project.id,
        name=project.name,
        color=project.color,
        created_at=project.created_at,
        task_count=0
    )

@api_router.patch("/projects/{project_id}/add-task")
async def add_task_to_project(
    project_id: str,
    task_id: str,
    current_user: User = Depends(get_current_user)
):
    project = await db.projects.find_one({"id": project_id, "user_id": current_user.id})
    if not project:
        raise HTTPException(status_code=404, detail="المشروع غير موجود")
    
    task = await db.tasks.find_one({"id": task_id, "user_id": current_user.id})
    if not task:
        raise HTTPException(status_code=404, detail="المهمة غير موجودة")
    
    await db.projects.update_one(
        {"id": project_id},
        {"$addToSet": {"task_ids": task_id}}
    )
    
    return {"message": "تمت إضافة المهمة للمشروع بنجاح"}

# ==================== Analytics Routes ====================

@api_router.get("/analytics/summary")
async def get_analytics_summary(current_user: User = Depends(get_current_user)):
    # Get all completed tasks
    all_completed = await db.tasks.find({
        "user_id": current_user.id,
        "status": "completed",
        "is_deleted": False
    }, {"_id": 0}).to_list(10000)
    
    # Get all focus sessions
    all_sessions = await db.focus_sessions.find({
        "user_id": current_user.id
    }, {"_id": 0}).to_list(10000)
    
    # Calculate total focus time
    total_focus_minutes = sum(
        session.get('duration_minutes', 0)
        for session in all_sessions
        if session.get('duration_minutes')
    )
    
    # Today's stats
    today_start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    today_end = today_start + timedelta(days=1)
    
    today_completed = [
        task for task in all_completed
        if task.get('completed_at') and 
        isinstance(task['completed_at'], str) and
        today_start <= datetime.fromisoformat(task['completed_at']) < today_end
    ]
    
    today_sessions = [
        session for session in all_sessions
        if session.get('start_time') and
        isinstance(session['start_time'], str) and
        today_start <= datetime.fromisoformat(session['start_time']) < today_end
    ]
    
    today_focus_minutes = sum(
        session.get('duration_minutes', 0)
        for session in today_sessions
        if session.get('duration_minutes')
    )
    
    # Week stats
    week_start = today_start - timedelta(days=today_start.weekday())
    week_completed = [
        task for task in all_completed
        if task.get('completed_at') and
        isinstance(task['completed_at'], str) and
        datetime.fromisoformat(task['completed_at']) >= week_start
    ]
    
    # Color distribution
    color_stats = {}
    for task in all_completed:
        color = task.get('color_tag', 'blue')
        color_stats[color] = color_stats.get(color, 0) + 1
    
    return {
        "total_completed": len(all_completed),
        "total_focus_hours": round(total_focus_minutes / 60, 1),
        "today_completed": len(today_completed),
        "today_focus_minutes": today_focus_minutes,
        "week_completed": len(week_completed),
        "color_distribution": color_stats,
        "avg_daily_tasks": round(len(all_completed) / max(1, (datetime.now(timezone.utc) - datetime.fromisoformat(current_user.created_at.isoformat() if isinstance(current_user.created_at, datetime) else current_user.created_at)).days + 1), 1)
    }

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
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