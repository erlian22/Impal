import os
import json
import uuid
from datetime import datetime, timedelta
from typing import Optional
from fastapi import FastAPI, Depends, HTTPException, status, File, UploadFile, Form, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from sqlalchemy.orm import Session
from sqlalchemy import func, desc
from jose import JWTError, jwt
from dotenv import load_dotenv
from openai import AzureOpenAI
import aiofiles

from database import get_db, init_db, User, Review, Category, hash_password, verify_password

load_dotenv()

# Initialize FastAPI
app = FastAPI(title="TelU Review Dashboard", version="1.0.0")

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

# Templates
templates = Jinja2Templates(directory="templates")

# Security
SECRET_KEY = os.getenv("SECRET_KEY", "telu-review-secret-key-2024")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_DAYS = 7

# Azure OpenAI
azure_client = AzureOpenAI(
    api_key=os.getenv("AZURE_OPENAI_API_KEY"),
    api_version=os.getenv("AZURE_OPENAI_API_VERSION"),
    azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT")
)
DEPLOYMENT_NAME = os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME")


# ============================================================================
# Helper Functions
# ============================================================================

def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(days=ACCESS_TOKEN_EXPIRE_DAYS)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def verify_token(token: str):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except JWTError:
        return None


def validate_telu_email(email: str) -> bool:
    """Validate that email is a Telkom University email"""
    valid_domains = ["@student.telkomuniversity.ac.id", "@telkomuniversity.ac.id"]
    return any(email.endswith(domain) for domain in valid_domains)


async def analyze_review_with_ai(kritik: str, saran: str = None) -> dict:
    """Analyze review using Azure OpenAI"""
    try:
        full_text = kritik
        if saran:
            full_text += f"\n\nSaran: {saran}"

        response = azure_client.chat.completions.create(
            model=DEPLOYMENT_NAME,
            messages=[
                {
                    "role": "system",
                    "content": """Kamu adalah AI analyst untuk review kampus Telkom University.
Analisis review berikut dan berikan output dalam format JSON:
{
    "sentiment": "positive" | "negative" | "neutral",
    "sentiment_score": 0.0 - 1.0 (0 = sangat negatif, 1 = sangat positif),
    "summary": "ringkasan singkat review dalam 1-2 kalimat",
    "topics": ["topik1", "topik2"],
    "priority": "high" | "medium" | "low" (berdasarkan urgensi masalah)
}
Respond ONLY with valid JSON, no other text."""
                },
                {
                    "role": "user",
                    "content": full_text
                }
            ],
            temperature=0.3,
            max_tokens=500
        )

        result = response.choices[0].message.content.strip()
        # Parse JSON response
        if result.startswith("```json"):
            result = result[7:]
        if result.endswith("```"):
            result = result[:-3]

        return json.loads(result)
    except Exception as e:
        print(f"AI Analysis Error: {e}")
        return {
            "sentiment": "neutral",
            "sentiment_score": 0.5,
            "summary": "Analisis AI tidak tersedia",
            "topics": [],
            "priority": "medium"
        }


# ============================================================================
# Routes - Pages
# ============================================================================

@app.on_event("startup")
async def startup_event():
    init_db()


@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@app.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})


@app.get("/register", response_class=HTMLResponse)
async def register_page(request: Request):
    return templates.TemplateResponse("register.html", {"request": request})


@app.get("/review", response_class=HTMLResponse)
async def review_page(request: Request, db: Session = Depends(get_db)):
    categories = db.query(Category).all()
    return templates.TemplateResponse("review.html", {"request": request, "categories": categories})


@app.get("/admin", response_class=HTMLResponse)
async def admin_page(request: Request):
    return templates.TemplateResponse("admin.html", {"request": request})


# ============================================================================
# Routes - API Authentication
# ============================================================================

@app.post("/api/register")
async def register(
    nim: str = Form(...),
    email: str = Form(...),
    password: str = Form(...),
    nama: str = Form(...),
    fakultas: str = Form(None),
    prodi: str = Form(None),
    db: Session = Depends(get_db)
):
    # Validate TelU email
    if not validate_telu_email(email):
        raise HTTPException(status_code=400, detail="Email harus menggunakan domain Telkom University")

    # Check if user exists
    if db.query(User).filter(User.nim == nim).first():
        raise HTTPException(status_code=400, detail="NIM sudah terdaftar")
    if db.query(User).filter(User.email == email).first():
        raise HTTPException(status_code=400, detail="Email sudah terdaftar")

    # Create user
    user = User(
        nim=nim,
        email=email,
        password_hash=hash_password(password),
        nama=nama,
        fakultas=fakultas,
        prodi=prodi
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    token = create_access_token({"sub": str(user.id), "nim": user.nim})
    return {"message": "Registrasi berhasil", "token": token, "user": {"id": user.id, "nama": user.nama, "nim": user.nim}}


@app.post("/api/login")
async def login(
    nim: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(User.nim == nim).first()
    if not user or not verify_password(password, user.password_hash):
        raise HTTPException(status_code=401, detail="NIM atau password salah")

    token = create_access_token({"sub": str(user.id), "nim": user.nim, "is_admin": user.is_admin})
    return {
        "message": "Login berhasil",
        "token": token,
        "user": {
            "id": user.id,
            "nama": user.nama,
            "nim": user.nim,
            "email": user.email,
            "is_admin": user.is_admin
        }
    }


# ============================================================================
# Routes - API Reviews
# ============================================================================

@app.get("/api/categories")
async def get_categories(db: Session = Depends(get_db)):
    categories = db.query(Category).all()
    return [{"id": c.id, "name": c.name, "description": c.description, "icon": c.icon} for c in categories]


@app.post("/api/reviews")
async def create_review(
    nama: str = Form(...),
    rating: int = Form(...),
    kritik: str = Form(...),
    category_id: int = Form(...),
    saran: str = Form(None),
    is_anonymous: bool = Form(False),
    image: UploadFile = File(None),
    token: str = Form(None),
    db: Session = Depends(get_db)
):
    # Validate rating
    if rating < 1 or rating > 5:
        raise HTTPException(status_code=400, detail="Rating harus antara 1-5")

    # Get user from token if provided
    user_id = None
    if token:
        payload = verify_token(token)
        if payload:
            user_id = int(payload.get("sub"))

    # Handle image upload
    image_path = None
    if image and image.filename:
        ext = image.filename.split(".")[-1].lower()
        if ext not in ["jpg", "jpeg", "png", "gif"]:
            raise HTTPException(status_code=400, detail="Format gambar tidak didukung")

        filename = f"{uuid.uuid4()}.{ext}"
        filepath = f"uploads/{filename}"
        async with aiofiles.open(filepath, 'wb') as f:
            content = await image.read()
            await f.write(content)
        image_path = filename

    # Create review
    review = Review(
        user_id=user_id if not is_anonymous else None,
        category_id=category_id,
        nama=nama if not is_anonymous else "Anonymous",
        rating=rating,
        kritik=kritik,
        saran=saran,
        image_path=image_path,
        is_anonymous=is_anonymous
    )

    # AI Analysis
    ai_result = await analyze_review_with_ai(kritik, saran)
    review.sentiment = ai_result.get("sentiment", "neutral")
    review.sentiment_score = ai_result.get("sentiment_score", 0.5)
    review.ai_summary = ai_result.get("summary", "")
    review.ai_categories = json.dumps(ai_result.get("topics", []))

    db.add(review)
    db.commit()
    db.refresh(review)

    return {
        "message": "Review berhasil disimpan",
        "review_id": review.id,
        "ai_analysis": ai_result
    }


@app.get("/api/reviews")
async def get_reviews(
    page: int = 1,
    limit: int = 10,
    category_id: int = None,
    sentiment: str = None,
    rating: int = None,
    db: Session = Depends(get_db)
):
    query = db.query(Review).order_by(desc(Review.created_at))

    if category_id:
        query = query.filter(Review.category_id == category_id)
    if sentiment:
        query = query.filter(Review.sentiment == sentiment)
    if rating:
        query = query.filter(Review.rating == rating)

    total = query.count()
    reviews = query.offset((page - 1) * limit).limit(limit).all()

    return {
        "total": total,
        "page": page,
        "limit": limit,
        "reviews": [
            {
                "id": r.id,
                "nama": r.nama,
                "rating": r.rating,
                "kritik": r.kritik,
                "saran": r.saran,
                "category": r.category.name if r.category else None,
                "sentiment": r.sentiment,
                "sentiment_score": r.sentiment_score,
                "ai_summary": r.ai_summary,
                "image_path": r.image_path,
                "is_anonymous": r.is_anonymous,
                "created_at": r.created_at.isoformat() if r.created_at else None
            }
            for r in reviews
        ]
    }


# ============================================================================
# Routes - API Admin Dashboard
# ============================================================================

@app.get("/api/admin/stats")
async def get_admin_stats(db: Session = Depends(get_db)):
    total_reviews = db.query(Review).count()
    avg_rating = db.query(func.avg(Review.rating)).scalar() or 0

    sentiment_counts = db.query(
        Review.sentiment, func.count(Review.id)
    ).group_by(Review.sentiment).all()

    category_counts = db.query(
        Category.name, func.count(Review.id)
    ).join(Review, Category.id == Review.category_id).group_by(Category.name).all()

    rating_distribution = db.query(
        Review.rating, func.count(Review.id)
    ).group_by(Review.rating).order_by(Review.rating).all()

    # Recent reviews
    recent_reviews = db.query(Review).order_by(desc(Review.created_at)).limit(5).all()

    # Negative reviews (priority)
    negative_reviews = db.query(Review).filter(
        Review.sentiment == "negative"
    ).order_by(desc(Review.created_at)).limit(10).all()

    return {
        "total_reviews": total_reviews,
        "avg_rating": round(float(avg_rating), 2),
        "sentiment_distribution": {s: c for s, c in sentiment_counts if s},
        "category_distribution": {n: c for n, c in category_counts},
        "rating_distribution": {r: c for r, c in rating_distribution},
        "recent_reviews": [
            {
                "id": r.id,
                "nama": r.nama,
                "rating": r.rating,
                "kritik": r.kritik[:100] + "..." if len(r.kritik) > 100 else r.kritik,
                "sentiment": r.sentiment,
                "category": r.category.name if r.category else None,
                "created_at": r.created_at.isoformat() if r.created_at else None
            }
            for r in recent_reviews
        ],
        "negative_reviews": [
            {
                "id": r.id,
                "nama": r.nama,
                "rating": r.rating,
                "kritik": r.kritik,
                "saran": r.saran,
                "ai_summary": r.ai_summary,
                "category": r.category.name if r.category else None,
                "created_at": r.created_at.isoformat() if r.created_at else None
            }
            for r in negative_reviews
        ]
    }


@app.get("/api/admin/export")
async def export_reviews(db: Session = Depends(get_db)):
    reviews = db.query(Review).order_by(desc(Review.created_at)).all()
    return [
        {
            "id": r.id,
            "nama": r.nama,
            "rating": r.rating,
            "kritik": r.kritik,
            "saran": r.saran,
            "category": r.category.name if r.category else None,
            "sentiment": r.sentiment,
            "sentiment_score": r.sentiment_score,
            "ai_summary": r.ai_summary,
            "is_anonymous": r.is_anonymous,
            "created_at": r.created_at.isoformat() if r.created_at else None
        }
        for r in reviews
    ]


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
