"""
Data models for PDF extraction output
"""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime


class ExtractedSection(BaseModel):
    """Represents a section of extracted content"""
    title: Optional[str] = None
    content: str
    page_number: Optional[int] = None
    section_type: str = "text"  # text, table, figure, etc.


class ExtractedDocument(BaseModel):
    """Represents the complete extracted document"""
    filename: str
    title: Optional[str] = None
    authors: Optional[List[str]] = None
    abstract: Optional[str] = None
    sections: List[ExtractedSection] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)
    extracted_at: datetime = Field(default_factory=datetime.now)

    def to_markdown(self) -> str:
        """Convert extracted document to markdown format"""
        lines = []

        # Title
        if self.title:
            lines.append(f"# {self.title}\n")

        # Authors
        if self.authors:
            lines.append(f"**Authors:** {', '.join(self.authors)}\n")

        # Abstract
        if self.abstract:
            lines.append("## Abstract\n")
            lines.append(f"{self.abstract}\n")

        # Sections
        for section in self.sections:
            if section.title:
                lines.append(f"## {section.title}\n")
            lines.append(f"{section.content}\n")

        return "\n".join(lines)

    def get_full_text(self) -> str:
        """Get all text content concatenated"""
        parts = []

        if self.title:
            parts.append(self.title)

        if self.abstract:
            parts.append(self.abstract)

        for section in self.sections:
            if section.title:
                parts.append(section.title)
            parts.append(section.content)

        return "\n\n".join(parts)
