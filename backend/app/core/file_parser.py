import io
import docx
import pypdf

def extract_text_from_file(file_content: bytes, filename: str) -> str:
    """
    Extract text content from various file formats.
    """
    filename_lower = filename.lower()
    
    try:
        if filename_lower.endswith('.txt'):
            return file_content.decode('utf-8', errors='ignore')
            
        elif filename_lower.endswith('.docx'):
            doc = docx.Document(io.BytesIO(file_content))
            return "\n".join([para.text for para in doc.paragraphs])
            
        elif filename_lower.endswith('.pdf'):
            reader = pypdf.PdfReader(io.BytesIO(file_content))
            text = []
            for page in reader.pages:
                text.append(page.extract_text())
            return "\n".join(text)
            
        else:
            # Fallback for other types if they are text-based
            try:
                return file_content.decode('utf-8')
            except:
                return ""
    except Exception as e:
        print(f"Error parsing file {filename}: {str(e)}")
        return ""
