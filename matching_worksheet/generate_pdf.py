# Danish-English Matching Worksheet Generator

from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
import random
import os
import argparse
from word_lists import get_all_word_pairs, get_word_pairs, get_mixed_word_pairs

def main():
    # Parse command line arguments
    parser = argparse.ArgumentParser(description='Generate Danish-English matching worksheets')
    parser.add_argument('--level', '-l', 
                       choices=['beginner', 'intermediate', 'advanced', 'mixed', 'all'],
                       default='all',
                       help='Difficulty level (default: all)')
    parser.add_argument('--output', '-o',
                       default='Danish_English_Matching.pdf',
                       help='Output filename (default: Danish_English_Matching.pdf)')
    
    args = parser.parse_args()
    
    # Get word pairs based on selected level
    if args.level == 'beginner':
        word_pairs = get_word_pairs('beginner')
        title_prefix = "Beginner Level"
    elif args.level == 'intermediate':
        word_pairs = get_word_pairs('intermediate')
        title_prefix = "Intermediate Level"
    elif args.level == 'advanced':
        word_pairs = get_word_pairs('advanced')
        title_prefix = "Advanced Level"
    elif args.level == 'mixed':
        word_pairs = get_mixed_word_pairs(40, 30, 20)
        title_prefix = "Mixed Level"
    else:  # 'all'
        word_pairs = get_all_word_pairs()
        title_prefix = "All Levels"

    # Shuffle and divide into groups of 30 pairs per page
    random.shuffle(word_pairs)
    pages = [word_pairs[i:i+30] for i in range(0, len(word_pairs), 30)]

    # Generate the PDF
    output_dir = "./output"
    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, args.output)
    
    doc = SimpleDocTemplate(output_path, pagesize=A4)
    styles = getSampleStyleSheet()
    elements = []

    for i, page in enumerate(pages):
        danish_words = [pair[0] for pair in page]
        english_words = [pair[1] for pair in page]
        random.shuffle(english_words)

        elements.append(Paragraph(f"{title_prefix} - Page {i+1}", styles['Heading2']))
        elements.append(Spacer(1, 12))

        data = [["Danish", "English"]]
        for d, e in zip(danish_words, english_words):
            data.append([d, e])

        table = Table(data, colWidths=[200, 200])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold')
        ]))

        elements.append(table)
        
        # Add page break after each page except the last one
        if i < len(pages) - 1:
            elements.append(PageBreak())

    doc.build(elements)
    print(f"Generated worksheet: {output_path}")
    return output_path

if __name__ == "__main__":
    main()
