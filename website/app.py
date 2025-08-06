from fastapi import FastAPI, Request, Depends, HTTPException, File, UploadFile, Form
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, FileResponse, JSONResponse
from sqlalchemy.orm import Session
from database import get_db, PDFDocument, create_tables
from typing import List, Optional
import os
import json
from pathlib import Path

# Create FastAPI app
app = FastAPI(
    title="Danish Learning PDF Hub",
    description="Browse, search, and download Danish-English learning worksheets",
    version="1.0.0"
)

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# Templates
templates = Jinja2Templates(directory="templates")

# Initialize database
@app.on_event("startup")
async def startup_event():
    create_tables()
    # Populate database with existing PDFs if empty
    await populate_existing_pdfs()

async def populate_existing_pdfs():
    """Scan existing PDF files and add them to the database if not already present."""
    db = next(get_db())
    
    # Check if database is already populated
    existing_count = db.query(PDFDocument).count()
    if existing_count > 0:
        db.close()
        return
    
    # Scan the matching_worksheet/output directory
    pdf_dir = Path("../matching_worksheet/output")
    if not pdf_dir.exists():
        db.close()
        return
    
    # Map filenames to metadata
    pdf_mappings = {
        "Danish_English_Beginner.pdf": {
            "title": "Danish-English Beginner Vocabulary",
            "category": "vocabulary",
            "level": "beginner",
            "word_count": 80,
            "description": "Basic everyday Danish words for beginners"
        },
        "Danish_English_Intermediate.pdf": {
            "title": "Danish-English Intermediate Vocabulary",
            "category": "vocabulary", 
            "level": "intermediate",
            "word_count": 80,
            "description": "More complex Danish vocabulary for intermediate learners"
        },
        "Danish_English_Advanced.pdf": {
            "title": "Danish-English Advanced Vocabulary",
            "category": "vocabulary",
            "level": "advanced", 
            "word_count": 80,
            "description": "Complex and abstract Danish vocabulary for advanced learners"
        },
        "Danish_English_Mixed.pdf": {
            "title": "Danish-English Mixed Difficulty",
            "category": "vocabulary",
            "level": "mixed",
            "word_count": 90,
            "description": "Mixed difficulty worksheet combining beginner, intermediate, and advanced words"
        },
        "Danish_English_All_Levels.pdf": {
            "title": "Danish-English Complete Vocabulary",
            "category": "vocabulary",
            "level": "all",
            "word_count": 240,
            "description": "Complete collection of all Danish vocabulary across all difficulty levels"
        }
    }
    
    # Add existing PDFs to database
    for filename, metadata in pdf_mappings.items():
        file_path = pdf_dir / filename
        if file_path.exists():
            pdf_doc = PDFDocument(
                filename=filename,
                title=metadata["title"],
                category=metadata["category"],
                level=metadata["level"],
                word_count=metadata["word_count"],
                description=metadata["description"],
                file_path=str(file_path.absolute()),
                file_size=file_path.stat().st_size
            )
            db.add(pdf_doc)
    
    db.commit()
    db.close()

# Routes
@app.get("/", response_class=HTMLResponse)
async def home(request: Request, db: Session = Depends(get_db)):
    """Home page showing PDF categories and overview."""
    # Get counts by category and level
    total_pdfs = db.query(PDFDocument).count()
    levels = db.query(PDFDocument.level).distinct().all()
    categories = db.query(PDFDocument.category).distinct().all()
    
    return templates.TemplateResponse("index.html", {
        "request": request,
        "total_pdfs": total_pdfs,
        "levels": [level[0] for level in levels],
        "categories": [cat[0] for cat in categories]
    })

@app.get("/browse", response_class=HTMLResponse)
@app.get("/browse/{category}", response_class=HTMLResponse)
async def browse_pdfs(request: Request, category: Optional[str] = None, 
                     level: Optional[str] = None, db: Session = Depends(get_db)):
    """Browse PDFs by category and level."""
    query = db.query(PDFDocument)
    
    if category:
        query = query.filter(PDFDocument.category == category)
    if level:
        query = query.filter(PDFDocument.level == level)
        
    pdfs = query.order_by(PDFDocument.level, PDFDocument.title).all()
    
    return templates.TemplateResponse("browse.html", {
        "request": request,
        "pdfs": pdfs,
        "current_category": category,
        "current_level": level,
        "categories": ["vocabulary", "grammar", "meta"],
        "levels": ["beginner", "intermediate", "advanced", "mixed", "all"]
    })

@app.get("/search", response_class=HTMLResponse)
async def search_pdfs(request: Request, q: Optional[str] = None,
                     level: Optional[str] = None, category: Optional[str] = None,
                     db: Session = Depends(get_db)):
    """Search PDFs by title, description, or metadata."""
    query = db.query(PDFDocument)
    
    if q:
        search_term = f"%{q}%"
        query = query.filter(
            PDFDocument.title.ilike(search_term) |
            PDFDocument.description.ilike(search_term)
        )
    
    if level:
        query = query.filter(PDFDocument.level == level)
    if category:
        query = query.filter(PDFDocument.category == category)
        
    pdfs = query.order_by(PDFDocument.title).all()
    
    return templates.TemplateResponse("search.html", {
        "request": request,
        "pdfs": pdfs,
        "query": q,
        "current_level": level,
        "current_category": category,
        "categories": ["vocabulary", "grammar", "meta"],
        "levels": ["beginner", "intermediate", "advanced", "mixed", "all"]
    })

@app.get("/download/{pdf_id}")
async def download_pdf(pdf_id: int, db: Session = Depends(get_db)):
    """Download a PDF file."""
    pdf = db.query(PDFDocument).filter(PDFDocument.id == pdf_id).first()
    
    if not pdf:
        raise HTTPException(status_code=404, detail="PDF not found")
    
    if not os.path.exists(pdf.file_path):
        raise HTTPException(status_code=404, detail="PDF file not found on disk")
    
    return FileResponse(
        pdf.file_path,
        media_type="application/pdf",
        filename=pdf.filename
    )

# Admin Routes
@app.get("/admin/", response_class=HTMLResponse)
async def admin_dashboard(request: Request, db: Session = Depends(get_db)):
    """Admin dashboard for managing PDFs."""
    from pdf_generator import pdf_service
    
    # Get all PDFs for management
    pdfs = db.query(PDFDocument).order_by(PDFDocument.level, PDFDocument.title).all()
    
    # Get statistics
    stats = pdf_service.get_generation_stats()
    
    return templates.TemplateResponse("admin/dashboard.html", {
        "request": request,
        "pdfs": pdfs,
        "stats": stats
    })

@app.post("/admin/generate")
async def admin_generate_pdf(level: str = Form(...), custom_filename: Optional[str] = Form(None)):
    """Generate a new PDF via admin interface."""
    from pdf_generator import pdf_service
    
    # Generate the PDF
    result = pdf_service.generate_pdf(level, custom_filename)
    
    if result['success']:
        return JSONResponse({
            'success': True,
            'message': result['message'],
            'filename': result['filename'],
            'database_id': result['database_id']
        })
    else:
        return JSONResponse({
            'success': False,
            'error': result['error']
        }, status_code=400)

@app.post("/admin/regenerate-all")
async def admin_regenerate_all():
    """Regenerate all standard PDFs via admin interface."""
    from pdf_generator import pdf_service
    
    result = pdf_service.regenerate_all_pdfs()
    
    return JSONResponse(result)

# API Routes
@app.get("/api/pdfs", response_model=List[dict])
async def get_pdfs_api(category: Optional[str] = None, level: Optional[str] = None,
                       db: Session = Depends(get_db)):
    """JSON API endpoint for PDFs."""
    query = db.query(PDFDocument)
    
    if category:
        query = query.filter(PDFDocument.category == category)
    if level:
        query = query.filter(PDFDocument.level == level)
        
    pdfs = query.all()
    
    return [
        {
            "id": pdf.id,
            "filename": pdf.filename,
            "title": pdf.title,
            "category": pdf.category,
            "level": pdf.level,
            "word_count": pdf.word_count,
            "date_generated": pdf.date_generated.isoformat() if pdf.date_generated else None,
            "file_size": pdf.file_size,
            "description": pdf.description
        }
        for pdf in pdfs
    ]

@app.get("/api/pdfs/{pdf_id}")
async def get_pdf_api(pdf_id: int, db: Session = Depends(get_db)):
    """Get specific PDF metadata via API."""
    pdf = db.query(PDFDocument).filter(PDFDocument.id == pdf_id).first()
    
    if not pdf:
        raise HTTPException(status_code=404, detail="PDF not found")
    
    return {
        "id": pdf.id,
        "filename": pdf.filename,
        "title": pdf.title,
        "category": pdf.category,
        "level": pdf.level,
        "word_count": pdf.word_count,
        "date_generated": pdf.date_generated.isoformat() if pdf.date_generated else None,
        "file_size": pdf.file_size,
        "description": pdf.description
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)