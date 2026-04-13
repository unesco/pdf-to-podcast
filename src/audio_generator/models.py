"""
Data models for audio generation
"""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict
from pathlib import Path
from datetime import datetime


class VoiceMapping(BaseModel):
    """Maps speaker names to voice preset names"""
    speaker_name: str
    voice_preset: str  # e.g., "Alice", "Frank", "Jessie"


class AudioGenerationConfig(BaseModel):
    """Configuration for audio generation"""
    model_path: str = "vibevoice/VibeVoice-1.5B"
    language: str = "en"  # Language code (en, fr, zh, es, ar, ru)
    speaker_voices: Dict[str, str] = Field(default_factory=dict)  # speaker_name -> voice_preset
    disable_prefill: bool = False  # Disable voice cloning
    output_format: str = "wav"
    sample_rate: int = 24000

    # Quality parameters (matching VibeVoice defaults)
    cfg_scale: float = 1.3  # Classifier-Free Guidance scale
    ddpm_inference_steps: int = 10  # Diffusion sampling steps
    verbose: bool = False  # Enable debug output during generation


class GeneratedAudio(BaseModel):
    """Represents generated audio output"""
    script_path: Path
    audio_path: Path
    duration_seconds: Optional[float] = None
    num_speakers: int
    language: str = "en"
    speaker_voices: Dict[str, str]
    model_used: str
    metadata: Dict = Field(default_factory=dict)
    generated_at: datetime = Field(default_factory=datetime.now)

    class Config:
        arbitrary_types_allowed = True

    @property
    def output_path(self) -> Path:
        """Alias for audio_path for backwards compatibility"""
        return self.audio_path
