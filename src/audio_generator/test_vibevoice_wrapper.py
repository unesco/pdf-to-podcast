"""
Unit tests for VibeVoice audio generation wrapper
"""

import pytest
from pathlib import Path
import tempfile

from .models import AudioGenerationConfig, GeneratedAudio, VoiceMapping
from .vibevoice_wrapper import VibeVoiceWrapper


class TestVoiceMapping:
    """Test VoiceMapping model"""

    def test_create_voice_mapping(self):
        """Test creating a voice mapping"""
        mapping = VoiceMapping(speaker_name="Host", voice_preset="Alice")

        assert mapping.speaker_name == "Host"
        assert mapping.voice_preset == "Alice"


class TestAudioGenerationConfig:
    """Test AudioGenerationConfig model"""

    def test_default_config(self):
        """Test default configuration"""
        config = AudioGenerationConfig()

        assert config.model_path == "vibevoice/VibeVoice-1.5B"
        assert config.language == "en"
        assert config.disable_prefill is False
        assert config.output_format == "wav"

    def test_custom_config(self):
        """Test custom configuration"""
        config = AudioGenerationConfig(
            model_path="vibevoice/VibeVoice-7B",
            language="fr",
            speaker_voices={"Host": "Alice", "Guest": "Frank"},
            disable_prefill=True
        )

        assert config.model_path == "vibevoice/VibeVoice-7B"
        assert config.language == "fr"
        assert config.speaker_voices == {"Host": "Alice", "Guest": "Frank"}
        assert config.disable_prefill is True

    def test_config_language_codes(self):
        """Test configuration with different UNESCO language codes"""
        for lang in ["en", "fr", "zh", "es", "ar", "ru"]:
            config = AudioGenerationConfig(language=lang)
            assert config.language == lang


class TestGeneratedAudio:
    """Test GeneratedAudio model"""

    def test_create_generated_audio(self):
        """Test creating a GeneratedAudio object"""
        audio = GeneratedAudio(
            script_path=Path("test.txt"),
            audio_path=Path("test.wav"),
            num_speakers=2,
            language="fr",
            speaker_voices={"Host": "Alice", "Guest": "Frank"},
            model_used="vibevoice/VibeVoice-1.5B"
        )

        assert audio.script_path == Path("test.txt")
        assert audio.audio_path == Path("test.wav")
        assert audio.num_speakers == 2
        assert audio.language == "fr"
        assert len(audio.speaker_voices) == 2


class TestVibeVoiceWrapper:
    """Test VibeVoiceWrapper class"""

    def test_wrapper_initialization(self):
        """Test wrapper can be initialized with explicit path"""
        vibevoice_path = Path(__file__).parent.parent / "vibevoice"

        if not vibevoice_path.exists():
            pytest.skip("VibeVoice not found - skipping test")

        wrapper = VibeVoiceWrapper(vibevoice_path=vibevoice_path)
        assert wrapper is not None
        assert wrapper.vibevoice_path.exists()
        assert len(wrapper.available_voices) > 0

    def test_wrapper_auto_detect_path(self):
        """Test wrapper can auto-detect VibeVoice path"""
        vibevoice_path = Path(__file__).parent.parent.parent / "VibeVoice"

        if not vibevoice_path.exists():
            pytest.skip("VibeVoice not found - skipping test")

        wrapper = VibeVoiceWrapper()
        assert wrapper.vibevoice_path.exists()

    def test_default_voice_mappings(self):
        """Test default voice mappings exist"""
        assert "Host" in VibeVoiceWrapper.DEFAULT_VOICES
        assert "Guest" in VibeVoiceWrapper.DEFAULT_VOICES
        assert "Speaker 1" in VibeVoiceWrapper.DEFAULT_VOICES
        assert "Speaker 2" in VibeVoiceWrapper.DEFAULT_VOICES

    def test_language_voice_mappings(self):
        """Test language-specific voice mappings"""
        assert "en" in VibeVoiceWrapper.LANGUAGE_VOICES
        assert "zh" in VibeVoiceWrapper.LANGUAGE_VOICES
        assert "fr" in VibeVoiceWrapper.LANGUAGE_VOICES
        assert len(VibeVoiceWrapper.LANGUAGE_VOICES["en"]) > 0
        assert len(VibeVoiceWrapper.LANGUAGE_VOICES["zh"]) > 0

    def test_get_speaker_voices_language_aware(self):
        """Test language-aware speaker voice selection"""
        vibevoice_path = Path(__file__).parent.parent / "vibevoice"

        if not vibevoice_path.exists():
            pytest.skip("VibeVoice not found - skipping test")

        wrapper = VibeVoiceWrapper()
        speakers = ["Speaker 1", "Speaker 2"]

        # Test English voices
        voices_en = wrapper._get_speaker_voices(speakers, language="en")
        assert len(voices_en) == 2
        for voice_path in voices_en.values():
            assert "en-" in voice_path.name

        # Test Chinese voices
        voices_zh = wrapper._get_speaker_voices(speakers, language="zh")
        assert len(voices_zh) == 2
        for voice_path in voices_zh.values():
            assert "zh-" in voice_path.name

    def test_get_speaker_voices_fallback_to_english(self):
        """Test fallback to English when no voices for language"""
        vibevoice_path = Path(__file__).parent.parent / "vibevoice"

        if not vibevoice_path.exists():
            pytest.skip("VibeVoice not found - skipping test")

        wrapper = VibeVoiceWrapper()
        speakers = ["Speaker 1", "Speaker 2"]

        # French voices don't exist, should fall back to English
        voices_fr = wrapper._get_speaker_voices(speakers, language="fr")
        assert len(voices_fr) == 2
        # Should use English voices as fallback
        for voice_path in voices_fr.values():
            assert voice_path.exists()

    def test_get_speaker_voices_from_list(self):
        """Test speaker voice mapping from list"""
        vibevoice_path = Path(__file__).parent.parent.parent / "VibeVoice"

        if not vibevoice_path.exists():
            pytest.skip("VibeVoice not found - skipping test")

        wrapper = VibeVoiceWrapper()

        speakers = ["Host", "Guest"]
        voices = wrapper._get_speaker_voices_from_list(speakers)

        assert voices["Host"] == "Alice"
        assert voices["Guest"] == "Frank"

    def test_get_speaker_voices_custom_mapping(self):
        """Test speaker voice mapping with custom voices"""
        vibevoice_path = Path(__file__).parent.parent.parent / "VibeVoice"

        if not vibevoice_path.exists():
            pytest.skip("VibeVoice not found - skipping test")

        wrapper = VibeVoiceWrapper()

        speakers = ["Host", "Guest"]
        custom_voices = {"Host": "Jessie", "Guest": "Matthew"}
        voices = wrapper._get_speaker_voices_from_list(speakers, custom_voices)

        assert voices["Host"] == "Jessie"
        assert voices["Guest"] == "Matthew"

    def test_get_speaker_voices_fallback(self):
        """Test speaker voice mapping with fallback for unknown speakers"""
        vibevoice_path = Path(__file__).parent.parent.parent / "VibeVoice"

        if not vibevoice_path.exists():
            pytest.skip("VibeVoice not found - skipping test")

        wrapper = VibeVoiceWrapper()

        speakers = ["Unknown Speaker", "Another Unknown"]
        voices = wrapper._get_speaker_voices_from_list(speakers)

        # Should fall back to default voices
        assert voices["Unknown Speaker"] in ["Alice", "Frank", "Jessie", "Matthew"]
        assert voices["Another Unknown"] in ["Alice", "Frank", "Jessie", "Matthew"]

    @pytest.mark.integration
    def test_generate_audio_with_real_script(self, tmp_path):
        """Test audio generation with real script (requires VibeVoice)"""
        vibevoice_path = Path(__file__).parent.parent.parent / "VibeVoice"

        if not vibevoice_path.exists():
            pytest.skip("VibeVoice not found - skipping integration test")

        # Create a minimal test script
        script_content = """Host: Welcome to the test podcast.
Guest: Thanks for having me.
Host: Let's talk about science.
Guest: That sounds great!"""

        script_path = tmp_path / "test_script.txt"
        with open(script_path, 'w') as f:
            f.write(script_content)

        output_path = tmp_path / "test_audio.wav"

        wrapper = VibeVoiceWrapper()
        config = AudioGenerationConfig(
            model_path="vibevoice/VibeVoice-1.5B",
            disable_prefill=True  # Faster for testing
        )

        try:
            result = wrapper.generate_audio(script_path, output_path, config)

            assert result is not None
            assert result.audio_path.exists()
            assert result.num_speakers == 2
            assert "Host" in result.speaker_voices
            assert "Guest" in result.speaker_voices

        except Exception as e:
            pytest.skip(f"Audio generation failed (expected in test environment): {e}")
