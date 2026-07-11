import os
import zipfile
import logging
import pandas as pd
from pypdf import PdfReader
from docx import Document
from pptx import Presentation

logger = logging.getLogger("file_processor")

def process_file(filepath, filename):
    """
    Directs the file to the appropriate parser based on extension.
    Returns extracted text content.
    """
    ext = filename.split('.')[-1].lower() if '.' in filename else ''
    
    try:
        if ext == 'pdf':
            return parse_pdf(filepath)
        elif ext in ['docx', 'doc']:
            return parse_docx(filepath)
        elif ext in ['pptx', 'ppt']:
            return parse_pptx(filepath)
        elif ext in ['xlsx', 'xls']:
            return parse_excel(filepath)
        elif ext == 'csv':
            return parse_csv(filepath)
        elif ext in ['txt', 'py', 'js', 'html', 'css', 'json', 'md', 'xml', 'yaml', 'yml']:
            return parse_text_file(filepath)
        elif ext == 'zip':
            return parse_zip_file(filepath)
        elif ext in ['png', 'jpg', 'jpeg', 'gif', 'webp']:
            # For images, we can provide image metadata details, OCR stub, or handle vision.
            return f"[Uploaded Image: {filename}. Description/OCR will be extracted via the visual models.]"
        else:
            return f"[Uploaded File: {filename} of unsupported textual parsing format. Filename reference saved.]"
    except Exception as e:
        logger.error(f"Error parsing file {filename}: {e}", exc_info=True)
        return f"[Parsing Error: Could not extract text from document {filename}. Error: {str(e)}]"

def parse_pdf(filepath):
    """Extract text from PDF pages."""
    reader = PdfReader(filepath)
    text = []
    for i, page in enumerate(reader.pages):
        page_text = page.extract_text()
        if page_text:
            text.append(f"--- Page {i+1} ---\n{page_text.strip()}")
    return "\n\n".join(text)

def parse_docx(filepath):
    """Extract text from Word document."""
    doc = Document(filepath)
    text = []
    for p in doc.paragraphs:
        if p.text:
            text.append(p.text)
    return "\n".join(text)

def parse_pptx(filepath):
    """Extract text from PowerPoint presentations."""
    prs = Presentation(filepath)
    text = []
    for i, slide in enumerate(prs.slides):
        slide_text = []
        for shape in slide.shapes:
            if hasattr(shape, "text") and shape.text.strip():
                slide_text.append(shape.text.strip())
        if slide_text:
            text.append(f"--- Slide {i+1} ---\n" + "\n".join(slide_text))
    return "\n\n".join(text)

def parse_excel(filepath):
    """Extract sheets and convert them to markdown tables."""
    xl = pd.ExcelFile(filepath)
    text = []
    for sheet_name in xl.sheet_names:
        df = xl.parse(sheet_name)
        # Limit rows to avoid flooding context if spreadsheet is massive
        preview_df = df.head(100)
        markdown_table = preview_df.to_markdown(index=False)
        text.append(f"--- Sheet: {sheet_name} (Showing top 100 rows) ---\n{markdown_table}")
    return "\n\n".join(text)

def parse_csv(filepath):
    """Convert CSV file to markdown table representation."""
    df = pd.read_csv(filepath)
    preview_df = df.head(100)
    markdown_table = preview_df.to_markdown(index=False)
    return f"--- CSV File Content (Showing top 100 rows) ---\n{markdown_table}"

def parse_text_file(filepath):
    """Read a standard plain text file."""
    encodings = ['utf-8', 'latin-1', 'cp1252']
    for encoding in encodings:
        try:
            with open(filepath, 'r', encoding=encoding) as f:
                return f.read()
        except UnicodeDecodeError:
            continue
    raise UnicodeDecodeError("utf-8", b"", 0, 0, "Failed to decode text file with standard encodings.")

def parse_zip_file(filepath):
    """Inspect ZIP file contents and extract text files."""
    text = ["ZIP archive contents:"]
    with zipfile.ZipFile(filepath, 'r') as archive:
        file_list = archive.namelist()
        text.append(f"Files inside archive: {', '.join(file_list)}\n")
        
        # Read first 5 text files in ZIP to avoid context blowup
        text_count = 0
        for info in archive.infolist():
            if text_count >= 5:
                break
            ext = info.filename.split('.')[-1].lower() if '.' in info.filename else ''
            if ext in ['txt', 'md', 'py', 'js', 'json', 'csv', 'html', 'css'] and not info.is_dir():
                with archive.open(info.filename) as f:
                    try:
                        content = f.read().decode('utf-8', errors='ignore')
                        text.append(f"--- File: {info.filename} inside ZIP ---\n{content[:5000]}...")
                        text_count += 1
                    except Exception:
                        pass
    return "\n\n".join(text)
