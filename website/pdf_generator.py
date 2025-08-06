"""
PDF Generation Integration Module

This module integrates the existing PDF generation system with the web application.
It provides functions to generate new PDFs and automatically update the database.
"""

import sys
import os
from pathlib import Path
from datetime import datetime
from typing import Optional
import subprocess

# Add the matching_worksheet directory to the path to import the existing modules
sys.path.append(str(Path(__file__).parent.parent / "matching_worksheet"))

try:
    from word_lists import get_word_pairs, get_mixed_word_pairs, get_all_word_pairs
except ImportError:
    # Fallback if the import doesn't work
    print("Warning: Could not import word_lists module. PDF generation may not work.")
    get_word_pairs = None
    get_mixed_word_pairs = None 
    get_all_word_pairs = None

from database import PDFDocument, SessionLocal

class PDFGenerationService:
    """Service class for generating PDFs and managing database entries."""
    
    def __init__(self):
        self.output_dir = Path(__file__).parent.parent / "matching_worksheet" / "output"
        self.script_path = Path(__file__).parent.parent / "matching_worksheet" / "generate_pdf.py"
        
    def generate_pdf(self, level: str, custom_filename: Optional[str] = None) -> dict:
        """
        Generate a new PDF worksheet and add it to the database.
        
        Args:
            level (str): Difficulty level ('beginner', 'intermediate', 'advanced', 'mixed', 'all')
            custom_filename (str, optional): Custom filename for the PDF
            
        Returns:
            dict: Result containing success status, file path, and database ID
        """
        try:
            # Generate filename if not provided
            if not custom_filename:
                level_map = {
                    'beginner': 'Danish_English_Beginner.pdf',
                    'intermediate': 'Danish_English_Intermediate.pdf', 
                    'advanced': 'Danish_English_Advanced.pdf',
                    'mixed': 'Danish_English_Mixed.pdf',
                    'all': 'Danish_English_All_Levels.pdf'
                }
                custom_filename = level_map.get(level, f'Danish_English_{level.title()}.pdf')
            
            # Ensure output directory exists
            self.output_dir.mkdir(parents=True, exist_ok=True)
            
            # Run the PDF generation script
            cmd = [
                sys.executable, 
                str(self.script_path),
                '--level', level,
                '--output', custom_filename
            ]
            
            result = subprocess.run(
                cmd, 
                cwd=str(self.script_path.parent),
                capture_output=True, 
                text=True
            )
            
            if result.returncode != 0:
                return {
                    'success': False,
                    'error': f'PDF generation failed: {result.stderr}',
                    'stdout': result.stdout
                }
            
            # Get the generated file path
            file_path = self.output_dir / custom_filename
            
            if not file_path.exists():
                return {
                    'success': False,
                    'error': f'Generated PDF file not found at {file_path}'
                }
            
            # Add to database
            db_result = self._add_to_database(level, custom_filename, file_path)
            
            return {
                'success': True,
                'file_path': str(file_path),
                'filename': custom_filename,
                'database_id': db_result['id'],
                'message': f'Successfully generated {custom_filename}'
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': f'Unexpected error during PDF generation: {str(e)}'
            }
    
    def _add_to_database(self, level: str, filename: str, file_path: Path) -> dict:
        """Add generated PDF to the database."""
        db = SessionLocal()
        
        try:
            # Check if PDF already exists in database
            existing_pdf = db.query(PDFDocument).filter(
                PDFDocument.filename == filename
            ).first()
            
            if existing_pdf:
                # Update existing record
                existing_pdf.date_generated = datetime.utcnow()
                existing_pdf.file_size = file_path.stat().st_size
                existing_pdf.file_path = str(file_path.absolute())
                db.commit()
                return {'id': existing_pdf.id, 'action': 'updated'}
            
            # Create metadata based on level
            metadata = self._get_pdf_metadata(level, filename)
            
            # Create new database entry
            pdf_doc = PDFDocument(
                filename=filename,
                title=metadata['title'],
                category=metadata['category'],
                level=level,
                word_count=metadata['word_count'],
                description=metadata['description'],
                file_path=str(file_path.absolute()),
                file_size=file_path.stat().st_size,
                date_generated=datetime.utcnow()
            )
            
            db.add(pdf_doc)
            db.commit()
            
            return {'id': pdf_doc.id, 'action': 'created'}
            
        finally:
            db.close()
    
    def _get_pdf_metadata(self, level: str, filename: str) -> dict:
        """Get metadata for a PDF based on its level."""
        metadata_map = {
            'beginner': {
                'title': 'Danish-English Beginner Vocabulary',
                'category': 'vocabulary',
                'word_count': 80,
                'description': 'Basic everyday Danish words perfect for beginners'
            },
            'intermediate': {
                'title': 'Danish-English Intermediate Vocabulary',
                'category': 'vocabulary',
                'word_count': 80,
                'description': 'More complex Danish vocabulary for intermediate learners'
            },
            'advanced': {
                'title': 'Danish-English Advanced Vocabulary',
                'category': 'vocabulary',
                'word_count': 80,
                'description': 'Complex and abstract Danish vocabulary for advanced learners'
            },
            'mixed': {
                'title': 'Danish-English Mixed Difficulty',
                'category': 'vocabulary',
                'word_count': 90,
                'description': 'Mixed difficulty worksheet combining multiple levels'
            },
            'all': {
                'title': 'Danish-English Complete Vocabulary',
                'category': 'vocabulary', 
                'word_count': 240,
                'description': 'Complete collection of Danish vocabulary across all levels'
            }
        }
        
        return metadata_map.get(level, {
            'title': f'Danish-English {level.title()} Worksheet',
            'category': 'vocabulary',
            'word_count': 0,
            'description': f'Danish vocabulary worksheet at {level} level'
        })
    
    def regenerate_all_pdfs(self) -> dict:
        """Regenerate all standard PDF worksheets."""
        results = []
        levels = ['beginner', 'intermediate', 'advanced', 'mixed', 'all']
        
        for level in levels:
            result = self.generate_pdf(level)
            results.append({
                'level': level,
                'success': result['success'],
                'filename': result.get('filename', ''),
                'error': result.get('error', '')
            })
        
        successful = sum(1 for r in results if r['success'])
        total = len(results)
        
        return {
            'success': successful == total,
            'results': results,
            'summary': f'Generated {successful}/{total} PDFs successfully'
        }
    
    def get_generation_stats(self) -> dict:
        """Get statistics about PDF generation."""
        db = SessionLocal()
        
        try:
            total_pdfs = db.query(PDFDocument).count()
            levels = db.query(PDFDocument.level).distinct().all()
            categories = db.query(PDFDocument.category).distinct().all()
            
            # Get file sizes
            total_size = sum(pdf.file_size or 0 for pdf in db.query(PDFDocument).all())
            
            return {
                'total_pdfs': total_pdfs,
                'levels': [level[0] for level in levels],
                'categories': [cat[0] for cat in categories],
                'total_size_bytes': total_size,
                'total_size_mb': round(total_size / (1024 * 1024), 2)
            }
            
        finally:
            db.close()

# Initialize the service
pdf_service = PDFGenerationService()