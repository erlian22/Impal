from datetime import datetime
from sqlalchemy import create_engine, Column, Integer, String, Text, Float, Boolean, DateTime, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from dotenv import load_dotenv
import bcrypt

# Password hashing functions
def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))

load_dotenv()

# Database connection - Using SQLite for local development
DATABASE_URL = "sqlite:///./telu_reviews.db"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Models
class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    nim = Column(String(20), unique=True, index=True, nullable=False)
    email = Column(String(100), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    nama = Column(String(100), nullable=False)
    fakultas = Column(String(100))
    prodi = Column(String(100))
    created_at = Column(DateTime, default=datetime.utcnow)
    is_active = Column(Boolean, default=True)
    is_admin = Column(Boolean, default=False)

    reviews = relationship("Review", back_populates="user")


class Category(Base):
    __tablename__ = "categories"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(50), unique=True, nullable=False)
    description = Column(String(255))
    icon = Column(String(50))  # Icon class name

    reviews = relationship("Review", back_populates="category")


class Review(Base):
    __tablename__ = "reviews"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)  # Nullable for anonymous
    category_id = Column(Integer, ForeignKey("categories.id"), nullable=False)

    nama = Column(String(100), nullable=False)
    rating = Column(Integer, nullable=False)  # 1-5
    kritik = Column(Text, nullable=False)
    saran = Column(Text)  # Optional
    image_path = Column(String(255))  # Optional

    is_anonymous = Column(Boolean, default=False)

    # AI Analysis results
    sentiment = Column(String(20))  # positive, negative, neutral
    sentiment_score = Column(Float)
    ai_summary = Column(Text)
    ai_categories = Column(Text)  # JSON string of detected topics

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user = relationship("User", back_populates="reviews")
    category = relationship("Category", back_populates="reviews")


# Create tables
def init_db():
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        # Seed categories if empty
        if db.query(Category).count() == 0:
            categories = [
                Category(name="Fasilitas", description="Gedung, ruang kelas, laboratorium, perpustakaan", icon="building"),
                Category(name="Dosen & Pengajaran", description="Kualitas dosen, metode pengajaran, bimbingan", icon="chalkboard-teacher"),
                Category(name="Pelayanan Akademik", description="Administrasi, BAA, kemahasiswaan", icon="user-tie"),
                Category(name="Keamanan", description="Satpam, CCTV, keamanan kampus", icon="shield-alt"),
                Category(name="Parkir & Transportasi", description="Area parkir, akses kendaraan, ojol", icon="car"),
                Category(name="Kebersihan", description="Kebersihan kampus, toilet, kantin", icon="broom"),
                Category(name="Kantin & Makanan", description="Harga, kualitas, variasi makanan", icon="utensils"),
                Category(name="Asrama", description="Fasilitas asrama, aturan, kenyamanan", icon="home"),
                Category(name="WiFi & Teknologi", description="Internet, sistem informasi, iGracias", icon="wifi"),
                Category(name="Lainnya", description="Kategori lain yang tidak termasuk di atas", icon="ellipsis-h"),
            ]
            db.add_all(categories)
            db.commit()

        # Seed default admin user if not exists
        if not db.query(User).filter(User.email == "erlianpl@student.telkomuniversity.ac.id").first():
            admin_user = User(
                nim="103042310009",
                email="erlianpl@student.telkomuniversity.ac.id",
                password_hash=hash_password("@Anissa22"),
                nama="Erlian",
                fakultas="FIF",
                prodi="S1 Informatika",
                is_admin=True
            )
            db.add(admin_user)
            db.commit()
            print("[OK] Default admin user created: erlianpl@student.telkomuniversity.ac.id")
    finally:
        db.close()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
