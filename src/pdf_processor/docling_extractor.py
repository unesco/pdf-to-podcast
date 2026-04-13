"""
PDF extraction using Docling (IBM Granite Document Understanding)
"""

import json
from pathlib import Path
from typing import Optional, Union
import logging

from docling.document_converter import DocumentConverter
from docling.datamodel.base_models import InputFormat

from .models import ExtractedDocument, ExtractedSection


logger = logging.getLogger(__name__)


class DoclingExtractor:
    """Extract and structure content from PDFs using Docling"""

    def __init__(self):
        """Initialize the Docling converter"""
        self.converter = DocumentConverter()
        logger.info("DoclingExtractor initialized")

    def _fix_encoding_issues(self, text: str) -> str:
        """Fix common encoding issues in extracted text"""
        replacements = {
            "e'e": "eff",  # e'ective -> effective
            "a'i": "affi",  # a'irmed -> affirmed
            "o'e": "off",  # o'er -> offer
            "di'e": "diffe",  # di'erent -> different
            "\u2019": "'",  # Smart quote to regular quote
            "\u2018": "'",
            "\u201c": '"',
            "\u201d": '"',
        }

        for old, new in replacements.items():
            text = text.replace(old, new)

        return text

    def _split_long_section(self, section: ExtractedSection, max_length: int = 4000) -> list[ExtractedSection]:
        """Split a long section into smaller chunks at paragraph boundaries"""
        if len(section.content) <= max_length:
            return [section]

        # Split by paragraphs (double newlines)
        paragraphs = section.content.split('\n\n')

        chunks = []
        current_chunk = []
        current_length = 0

        for para in paragraphs:
            para_length = len(para)

            if current_length + para_length > max_length and current_chunk:
                # Save current chunk
                chunks.append('\n\n'.join(current_chunk))
                current_chunk = [para]
                current_length = para_length
            else:
                current_chunk.append(para)
                current_length += para_length + 2  # +2 for \n\n

        # Add remaining chunk
        if current_chunk:
            chunks.append('\n\n'.join(current_chunk))

        # Create new sections
        result = []
        for i, chunk in enumerate(chunks):
            title = section.title
            if len(chunks) > 1 and title:
                title = f"{title} (Part {i+1})"

            result.append(ExtractedSection(
                title=title,
                content=chunk,
                section_type=section.section_type,
                page_number=section.page_number
            ))

        return result

    def extract_pdf(self, pdf_path: Union[str, Path]) -> ExtractedDocument:
        """
        Extract content from a PDF file

        Args:
            pdf_path: Path to the PDF file

        Returns:
            ExtractedDocument with structured content

        Raises:
            FileNotFoundError: If PDF file doesn't exist
            Exception: If extraction fails
        """
        pdf_path = Path(pdf_path)

        if not pdf_path.exists():
            raise FileNotFoundError(f"PDF file not found: {pdf_path}")

        logger.info(f"Extracting PDF: {pdf_path}")

        try:
            # Convert the document
            result = self.converter.convert(str(pdf_path))

            # Extract document content
            doc_content = result.document

            # Extract title (from first heading or metadata)
            title = None
            if hasattr(doc_content, 'title') and doc_content.title:
                title = doc_content.title

            # Extract sections
            sections = []

            # Get markdown representation which is well-structured
            markdown_content = doc_content.export_to_markdown()

            # Fix encoding issues
            markdown_content = self._fix_encoding_issues(markdown_content)

            # Parse markdown into sections (simple approach)
            # For now, we'll store the full content and split by major headings
            current_section_title = None
            current_section_content = []

            for line in markdown_content.split('\n'):
                # Check if it's a major heading (## or #)
                if line.startswith('## '):
                    # Save previous section if exists
                    if current_section_content:
                        content = '\n'.join(current_section_content).strip()
                        # Only add non-empty sections
                        if content:
                            sections.append(ExtractedSection(
                                title=current_section_title,
                                content=content,
                                section_type="text"
                            ))
                    # Start new section
                    current_section_title = line.replace('## ', '').strip()
                    current_section_content = []
                elif line.startswith('# '):
                    # Main title - extract if we don't have one
                    extracted_title = line.replace('# ', '').strip()
                    if not title and extracted_title:
                        title = extracted_title
                else:
                    current_section_content.append(line)

            # Add final section
            if current_section_content:
                content = '\n'.join(current_section_content).strip()
                if content:  # Only add non-empty sections
                    sections.append(ExtractedSection(
                        title=current_section_title,
                        content=content,
                        section_type="text"
                    ))

            # If no sections were found, add the whole content as one section
            if not sections:
                sections.append(ExtractedSection(
                    content=markdown_content,
                    section_type="text"
                ))

            # Split long sections
            processed_sections = []
            for section in sections:
                split_sections = self._split_long_section(section, max_length=4000)
                processed_sections.extend(split_sections)

            # Create extracted document
            extracted_doc = ExtractedDocument(
                filename=pdf_path.name,
                title=title,
                sections=processed_sections,
                metadata={
                    "source_path": str(pdf_path),
                    "num_pages": getattr(doc_content, 'num_pages', None),
                }
            )

            logger.info(f"Successfully extracted {len(processed_sections)} sections from {pdf_path.name}")
            return extracted_doc

        except Exception as e:
            logger.error(f"Failed to extract PDF {pdf_path}: {str(e)}")
            raise

    def save_to_json(self, extracted_doc: ExtractedDocument, output_path: Union[str, Path]) -> Path:
        """
        Save extracted document to JSON file

        Args:
            extracted_doc: The extracted document
            output_path: Path to save JSON file

        Returns:
            Path to saved JSON file
        """
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(extracted_doc.model_dump(), f, indent=2, default=str)

        logger.info(f"Saved extracted content to {output_path}")
        return output_path

    def save_to_markdown(self, extracted_doc: ExtractedDocument, output_path: Union[str, Path]) -> Path:
        """
        Save extracted document to Markdown file

        Args:
            extracted_doc: The extracted document
            output_path: Path to save Markdown file

        Returns:
            Path to saved Markdown file
        """
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(extracted_doc.to_markdown())

        logger.info(f"Saved markdown to {output_path}")
        return output_path


def extract_pdf_cli(pdf_path: str, output_dir: Optional[str] = None) -> ExtractedDocument:
    """
    CLI interface for PDF extraction

    Args:
        pdf_path: Path to PDF file
        output_dir: Directory to save extracted content (optional)

    Returns:
        ExtractedDocument
    """
    extractor = DoclingExtractor()
    extracted_doc = extractor.extract_pdf(pdf_path)

    if output_dir:
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        # Save both JSON and Markdown
        pdf_name = Path(pdf_path).stem
        extractor.save_to_json(extracted_doc, output_dir / f"{pdf_name}.json")
        extractor.save_to_markdown(extracted_doc, output_dir / f"{pdf_name}.md")

    return extracted_doc


if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        print("Usage: python -m src.pdf_processor.docling_extractor <pdf_path> [output_dir]")
        sys.exit(1)

    pdf_path = sys.argv[1]
    output_dir = sys.argv[2] if len(sys.argv) > 2 else "output/extracted"

    logging.basicConfig(level=logging.INFO)
    extract_pdf_cli(pdf_path, output_dir)
    print(f"✓ Extraction complete. Output saved to {output_dir}")
