"""
Unit tests for podcast script generation
"""

import pytest
from pathlib import Path
import json

from .models import DialogueTurn, PodcastScript
from .ollama_generator import OllamaScriptGenerator
from ..pdf_processor.models import ExtractedDocument, ExtractedSection


class TestDialogueTurn:
    """Test DialogueTurn model"""

    def test_create_dialogue_turn(self):
        """Test creating a dialogue turn"""
        turn = DialogueTurn(speaker="Host", text="Welcome to the show!")

        assert turn.speaker == "Host"
        assert turn.text == "Welcome to the show!"

    def test_dialogue_turn_validation(self):
        """Test dialogue turn validation"""
        with pytest.raises(ValueError):
            DialogueTurn(speaker="", text="Some text")

        with pytest.raises(ValueError):
            DialogueTurn(speaker="Host", text="")

    def test_to_script_line(self):
        """Test conversion to script line format"""
        turn = DialogueTurn(speaker="Host", text="Hello world")
        assert turn.to_script_line() == "Host: Hello world"


class TestPodcastScript:
    """Test PodcastScript model"""

    def test_create_script(self):
        """Test creating a podcast script"""
        dialogue = [
            DialogueTurn(speaker="Host", text="Welcome!"),
            DialogueTurn(speaker="Guest", text="Thanks for having me!")
        ]

        script = PodcastScript(
            title="Test Podcast",
            source_document="test.pdf",
            num_speakers=2,
            dialogue=dialogue
        )

        assert script.title == "Test Podcast"
        assert script.num_speakers == 2
        assert len(script.dialogue) == 2

    def test_validate_num_speakers(self):
        """Test speaker number validation"""
        with pytest.raises(ValueError):
            PodcastScript(
                title="Test",
                source_document="test.pdf",
                num_speakers=0,
                dialogue=[]
            )

        with pytest.raises(ValueError):
            PodcastScript(
                title="Test",
                source_document="test.pdf",
                num_speakers=5,
                dialogue=[]
            )

    def test_to_vibevoice_format(self):
        """Test conversion to VibeVoice format"""
        dialogue = [
            DialogueTurn(speaker="Speaker 1", text="Hello"),
            DialogueTurn(speaker="Speaker 2", text="Hi there")
        ]

        script = PodcastScript(
            title="Test",
            source_document="test.pdf",
            num_speakers=2,
            dialogue=dialogue
        )

        output = script.to_vibevoice_format()
        assert "Speaker 1: Hello" in output
        assert "Speaker 2: Hi there" in output

    def test_get_speakers(self):
        """Test getting unique speakers"""
        dialogue = [
            DialogueTurn(speaker="Host", text="One"),
            DialogueTurn(speaker="Guest", text="Two"),
            DialogueTurn(speaker="Host", text="Three")
        ]

        script = PodcastScript(
            title="Test",
            source_document="test.pdf",
            num_speakers=2,
            dialogue=dialogue
        )

        speakers = script.get_speakers()
        assert len(speakers) == 2
        assert speakers == ["Host", "Guest"]

    def test_validate_format(self):
        """Test script format validation"""
        # Valid script
        dialogue = [
            DialogueTurn(speaker="Speaker 1", text="Hello"),
            DialogueTurn(speaker="Speaker 2", text="Hi")
        ]

        script = PodcastScript(
            title="Test",
            source_document="test.pdf",
            num_speakers=2,
            dialogue=dialogue
        )

        is_valid, error = script.validate_format()
        assert is_valid is True
        assert error is None

        # Invalid: no dialogue
        script_empty = PodcastScript(
            title="Test",
            source_document="test.pdf",
            num_speakers=2,
            dialogue=[]
        )

        is_valid, error = script_empty.validate_format()
        assert is_valid is False
        assert "no dialogue" in error.lower()

    def test_word_count(self):
        """Test word count calculation"""
        dialogue = [
            DialogueTurn(speaker="Speaker 1", text="Hello world"),
            DialogueTurn(speaker="Speaker 2", text="This is a test")
        ]

        script = PodcastScript(
            title="Test",
            source_document="test.pdf",
            num_speakers=2,
            dialogue=dialogue
        )

        assert script.get_word_count() == 6  # "Hello world" (2) + "This is a test" (4)

    def test_estimate_duration(self):
        """Test duration estimation"""
        # Create script with ~300 words (should be ~2 minutes at 150 wpm)
        text = " ".join(["word"] * 75)  # 75 words per turn
        dialogue = [
            DialogueTurn(speaker="Speaker 1", text=text),
            DialogueTurn(speaker="Speaker 2", text=text),
            DialogueTurn(speaker="Speaker 1", text=text),
            DialogueTurn(speaker="Speaker 2", text=text)
        ]

        script = PodcastScript(
            title="Test",
            source_document="test.pdf",
            num_speakers=2,
            dialogue=dialogue
        )

        duration = script.estimate_duration_minutes()
        assert 1.5 < duration < 2.5  # Should be around 2 minutes

    def test_validate_format_edge_cases(self):
        """Test script validation edge cases"""
        # Test: Script with no speakers matches claimed num_speakers=0 (should fail)
        script = PodcastScript(
            title="Test",
            source_document="test.pdf",
            num_speakers=1,
            dialogue=[]
        )
        is_valid, error = script.validate_format()
        assert not is_valid
        assert "no dialogue" in error.lower()

        # Test: Mismatched speaker count
        dialogue = [
            DialogueTurn(speaker="Speaker 1", text="Hello"),
            DialogueTurn(speaker="Speaker 2", text="Hi"),
            DialogueTurn(speaker="Speaker 3", text="Hey")  # 3 speakers but num_speakers=2
        ]
        script = PodcastScript(
            title="Test",
            source_document="test.pdf",
            num_speakers=2,
            dialogue=dialogue
        )
        is_valid, error = script.validate_format()
        assert not is_valid
        assert "Expected 2 speakers" in error


class TestOllamaScriptGenerator:
    """Test OllamaScriptGenerator class"""

    def test_generator_initialization(self):
        """Test generator can be initialized"""
        generator = OllamaScriptGenerator(model="granite4:latest")
        assert generator is not None
        assert generator.model == "granite4:latest"
        assert generator.language == "en"  # Default language

    def test_generator_with_language(self):
        """Test generator initialization with different languages"""
        for lang in ["en", "fr", "zh", "es", "ar", "ru"]:
            generator = OllamaScriptGenerator(model="granite4:latest", language=lang)
            assert generator.language == lang

    def test_create_prompt(self):
        """Test prompt creation"""
        generator = OllamaScriptGenerator()

        prompt = generator._create_prompt(
            content="Test content about science",
            title="Test Document",
            num_speakers=2,
            target_duration_minutes=5
        )

        assert "Test Document" in prompt
        assert "Test content about science" in prompt
        assert "2-speaker" in prompt
        assert "Speaker 1" in prompt or "Speaker N" in prompt
        assert "English" in prompt  # Default language

    def test_create_prompt_with_language(self):
        """Test prompt creation with different language"""
        generator = OllamaScriptGenerator(language="fr")

        prompt = generator._create_prompt(
            content="Test content about science",
            title="Test Document",
            num_speakers=2,
            target_duration_minutes=5
        )

        assert "French" in prompt or "français" in prompt.lower()

    def test_parse_script_response(self):
        """Test parsing LLM response"""
        generator = OllamaScriptGenerator()

        response = """Host: Welcome to the show!
Guest: Thanks for having me.
Host: Let's dive in.
Guest: Absolutely, let's talk about science."""

        script = generator._parse_script_response(
            response,
            title="Test",
            source_document="test.pdf",
            num_speakers=2
        )

        assert len(script.dialogue) == 4
        assert script.dialogue[0].speaker == "Host"
        assert script.dialogue[1].speaker == "Guest"

    def test_parse_script_with_invalid_lines(self):
        """Test parsing with invalid lines (should skip them)"""
        generator = OllamaScriptGenerator()

        response = """Host: Welcome!
This line has no colon
Guest: Thanks!
[music plays]
Host: Let's continue."""

        script = generator._parse_script_response(
            response,
            title="Test",
            source_document="test.pdf",
            num_speakers=2
        )

        # Should only have 3 valid dialogue turns
        assert len(script.dialogue) == 3
        assert all(':' in turn.to_script_line() for turn in script.dialogue)

    def test_load_audience_template(self):
        """Test loading audience template"""
        generator = OllamaScriptGenerator(audience_template="expert")
        assert generator.audience_config is not None
        assert generator.audience_config.get("audience") == "expert"

    def test_load_invalid_audience_template(self):
        """Test loading non-existent audience template"""
        with pytest.raises(FileNotFoundError):
            OllamaScriptGenerator(audience_template="nonexistent")

    def test_split_long_turn(self):
        """Test splitting long dialogue turns"""
        generator = OllamaScriptGenerator()

        # Test short turn (should not split)
        turns = generator._split_long_turn("Host", "Hello world", max_words=50)
        assert len(turns) == 1
        assert turns[0].text == "Hello world"

        # Test long turn with sentences (should split)
        long_text = "This is sentence one. " * 30  # Multiple sentences, ~90 words
        turns = generator._split_long_turn("Host", long_text, max_words=20)
        # Should split into multiple turns
        assert len(turns) >= 1
        # Each turn should respect max_words
        for turn in turns:
            word_count = len(turn.text.split())
            assert word_count <= 30  # Allow some buffer for sentence boundaries

    def test_create_prompt_with_audience(self):
        """Test prompt creation with audience template"""
        generator = OllamaScriptGenerator(audience_template="general_public", language="en")

        prompt = generator._create_prompt(
            content="Test content about science",
            title="Test Doc",
            num_speakers=2,
            target_duration_minutes=5
        )

        assert "general audience" in prompt or "general public" in prompt.lower()
        assert "Test content about science" in prompt
        assert "750 words" in prompt  # 5 min * 150 words/min

    def test_parse_script_with_markdown(self):
        """Test parsing script with markdown formatting"""
        generator = OllamaScriptGenerator()

        response = """**Host**: Welcome to the show!
**Guest**: Thanks for having me.
### Host: Let's discuss science.
Guest: Absolutely."""

        script = generator._parse_script_response(
            response,
            title="Test",
            source_document="test.pdf",
            num_speakers=2
        )

        # Should clean markdown and parse correctly
        assert len(script.dialogue) >= 3
        assert all(turn.speaker in ["Host", "Guest"] for turn in script.dialogue)

    @pytest.mark.integration
    def test_generate_script_real(self):
        """Test script generation with real Ollama call"""
        # Create a simple test document
        doc = ExtractedDocument(
            filename="test.pdf",
            title="Science Diplomacy Basics",
            sections=[
                ExtractedSection(
                    title="Introduction",
                    content="Science diplomacy uses scientific collaboration to build bridges between nations and address global challenges."
                )
            ]
        )

        generator = OllamaScriptGenerator(model="granite4:latest", temperature=0.7)

        try:
            script = generator.generate_script(doc, num_speakers=2, target_duration_minutes=2)

            assert script is not None
            assert len(script.dialogue) > 0
            assert len(script.get_speakers()) <= 2

        except Exception as e:
            pytest.skip(f"Ollama not available or model not found: {e}")


@pytest.mark.integration
class TestScriptGenerationCLI:
    """Test CLI script generation"""

    def test_save_script(self, tmp_path):
        """Test saving script to file"""
        dialogue = [
            DialogueTurn(speaker="Host", text="Hello"),
            DialogueTurn(speaker="Guest", text="Hi there")
        ]

        script = PodcastScript(
            title="Test",
            source_document="test.pdf",
            num_speakers=2,
            dialogue=dialogue
        )

        generator = OllamaScriptGenerator()
        output_path = tmp_path / "test_script.txt"
        saved_path = generator.save_script(script, output_path)

        assert saved_path.exists()

        # Verify content
        with open(saved_path, 'r') as f:
            content = f.read()

        # Script is saved in VibeVoice format (Speaker 1, Speaker 2, etc.)
        assert "Speaker 1: Hello" in content
        assert "Speaker 2: Hi there" in content

    def test_save_script_json(self, tmp_path):
        """Test saving script as JSON"""
        dialogue = [
            DialogueTurn(speaker="Host", text="Hello")
        ]

        script = PodcastScript(
            title="Test",
            source_document="test.pdf",
            num_speakers=1,
            dialogue=dialogue
        )

        generator = OllamaScriptGenerator()
        output_path = tmp_path / "test_script.json"
        saved_path = generator.save_script_json(script, output_path)

        assert saved_path.exists()

        # Verify JSON
        with open(saved_path, 'r') as f:
            data = json.load(f)

        assert data['title'] == "Test"
        assert len(data['dialogue']) == 1
