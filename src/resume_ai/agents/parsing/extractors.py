"""Document extraction utilities for parsing agent."""

import io
import time
from typing import Any, Dict, List, Optional, Tuple, Union
from pathlib import Path

import fitz  # PyMuPDF
import docx
from PIL import Image
import pytesseract
from unstructured.partition.pdf import partition_pdf
from unstructured.partition.docx import partition_docx
from unstructured.partition.text import partition_text

from ...core.logging import get_logger
from ...core.exceptions import ExtractionError
from ...schemas.agents import (
    FileType,
    ExtractionMethod,
    DocumentStructure,
    ParsingError
)

logger = get_logger(__name__)


class DocumentExtractor:
    """Base document extractor."""
    
    def __init__(self, enable_ocr: bool = True, language: str = "eng"):
        self.enable_ocr = enable_ocr
        self.language = language
        
        # OCR configuration
        self.tesseract_config = "--oem 3 --psm 6"
        
        logger.info("Document extractor initialized", enable_ocr=enable_ocr, language=language)
    
    def extract_from_file(
        self,
        file_path: Union[str, Path],
        file_type: Optional[FileType] = None
    ) -> Tuple[str, DocumentStructure, ExtractionMethod]:
        """Extract text and structure from file."""
        file_path = Path(file_path)
        
        if not file_path.exists():
            raise ExtractionError(f"File not found: {file_path}")
        
        # Detect file type if not provided
        if file_type is None:
            file_type = self._detect_file_type(file_path)
        
        start_time = time.time()
        
        try:
            if file_type == FileType.PDF:
                return self._extract_pdf(file_path)
            elif file_type == FileType.DOCX:
                return self._extract_docx(file_path)
            elif file_type == FileType.TXT:
                return self._extract_text(file_path)
            elif file_type in [FileType.PNG, FileType.JPG, FileType.JPEG]:
                return self._extract_image(file_path)
            else:
                raise ExtractionError(f"Unsupported file type: {file_type}")
                
        except Exception as e:
            duration_ms = int((time.time() - start_time) * 1000)
            logger.error(
                "Document extraction failed",
                file_path=str(file_path),
                file_type=file_type.value if file_type else None,
                duration_ms=duration_ms,
                error=str(e)
            )
            raise ExtractionError(f"Failed to extract from {file_path}: {str(e)}") from e
    
    def extract_from_bytes(
        self,
        file_content: bytes,
        file_type: FileType
    ) -> Tuple[str, DocumentStructure, ExtractionMethod]:
        """Extract text and structure from bytes."""
        start_time = time.time()
        
        try:
            if file_type == FileType.PDF:
                return self._extract_pdf_from_bytes(file_content)
            elif file_type == FileType.DOCX:
                return self._extract_docx_from_bytes(file_content)
            elif file_type == FileType.TXT:
                return self._extract_text_from_bytes(file_content)
            elif file_type in [FileType.PNG, FileType.JPG, FileType.JPEG]:
                return self._extract_image_from_bytes(file_content)
            else:
                raise ExtractionError(f"Unsupported file type: {file_type}")
                
        except Exception as e:
            duration_ms = int((time.time() - start_time) * 1000)
            logger.error(
                "Bytes extraction failed",
                file_type=file_type.value,
                content_size=len(file_content),
                duration_ms=duration_ms,
                error=str(e)
            )
            raise ExtractionError(f"Failed to extract from bytes: {str(e)}") from e
    
    def _detect_file_type(self, file_path: Path) -> FileType:
        """Detect file type from extension."""
        suffix = file_path.suffix.lower()
        
        type_mapping = {
            '.pdf': FileType.PDF,
            '.docx': FileType.DOCX,
            '.doc': FileType.DOCX,  # Treat .doc as .docx for now
            '.txt': FileType.TXT,
            '.png': FileType.PNG,
            '.jpg': FileType.JPG,
            '.jpeg': FileType.JPEG,
        }
        
        if suffix not in type_mapping:
            raise ExtractionError(f"Unsupported file extension: {suffix}")
        
        return type_mapping[suffix]
    
    def _extract_pdf(self, file_path: Path) -> Tuple[str, DocumentStructure, ExtractionMethod]:
        """Extract from PDF file."""
        try:
            # Try text extraction first
            doc = fitz.open(file_path)
            text_content = ""
            fonts = set()
            
            for page_num in range(len(doc)):
                page = doc[page_num]
                page_text = page.get_text()
                text_content += page_text + "\n"
                
                # Extract font information
                blocks = page.get_text("dict")["blocks"]
                for block in blocks:
                    if "lines" in block:
                        for line in block["lines"]:
                            for span in line["spans"]:
                                fonts.add(span.get("font", "unknown"))
            
            doc.close()
            
            # Check if we got meaningful text
            if len(text_content.strip()) > 50:
                structure = DocumentStructure(
                    page_count=len(doc),
                    sections=self._detect_sections(text_content),
                    coordinates={},
                    fonts=list(fonts),
                    language=self.language
                )
                return text_content, structure, ExtractionMethod.TEXT
            
            # Fall back to OCR if text extraction failed
            elif self.enable_ocr:
                return self._extract_pdf_with_ocr(file_path)
            else:
                raise ExtractionError("PDF text extraction failed and OCR is disabled")
                
        except Exception as e:
            logger.error("PDF extraction failed", file_path=str(file_path), error=str(e))
            raise ExtractionError(f"PDF extraction failed: {str(e)}") from e
    
    def _extract_pdf_from_bytes(self, content: bytes) -> Tuple[str, DocumentStructure, ExtractionMethod]:
        """Extract from PDF bytes."""
        try:
            doc = fitz.open(stream=content, filetype="pdf")
            text_content = ""
            fonts = set()
            
            for page_num in range(len(doc)):
                page = doc[page_num]
                page_text = page.get_text()
                text_content += page_text + "\n"
                
                # Extract font information
                blocks = page.get_text("dict")["blocks"]
                for block in blocks:
                    if "lines" in block:
                        for line in block["lines"]:
                            for span in line["spans"]:
                                fonts.add(span.get("font", "unknown"))
            
            page_count = len(doc)
            doc.close()
            
            if len(text_content.strip()) > 50:
                structure = DocumentStructure(
                    page_count=page_count,
                    sections=self._detect_sections(text_content),
                    coordinates={},
                    fonts=list(fonts),
                    language=self.language
                )
                return text_content, structure, ExtractionMethod.TEXT
            
            elif self.enable_ocr:
                return self._extract_pdf_bytes_with_ocr(content)
            else:
                raise ExtractionError("PDF text extraction failed and OCR is disabled")
                
        except Exception as e:
            logger.error("PDF bytes extraction failed", error=str(e))
            raise ExtractionError(f"PDF bytes extraction failed: {str(e)}") from e
    
    def _extract_pdf_with_ocr(self, file_path: Path) -> Tuple[str, DocumentStructure, ExtractionMethod]:
        """Extract PDF using OCR."""
        try:
            doc = fitz.open(file_path)
            text_content = ""
            
            for page_num in range(len(doc)):
                page = doc[page_num]
                # Convert page to image
                pix = page.get_pixmap()
                img_data = pix.tobytes("png")
                
                # OCR the image
                image = Image.open(io.BytesIO(img_data))
                page_text = pytesseract.image_to_string(
                    image, 
                    lang=self.language,
                    config=self.tesseract_config
                )
                text_content += page_text + "\n"
            
            page_count = len(doc)
            doc.close()
            
            structure = DocumentStructure(
                page_count=page_count,
                sections=self._detect_sections(text_content),
                coordinates={},
                fonts=[],
                language=self.language
            )
            
            return text_content, structure, ExtractionMethod.OCR
            
        except Exception as e:
            logger.error("PDF OCR extraction failed", file_path=str(file_path), error=str(e))
            raise ExtractionError(f"PDF OCR extraction failed: {str(e)}") from e
    
    def _extract_pdf_bytes_with_ocr(self, content: bytes) -> Tuple[str, DocumentStructure, ExtractionMethod]:
        """Extract PDF bytes using OCR."""
        try:
            doc = fitz.open(stream=content, filetype="pdf")
            text_content = ""
            
            for page_num in range(len(doc)):
                page = doc[page_num]
                pix = page.get_pixmap()
                img_data = pix.tobytes("png")
                
                image = Image.open(io.BytesIO(img_data))
                page_text = pytesseract.image_to_string(
                    image,
                    lang=self.language,
                    config=self.tesseract_config
                )
                text_content += page_text + "\n"
            
            page_count = len(doc)
            doc.close()
            
            structure = DocumentStructure(
                page_count=page_count,
                sections=self._detect_sections(text_content),
                coordinates={},
                fonts=[],
                language=self.language
            )
            
            return text_content, structure, ExtractionMethod.OCR
            
        except Exception as e:
            logger.error("PDF bytes OCR extraction failed", error=str(e))
            raise ExtractionError(f"PDF bytes OCR extraction failed: {str(e)}") from e
    
    def _extract_docx(self, file_path: Path) -> Tuple[str, DocumentStructure, ExtractionMethod]:
        """Extract from DOCX file."""
        try:
            doc = docx.Document(file_path)
            text_content = ""
            sections = []
            
            for paragraph in doc.paragraphs:
                text = paragraph.text.strip()
                if text:
                    text_content += text + "\n"
                    
                    # Detect headings based on style
                    if paragraph.style.name.startswith('Heading'):
                        sections.append(text)
            
            structure = DocumentStructure(
                page_count=1,  # DOCX doesn't have clear page boundaries
                sections=sections if sections else self._detect_sections(text_content),
                coordinates={},
                fonts=[],
                language=self.language
            )
            
            return text_content, structure, ExtractionMethod.STRUCTURED
            
        except Exception as e:
            logger.error("DOCX extraction failed", file_path=str(file_path), error=str(e))
            raise ExtractionError(f"DOCX extraction failed: {str(e)}") from e
    
    def _extract_docx_from_bytes(self, content: bytes) -> Tuple[str, DocumentStructure, ExtractionMethod]:
        """Extract from DOCX bytes."""
        try:
            doc = docx.Document(io.BytesIO(content))
            text_content = ""
            sections = []
            
            for paragraph in doc.paragraphs:
                text = paragraph.text.strip()
                if text:
                    text_content += text + "\n"
                    
                    if paragraph.style.name.startswith('Heading'):
                        sections.append(text)
            
            structure = DocumentStructure(
                page_count=1,
                sections=sections if sections else self._detect_sections(text_content),
                coordinates={},
                fonts=[],
                language=self.language
            )
            
            return text_content, structure, ExtractionMethod.STRUCTURED
            
        except Exception as e:
            logger.error("DOCX bytes extraction failed", error=str(e))
            raise ExtractionError(f"DOCX bytes extraction failed: {str(e)}") from e
    
    def _extract_text(self, file_path: Path) -> Tuple[str, DocumentStructure, ExtractionMethod]:
        """Extract from plain text file."""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                text_content = f.read()
            
            structure = DocumentStructure(
                page_count=1,
                sections=self._detect_sections(text_content),
                coordinates={},
                fonts=[],
                language=self.language
            )
            
            return text_content, structure, ExtractionMethod.TEXT
            
        except Exception as e:
            logger.error("Text extraction failed", file_path=str(file_path), error=str(e))
            raise ExtractionError(f"Text extraction failed: {str(e)}") from e
    
    def _extract_text_from_bytes(self, content: bytes) -> Tuple[str, DocumentStructure, ExtractionMethod]:
        """Extract from text bytes."""
        try:
            text_content = content.decode('utf-8')
            
            structure = DocumentStructure(
                page_count=1,
                sections=self._detect_sections(text_content),
                coordinates={},
                fonts=[],
                language=self.language
            )
            
            return text_content, structure, ExtractionMethod.TEXT
            
        except Exception as e:
            logger.error("Text bytes extraction failed", error=str(e))
            raise ExtractionError(f"Text bytes extraction failed: {str(e)}") from e
    
    def _extract_image(self, file_path: Path) -> Tuple[str, DocumentStructure, ExtractionMethod]:
        """Extract from image file using OCR."""
        if not self.enable_ocr:
            raise ExtractionError("OCR is disabled but required for image extraction")
        
        try:
            image = Image.open(file_path)
            text_content = pytesseract.image_to_string(
                image,
                lang=self.language,
                config=self.tesseract_config
            )
            
            structure = DocumentStructure(
                page_count=1,
                sections=self._detect_sections(text_content),
                coordinates={},
                fonts=[],
                language=self.language
            )
            
            return text_content, structure, ExtractionMethod.OCR
            
        except Exception as e:
            logger.error("Image extraction failed", file_path=str(file_path), error=str(e))
            raise ExtractionError(f"Image extraction failed: {str(e)}") from e
    
    def _extract_image_from_bytes(self, content: bytes) -> Tuple[str, DocumentStructure, ExtractionMethod]:
        """Extract from image bytes using OCR."""
        if not self.enable_ocr:
            raise ExtractionError("OCR is disabled but required for image extraction")
        
        try:
            image = Image.open(io.BytesIO(content))
            text_content = pytesseract.image_to_string(
                image,
                lang=self.language,
                config=self.tesseract_config
            )
            
            structure = DocumentStructure(
                page_count=1,
                sections=self._detect_sections(text_content),
                coordinates={},
                fonts=[],
                language=self.language
            )
            
            return text_content, structure, ExtractionMethod.OCR
            
        except Exception as e:
            logger.error("Image bytes extraction failed", error=str(e))
            raise ExtractionError(f"Image bytes extraction failed: {str(e)}") from e
    
    def _detect_sections(self, text: str) -> List[str]:
        """Detect resume sections from text."""
        # Common resume section headers
        section_patterns = [
            "contact", "summary", "objective", "experience", "employment",
            "work", "education", "skills", "projects", "achievements", 
            "awards", "certifications", "languages", "interests",
            "references", "publications", "volunteer"
        ]
        
        lines = text.lower().split('\n')
        detected_sections = []
        
        for line in lines:
            line = line.strip()
            if len(line) > 0 and len(line) < 50:  # Likely a header
                for pattern in section_patterns:
                    if pattern in line:
                        detected_sections.append(line)
                        break
        
        return detected_sections[:10]  # Limit to 10 sections