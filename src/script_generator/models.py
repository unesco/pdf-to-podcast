"""
Data models for podcast script generation
"""

from pydantic import BaseModel, Field, field_validator
from typing import List, Optional
from datetime import datetime
import re


class DialogueTurn(BaseModel):
    """Represents a single dialogue turn in the podcast"""
    speaker: str
    text: str

    @field_validator('speaker')
    @classmethod
    def validate_speaker_format(cls, v: str) -> str:
        """Ensure speaker name follows the pattern 'Speaker N' or a name"""
        if not v or not v.strip():
            raise ValueError("Speaker name cannot be empty")
        return v.strip()

    @field_validator('text')
    @classmethod
    def validate_text(cls, v: str) -> str:
        """Ensure dialogue text is not empty"""
        if not v or not v.strip():
            raise ValueError("Dialogue text cannot be empty")
        return v.strip()

    def to_script_line(self) -> str:
        """Convert to VibeVoice script format: 'Speaker: text'"""
        return f"{self.speaker}: {self.text}"


class PodcastScript(BaseModel):
    """Represents a complete podcast script"""
    title: str
    source_document: str
    num_speakers: int = Field(ge=1, le=4)
    dialogue: List[DialogueTurn] = Field(default_factory=list)
    metadata: dict = Field(default_factory=dict)
    generated_at: datetime = Field(default_factory=datetime.now)

    @field_validator('num_speakers')
    @classmethod
    def validate_num_speakers(cls, v: int) -> int:
        """Validate number of speakers (VibeVoice supports 1-4)"""
        if v < 1 or v > 4:
            raise ValueError("Number of speakers must be between 1 and 4")
        return v

    def to_vibevoice_format(self) -> str:
        """
        Convert script to VibeVoice format

        VibeVoice requires numbered speakers (Speaker 1, Speaker 2, etc.)
        This method maps named speakers to numbered format.

        Returns:
            String in format:
            Speaker 1: dialogue
            Speaker 2: dialogue
            ...
        """
        # Create speaker mapping (name -> number)
        unique_speakers = self.get_speakers()
        speaker_mapping = {name: f"Speaker {i+1}" for i, name in enumerate(unique_speakers)}

        lines = []
        for turn in self.dialogue:
            numbered_speaker = speaker_mapping.get(turn.speaker, turn.speaker)
            lines.append(f"{numbered_speaker}: {turn.text}")
        return '\n'.join(lines)

    def get_speakers(self) -> List[str]:
        """Get unique list of speakers in order of appearance"""
        speakers = []
        for turn in self.dialogue:
            if turn.speaker not in speakers:
                speakers.append(turn.speaker)
        return speakers

    def validate_format(self) -> tuple[bool, Optional[str]]:
        """
        Validate that the script follows VibeVoice requirements

        Returns:
            Tuple of (is_valid, error_message)
        """
        if not self.dialogue:
            return False, "Script has no dialogue"

        # Check number of unique speakers
        unique_speakers = self.get_speakers()
        if len(unique_speakers) != self.num_speakers:
            return False, f"Expected {self.num_speakers} speakers, found {len(unique_speakers)}"

        # Check that all speakers are used
        if len(unique_speakers) < 1 or len(unique_speakers) > 4:
            return False, f"VibeVoice supports 1-4 speakers, found {len(unique_speakers)}"

        # Check each dialogue turn
        for i, turn in enumerate(self.dialogue):
            if not turn.speaker or not turn.text:
                return False, f"Dialogue turn {i} is missing speaker or text"

        return True, None

    def get_word_count(self) -> int:
        """Get approximate word count of the script"""
        total_words = 0
        for turn in self.dialogue:
            total_words += len(turn.text.split())
        return total_words

    def estimate_duration_minutes(self, words_per_minute: int = 150) -> float:
        """Estimate podcast duration based on word count"""
        return self.get_word_count() / words_per_minute
