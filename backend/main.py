from fastapi import FastAPI, Depends, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import create_engine, Column, Integer, String, Text, ForeignKey
from sqlalchemy.orm import declarative_base, sessionmaker, Session, relationship
from pydantic import BaseModel, EmailStr
from pathlib import Path
from pypdf import PdfReader
import hashlib, re, os, shutil

# Default: SQLite for easy first run. Set DATABASE_URL for MySQL.
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./job_recommender.db")
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    email = Column(String(150), unique=True, index=True, nullable=False)
    password_hash = Column(String(64), nullable=False)
    resume_text = Column(Text, default="")
    skills = Column(Text, default="")

class Job(Base):
    __tablename__ = "jobs"
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(120), nullable=False)
    description = Column(Text, nullable=False)
    skills = Column(Text, nullable=False)

Base.metadata.create_all(bind=engine)
app = FastAPI(title="AI Job Recommendation & Resume Analyzer", version="1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], allow_credentials=True,
    allow_methods=["*"], allow_headers=["*"]
)

SKILL_LIST = [
    "python", "java", "javascript", "html", "css", "bootstrap", "react",
    "fastapi", "django", "flask", "sql", "mysql", "mongodb", "git", "github",
    "tableau", "excel", "machine learning", "deep learning", "nlp",
    "data analysis", "pandas", "numpy", "aws", "azure", "communication",
    "problem solving", "api", "rest api"
]

DEFAULT_JOBS = [
    ("Python Developer", "Build backend applications and APIs.",
     ["python", "sql", "fastapi", "git", "rest api"]),
    ("Frontend Developer", "Build responsive and interactive websites.",
     ["html", "css", "javascript", "bootstrap", "react", "git"]),
    ("Full Stack Developer", "Develop frontend and backend web applications.",
     ["html", "css", "javascript", "python", "sql", "rest api"]),
    ("Data Analyst", "Analyze data and communicate business insights.",
     ["sql", "excel", "tableau", "python", "data analysis"]),
    ("Machine Learning Engineer", "Build and evaluate machine learning solutions.",
     ["python", "machine learning", "pandas", "numpy", "sql"]),
    ("Backend Developer", "Develop server-side services and databases.",
     ["python", "sql", "mysql", "api", "fastapi", "git"])
]

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()

def extract_skills(text: str):
    lower = text.lower()
    found = []
    for skill in SKILL_LIST:
        pattern = r"(?<![a-z0-9])" + re.escape(skill) + r"(?![a-z0-9])"
        if re.search(pattern, lower):
            found.append(skill)
    return sorted(set(found))

def seed_jobs(db: Session):
    if db.query(Job).count() == 0:
        for title, description, skills in DEFAULT_JOBS:
            db.add(Job(title=title, description=description, skills=",".join(skills)))
        db.commit()

class RegisterInput(BaseModel):
    name: str
    email: EmailStr
    password: str

class LoginInput(BaseModel):
    email: EmailStr
    password: str

@app.on_event("startup")
def startup():
    db = SessionLocal()
    seed_jobs(db)
    db.close()

@app.get("/")
def home():
    return {"message": "AI Job Recommendation API is running"}

@app.post("/register")
def register(data: RegisterInput, db: Session = Depends(get_db)):
    if len(data.password) < 6:
        raise HTTPException(400, "Password must contain at least 6 characters")
    if db.query(User).filter(User.email == data.email).first():
        raise HTTPException(400, "Email is already registered")
    user = User(name=data.name.strip(), email=data.email, password_hash=hash_password(data.password))
    db.add(user)
    db.commit()
    db.refresh(user)
    return {"message": "Registration successful", "user": {"id": user.id, "name": user.name, "email": user.email}}

@app.post("/login")
def login(data: LoginInput, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == data.email).first()
    if not user or user.password_hash != hash_password(data.password):
        raise HTTPException(401, "Invalid email or password")
    return {"message": "Login successful", "user": {"id": user.id, "name": user.name, "email": user.email}}

@app.post("/upload-resume/{user_id}")
async def upload_resume(user_id: int, file: UploadFile = File(...), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(404, "User not found")
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(400, "Please upload a PDF resume")
    content = await file.read()
    if len(content) > 5 * 1024 * 1024:
        raise HTTPException(400, "File size must be 5 MB or less")
    temp_path = Path("uploaded_resume.pdf")
    temp_path.write_bytes(content)
    try:
        reader = PdfReader(str(temp_path))
        resume_text = "\n".join(page.extract_text() or "" for page in reader.pages)
    except Exception:
        raise HTTPException(400, "Could not read this PDF. Try another PDF file.")
    finally:
        if temp_path.exists():
            temp_path.unlink()
    if not resume_text.strip():
        raise HTTPException(400, "No readable text found. Please upload a text-based PDF.")
    skills = extract_skills(resume_text)
    user.resume_text = resume_text
    user.skills = ",".join(skills)
    db.commit()
    return {"message": "Resume analyzed successfully", "skills": skills, "skill_count": len(skills)}

@app.get("/profile/{user_id}")
def profile(user_id: int, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(404, "User not found")
    return {"id": user.id, "name": user.name, "email": user.email,
            "skills": [s for s in user.skills.split(",") if s]}

@app.get("/jobs")
def jobs(db: Session = Depends(get_db)):
    seed_jobs(db)
    return [{"id": j.id, "title": j.title, "description": j.description,
             "skills": j.skills.split(",")} for j in db.query(Job).all()]

@app.get("/recommendations/{user_id}")
def recommendations(user_id: int, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(404, "User not found")
    user_skills = set(s for s in user.skills.split(",") if s)
    if not user_skills:
        raise HTTPException(400, "Upload your resume first to get recommendations")
    results = []
    for job in db.query(Job).all():
        required = set(job.skills.split(","))
        matched = sorted(user_skills & required)
        missing = sorted(required - user_skills)
        score = round((len(matched) / len(required)) * 100) if required else 0
        results.append({"id": job.id, "title": job.title, "description": job.description,
                        "match_percentage": score, "matched_skills": matched,
                        "missing_skills": missing})
    return sorted(results, key=lambda x: x["match_percentage"], reverse=True)

@app.post("/jobs")
def add_job(data: dict, db: Session = Depends(get_db)):
    title = str(data.get("title", "")).strip()
    description = str(data.get("description", "")).strip()
    skills = data.get("skills", [])
    if not title or not isinstance(skills, list) or not skills:
        raise HTTPException(400, "Provide a job title and a non-empty skills list")
    job = Job(title=title, description=description, skills=",".join(
        sorted(set(str(s).lower().strip() for s in skills if str(s).strip()))))
    db.add(job)
    db.commit()
    db.refresh(job)
    return {"message": "Job added", "id": job.id}
