"""
Unit tests for PDF extraction with Docling
"""

import pytest
from pathlib import Path
import json
import tempfile
import shutil

from .docling_extractor import DoclingExtractor, extract_pdf_cli
from .models import ExtractedDocument, ExtractedSection


class TestExtractedSection:
    """Test ExtractedSection model"""

    def test_create_section(self):
        """Test creating a basic section"""
        section = ExtractedSection(
            title="Introduction",
            content="This is the introduction section.",
            page_number=1,
            section_type="text"
        )

        assert section.title == "Introduction"
        assert section.content == "This is the introduction section."
        assert section.page_number == 1
        assert section.section_type == "text"

    def test_section_without_title(self):
        """Test section without title"""
        section = ExtractedSection(
            content="Some content",
            section_type="text"
        )

        assert section.title is None
        assert section.content == "Some content"


class TestExtractedDocument:
    """Test ExtractedDocument model"""

    def test_create_document(self):
        """Test creating a document"""
        sections = [
            ExtractedSection(title="Intro", content="Introduction text"),
            ExtractedSection(title="Methods", content="Methods text")
        ]

        doc = ExtractedDocument(
            filename="test.pdf",
            title="Test Document",
            authors=["Author 1", "Author 2"],
            abstract="This is the abstract",
            sections=sections
        )

        assert doc.filename == "test.pdf"
        assert doc.title == "Test Document"
        assert len(doc.authors) == 2
        assert doc.abstract == "This is the abstract"
        assert len(doc.sections) == 2

    def test_to_markdown(self):
        """Test markdown conversion"""
        sections = [
            ExtractedSection(title="Introduction", content="Intro text"),
        ]

        doc = ExtractedDocument(
            filename="test.pdf",
            title="Test Doc",
            authors=["Author 1"],
            abstract="Abstract text",
            sections=sections
        )

        markdown = doc.to_markdown()

        assert "# Test Doc" in markdown
        assert "**Authors:** Author 1" in markdown
        assert "## Abstract" in markdown
        assert "Abstract text" in markdown
        assert "## Introduction" in markdown
        assert "Intro text" in markdown

    def test_get_full_text(self):
        """Test full text extraction"""
        sections = [
            ExtractedSection(title="Section 1", content="Content 1"),
            ExtractedSection(title="Section 2", content="Content 2")
        ]

        doc = ExtractedDocument(
            filename="test.pdf",
            title="Title",
            abstract="Abstract",
            sections=sections
        )

        full_text = doc.get_full_text()

        assert "Title" in full_text
        assert "Abstract" in full_text
        assert "Section 1" in full_text
        assert "Content 1" in full_text
        assert "Section 2" in full_text
        assert "Content 2" in full_text


class TestDoclingExtractor:
    """Test DoclingExtractor class"""

    def test_extractor_initialization(self):
        """Test that extractor can be initialized"""
        extractor = DoclingExtractor()
        assert extractor is not None
        assert extractor.converter is not None

    def test_extract_pdf_file_not_found(self):
        """Test extraction with non-existent file"""
        extractor = DoclingExtractor()

        with pytest.raises(FileNotFoundError):
            extractor.extract_pdf("nonexistent.pdf")

    @pytest.mark.integration
    def test_extract_real_pdf(self):
        """Test extraction with real PDF file"""
        # This test requires the actual PDF file to exist
        pdf_path = Path("input/report_sci.pdf")

        if not pdf_path.exists():
            pytest.skip("Test PDF not found - skipping integration test")

        extractor = DoclingExtractor()
        result = extractor.extract_pdf(pdf_path)

        assert isinstance(result, ExtractedDocument)
        assert result.filename == "report_sci.pdf"
        assert len(result.sections) > 0
        assert result.metadata is not None

    def test_save_to_json(self):
        """Test saving extracted document to JSON"""
        doc = ExtractedDocument(
            filename="test.pdf",
            title="Test",
            sections=[ExtractedSection(content="Test content")]
        )

        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = Path(tmpdir) / "test.json"
            extractor = DoclingExtractor()
            saved_path = extractor.save_to_json(doc, output_path)

            assert saved_path.exists()

            # Verify JSON content
            with open(saved_path, 'r') as f:
                loaded_data = json.load(f)

            assert loaded_data['filename'] == "test.pdf"
            assert loaded_data['title'] == "Test"
            assert len(loaded_data['sections']) == 1

    def test_save_to_markdown(self):
        """Test saving extracted document to Markdown"""
        doc = ExtractedDocument(
            filename="test.pdf",
            title="Test Document",
            sections=[ExtractedSection(title="Intro", content="Test content")]
        )

        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = Path(tmpdir) / "test.md"
            extractor = DoclingExtractor()
            saved_path = extractor.save_to_markdown(doc, output_path)

            assert saved_path.exists()

            # Verify Markdown content
            with open(saved_path, 'r') as f:
                content = f.read()

            assert "# Test Document" in content
            assert "## Intro" in content
            assert "Test content" in content


@pytest.mark.integration
class TestExtractPDFCLI:
    """Test CLI extraction function"""

    def test_extract_pdf_cli_with_output(self):
        """Test CLI extraction with output directory"""
        pdf_path = Path("input/report_sci.pdf")

        if not pdf_path.exists():
            pytest.skip("Test PDF not found - skipping integration test")

        with tempfile.TemporaryDirectory() as tmpdir:
            result = extract_pdf_cli(str(pdf_path), tmpdir)

            assert isinstance(result, ExtractedDocument)

            # Check that files were created
            json_file = Path(tmpdir) / "report_sci.json"
            md_file = Path(tmpdir) / "report_sci.md"

            assert json_file.exists()
            assert md_file.exists()

    def test_extract_pdf_cli_without_output(self):
        """Test CLI extraction without output directory"""
        pdf_path = Path("input/report_sci.pdf")

        if not pdf_path.exists():
            pytest.skip("Test PDF not found - skipping integration test")

        result = extract_pdf_cli(str(pdf_path), output_dir=None)

        assert isinstance(result, ExtractedDocument)
        assert result.filename == "report_sci.pdf"
