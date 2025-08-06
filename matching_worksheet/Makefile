# Danish-English Matching Worksheet Generator Makefile

# Python interpreter
PYTHON = python3

# Script name
SCRIPT = generate_pdf.py

# Output directory
OUTPUT_DIR = output

# Ensure output directory exists
$(OUTPUT_DIR):
	mkdir -p $(OUTPUT_DIR)

# Generate beginner level worksheet
beginner: $(OUTPUT_DIR)
	$(PYTHON) $(SCRIPT) --level beginner --output Danish_English_Beginner.pdf

# Generate intermediate level worksheet
intermediate: $(OUTPUT_DIR)
	$(PYTHON) $(SCRIPT) --level intermediate --output Danish_English_Intermediate.pdf

# Generate advanced level worksheet
advanced: $(OUTPUT_DIR)
	$(PYTHON) $(SCRIPT) --level advanced --output Danish_English_Advanced.pdf

# Generate mixed difficulty worksheet
mixed: $(OUTPUT_DIR)
	$(PYTHON) $(SCRIPT) --level mixed --output Danish_English_Mixed.pdf

# Generate all levels combined worksheet
all: $(OUTPUT_DIR)
	$(PYTHON) $(SCRIPT) --level all --output Danish_English_All_Levels.pdf

# Generate all worksheets
worksheets: beginner intermediate advanced mixed all
	@echo "All worksheets generated successfully!"

# Clean generated files
clean:
	rm -rf $(OUTPUT_DIR)
	@echo "Cleaned output directory"

# Install required dependencies
install:
	pip install reportlab
	@echo "Installed required dependencies"

# Help target
help:
	@echo "Danish-English Matching Worksheet Generator"
	@echo ""
	@echo "Available targets:"
	@echo "  beginner     - Generate beginner level worksheet (80 basic words)"
	@echo "  intermediate - Generate intermediate level worksheet (80 moderate words)"
	@echo "  advanced     - Generate advanced level worksheet (80 complex words)"
	@echo "  mixed        - Generate mixed difficulty worksheet (40 beginner + 30 intermediate + 20 advanced)"
	@echo "  all          - Generate worksheet with all 240 words"
	@echo "  worksheets   - Generate all worksheet types"
	@echo "  clean        - Remove generated PDF files"
	@echo "  install      - Install required Python dependencies"
	@echo "  help         - Show this help message"
	@echo ""
	@echo "Examples:"
	@echo "  make beginner    # Generate only beginner level"
	@echo "  make worksheets  # Generate all difficulty levels"
	@echo "  make clean       # Clean up generated files"

# Default target
.DEFAULT_GOAL := help

# Declare phony targets
.PHONY: beginner intermediate advanced mixed all worksheets clean install help