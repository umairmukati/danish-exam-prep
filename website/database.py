from sqlalchemy import create_engine, Column, Integer, String, DateTime, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime
import os

# Database setup
DATABASE_URL = "sqlite:///./pdf_documents.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class PDFDocument(Base):
    __tablename__ = "pdf_documents"
    
    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String, nullable=False, index=True)
    title = Column(String, nullable=False)
    category = Column(String, nullable=False, index=True)  # 'vocabulary', 'grammar', 'meta'
    level = Column(String, nullable=False, index=True)     # 'beginner', 'intermediate', 'advanced', 'mixed', 'all'
    word_count = Column(Integer)
    date_generated = Column(DateTime, default=datetime.utcnow)
    file_size = Column(Integer)
    description = Column(Text)
    file_path = Column(String, nullable=False)  # Full path to the PDF file

    def __repr__(self):
        return f"<PDFDocument(title='{self.title}', level='{self.level}', category='{self.category}')>"

# Create tables
def create_tables():
    Base.metadata.create_all(bind=engine)

# Get database session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()