"""
Podcast script generation using Ollama with Granite4
"""

import json
import logging
import os
from pathlib import Path
from typing import Optional, Union, List, Dict, Any
import ollama

from .models import PodcastScript, DialogueTurn
from ..pdf_processor.models import ExtractedDocument


logger = logging.getLogger(__name__)


class OllamaScriptGenerator:
    """Generate podcast scripts using Ollama with Granite4 model"""

    def __init__(
        self,
        model: str = "granite4:latest",
        temperature: float = 0.7,
        language: str = "en",
        audience_template: Optional[str] = None
    ):
        """
        Initialize the script generator

        Args:
            model: Ollama model to use (default: granite4:latest)
            temperature: Sampling temperature (0.0-1.0)
            language: Language code for podcast (en, fr, zh, es, ar, ru)
            audience_template: Name of audience template to use (e.g., 'expert', 'general_public', 'young_people', 'novice')
        """
        self.model = model
        self.temperature = temperature
        self.language = language
        self.client = ollama.Client()
        self.audience_config = self._load_audience_template(audience_template) if audience_template else None
        logger.info(f"OllamaScriptGenerator initialized with model: {model}, language: {language}, audience: {audience_template or 'default'}")

    def _load_audience_template(self, template_name: str) -> Dict[str, Any]:
        """
        Load audience template configuration from JSON file

        Args:
            template_name: Name of the template (without .json extension)

        Returns:
            Dictionary with audience configuration

        Raises:
            FileNotFoundError: If template file doesn't exist
        """
        template_path = Path(__file__).parent.parent.parent / "prompts" / f"{template_name}.json"

        if not template_path.exists():
            raise FileNotFoundError(f"Audience template not found: {template_path}")

        with open(template_path, 'r', encoding='utf-8') as f:
            config = json.load(f)

        logger.info(f"Loaded audience template: {template_name} - {config.get('description', '')}")
        return config

    def _create_prompt(
        self,
        content: str,
        title: str,
        num_speakers: int = 2,
        target_duration_minutes: int = 10
    ) -> str:
        """
        Create a prompt for podcast script generation

        Args:
            content: The document content to convert
            title: Document title
            num_speakers: Number of speakers (1-4)
            target_duration_minutes: Target podcast duration

        Returns:
            Formatted prompt string
        """
        target_words = target_duration_minutes * 150  # ~150 words per minute

        # Language mapping for display
        language_names = {
            "en": "English",
            "fr": "French",
            "zh": "Chinese",
            "es": "Spanish",
            "ar": "Arabic",
            "ru": "Russian"
        }

        # Use audience-specific configuration if available
        if self.audience_config:
            system_prompt = self.audience_config.get("system_prompt", "")
            tone = self.audience_config.get("tone", "conversational and engaging")
            guidelines = self.audience_config.get("guidelines", [])
            speaker_descriptions = self.audience_config.get("speaker_descriptions", {})
            example_phrases = self.audience_config.get("example_phrases", [])
            language_instructions = self.audience_config.get("language_instructions", {})

            # Get language-specific instruction
            lang_instruction = language_instructions.get(self.language, f"Generate all dialogue in {language_names.get(self.language, 'the target language')}")

            # Get speaker descriptions based on num_speakers
            if num_speakers == 2 and len(speaker_descriptions) >= 2:
                host_desc = speaker_descriptions.get("Host", "a conversational host")
                guest_desc = speaker_descriptions.get("Guest", "an expert guest")
                speaker_setup = f"a host ({host_desc}) and a guest ({guest_desc})"
            else:
                speaker_setup = f"{num_speakers} speakers having a conversation"

            # Build guidelines section
            guidelines_text = "\n".join([f"- {g}" for g in guidelines]) if guidelines else ""

            # Build example phrases section
            examples_text = "\n".join([f"  - \"{p}\"" for p in example_phrases[:5]]) if example_phrases else ""

            prompt = f"""{system_prompt}

LANGUAGE REQUIREMENT:
{lang_instruction}

DOCUMENT TITLE: {title}

DOCUMENT CONTENT:
{content[:16000]}

PODCAST SPECIFICATIONS:
- Audience: {self.audience_config.get('description', 'general audience')}
- Tone: {tone}
- Speakers: {speaker_setup}
- Target Length: {target_words} words (~{target_duration_minutes} minutes)

CONTENT GUIDELINES:
{guidelines_text}

EXAMPLE PHRASES TO USE:
{examples_text}

CRITICAL FORMAT REQUIREMENTS FOR TTS AUDIO GENERATION:
- Each line must follow EXACTLY this format: "Speaker N: dialogue text"
- Use "Speaker 1", "Speaker 2", etc. (or give them names like "Host", "Guest")
- Do NOT include stage directions, sound effects, or meta-commentary
- Do NOT include [music], [pause], or any brackets
- Keep each speaking turn concise but natural (1-3 sentences, typically 15-40 words)
- Break very long explanations into multiple turns with back-and-forth exchanges
- Use natural interjections like "Right," "I see," "Interesting!" to maintain flow
- Ensure conversation flow with regular speaker changes
- IMPORTANT: Aim to generate the full {target_words} words to reach the {target_duration_minutes}-minute target

Now, create the podcast script:"""

        else:
            # Default prompt (original behavior)
            speaker_descriptions_default = {
                1: "a single narrator who presents the information in an engaging way",
                2: "a host and an expert guest having a conversation",
                3: "a host and two expert guests discussing the topic",
                4: "a host and three expert guests having a panel discussion"
            }

            lang_name = language_names.get(self.language, "English")

            prompt = f"""You are a professional podcast script writer. Your task is to convert the following document into an engaging, conversational podcast script.

LANGUAGE REQUIREMENT:
Generate all dialogue in {lang_name}. Every speaker's line must be in {lang_name}.

DOCUMENT TITLE: {title}

DOCUMENT CONTENT:
{content[:16000]}

INSTRUCTIONS:
1. Create a {num_speakers}-speaker podcast with {speaker_descriptions_default.get(num_speakers, 'multiple speakers')}.
2. Target approximately {target_words} words (about {target_duration_minutes} minutes of audio).
3. Make it conversational, engaging, and accessible to a general audience.
4. Break down complex concepts into easy-to-understand explanations.
5. Include examples, analogies, and real-world applications when relevant.
6. Use natural dialogue with questions, reactions, and back-and-forth exchanges.
7. Start with an engaging introduction and end with a thoughtful conclusion.

CRITICAL FORMAT REQUIREMENTS FOR TTS AUDIO GENERATION:
- Each line must follow EXACTLY this format: "Speaker N: dialogue text"
- Use "Speaker 1", "Speaker 2", etc. (or give them names like "Host", "Dr. Smith")
- Do NOT include stage directions, sound effects, or meta-commentary
- Do NOT include [music], [pause], or any brackets
- Keep each speaking turn concise but natural (1-3 sentences, typically 15-40 words)
- Break very long explanations into multiple turns with back-and-forth exchanges
- Use natural interjections like "Right," "I see," "Interesting!" to maintain flow
- Ensure conversation flow with regular speaker changes
- IMPORTANT: Aim to generate the full {target_words} words to reach the {target_duration_minutes}-minute target

EXAMPLE FORMAT:
Host: Welcome to Science Insights! Today we're diving into an exciting topic.
Dr. Martinez: Thanks for having me! I'm thrilled to discuss this.
Host: Let's talk about science diplomacy and its role in global cooperation.
Dr. Martinez: It's a fascinating field that bridges science and international relations.
Host: Can you explain what science diplomacy actually means?
Dr. Martinez: Absolutely. It's using scientific collaboration to build bridges between nations, especially during times of political tension.
Host: That sounds incredibly important in today's world.
Dr. Martinez: Yes, it helps countries work together on global challenges like climate change and pandemics.

Now, create the podcast script:"""

        return prompt

    def _split_long_turn(self, speaker: str, text: str, max_words: int = 50) -> List[DialogueTurn]:
        """
        Split a long dialogue turn into shorter chunks for better TTS quality

        Args:
            speaker: Speaker name
            text: Dialogue text
            max_words: Maximum words per turn (default: 50, allows 1-3 sentences)

        Returns:
            List of DialogueTurn objects
        """
        words = text.split()

        # If already short enough, return as-is
        if len(words) <= max_words:
            return [DialogueTurn(speaker=speaker, text=text)]

        turns = []
        sentences = text.replace('!', '.').replace('?', '.').split('.')
        sentences = [s.strip() for s in sentences if s.strip()]

        current_chunk = []
        current_word_count = 0

        for sentence in sentences:
            sentence_words = sentence.split()
            sentence_length = len(sentence_words)

            # If adding this sentence exceeds limit, save current chunk
            if current_word_count > 0 and current_word_count + sentence_length > max_words:
                chunk_text = ' '.join(current_chunk) + '.'
                turns.append(DialogueTurn(speaker=speaker, text=chunk_text))
                current_chunk = sentence_words
                current_word_count = sentence_length
            else:
                current_chunk.extend(sentence_words)
                current_word_count += sentence_length

        # Add remaining chunk
        if current_chunk:
            chunk_text = ' '.join(current_chunk) + '.'
            turns.append(DialogueTurn(speaker=speaker, text=chunk_text))

        return turns

    def _parse_script_response(
        self,
        response: str,
        title: str,
        source_document: str,
        num_speakers: int
    ) -> PodcastScript:
        """
        Parse the LLM response into a PodcastScript object

        Args:
            response: Raw LLM response
            title: Document title
            source_document: Source document name
            num_speakers: Expected number of speakers

        Returns:
            PodcastScript object
        """
        dialogue = []
        lines = response.strip().split('\n')

        for line in lines:
            line = line.strip()
            if not line:
                continue

            # Clean markdown formatting (remove ** and ### prefixes)
            line = line.replace('**', '').replace('###', '').strip()

            # Skip lines that don't follow "Speaker: text" format
            if ':' not in line:
                continue

            # Split on first colon only
            parts = line.split(':', 1)
            if len(parts) != 2:
                continue

            speaker = parts[0].strip()
            text = parts[1].strip()

            # Skip empty or invalid entries
            if not speaker or not text:
                continue

            # Skip meta-commentary or stage directions
            if text.startswith('[') or text.startswith('('):
                continue

            try:
                # Split long turns into shorter chunks for better TTS quality
                # Allow up to 50 words per turn (1-3 sentences) for natural flow
                turns = self._split_long_turn(speaker, text, max_words=50)
                dialogue.extend(turns)
            except Exception as e:
                logger.warning(f"Skipping invalid dialogue turn: {line[:50]}... - {e}")
                continue

        if not dialogue:
            raise ValueError("Failed to parse any valid dialogue from LLM response")

        script = PodcastScript(
            title=title,
            source_document=source_document,
            num_speakers=num_speakers,
            dialogue=dialogue,
            metadata={
                "model": self.model,
                "temperature": self.temperature,
                "language": self.language,
                "raw_response_length": len(response),
                "post_processed": "split_long_turns"
            }
        )

        return script

    def generate_script(
        self,
        extracted_doc: ExtractedDocument,
        num_speakers: int = 2,
        target_duration_minutes: int = 10
    ) -> PodcastScript:
        """
        Generate a podcast script from an extracted document

        Args:
            extracted_doc: ExtractedDocument to convert
            num_speakers: Number of speakers (1-4)
            target_duration_minutes: Target duration in minutes

        Returns:
            PodcastScript object

        Raises:
            ValueError: If script generation fails
        """
        logger.info(f"Generating {num_speakers}-speaker podcast script from {extracted_doc.filename}")

        # Get content (use full text or summary)
        content = extracted_doc.get_full_text()
        title = extracted_doc.title or extracted_doc.filename

        # Create prompt
        prompt = self._create_prompt(content, title, num_speakers, target_duration_minutes)

        # Calculate num_predict with buffer to ensure completion
        # Get token multiplier from environment (default: 400)
        token_multiplier = int(os.getenv("OLLAMA_TOKEN_MULTIPLIER", "400"))
        # Formula: duration_minutes * multiplier * 1.5 buffer
        # This ensures LLM has enough tokens to reach target length
        num_predict_tokens = int(target_duration_minutes * token_multiplier * 1.5)

        # Call Ollama
        logger.info(f"Calling Ollama with model {self.model}, num_predict={num_predict_tokens} tokens...")
        try:
            response = self.client.generate(
                model=self.model,
                prompt=prompt,
                options={
                    "temperature": self.temperature,
                    "num_predict": num_predict_tokens
                }
            )

            response_text = response['response']
            logger.info(f"Received response ({len(response_text)} chars)")

            # Parse response
            script = self._parse_script_response(
                response_text,
                title,
                extracted_doc.filename,
                num_speakers
            )

            # Validate format
            is_valid, error = script.validate_format()
            if not is_valid:
                logger.warning(f"Script validation warning: {error}")

            # Validate duration meets minimum target (80% of requested)
            actual_duration = script.estimate_duration_minutes()
            min_acceptable_duration = target_duration_minutes * 0.8

            logger.info(f"Generated script with {len(script.dialogue)} dialogue turns, "
                       f"{script.get_word_count()} words, "
                       f"~{actual_duration:.1f} min duration (target: {target_duration_minutes} min)")

            if actual_duration < min_acceptable_duration:
                logger.warning(
                    f"Generated script duration ({actual_duration:.1f} min) is significantly "
                    f"shorter than target ({target_duration_minutes} min). "
                    f"Consider: 1) Using longer PDF content, 2) Increasing duration parameter, "
                    f"3) Re-running generation with different temperature."
                )

            return script

        except Exception as e:
            logger.error(f"Failed to generate script: {str(e)}")
            raise

    def save_script(self, script: PodcastScript, output_path: Union[str, Path]) -> Path:
        """
        Save script to text file in VibeVoice format

        Args:
            script: PodcastScript to save
            output_path: Output file path

        Returns:
            Path to saved file
        """
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(script.to_vibevoice_format())

        logger.info(f"Saved script to {output_path}")
        return output_path

    def save_script_json(self, script: PodcastScript, output_path: Union[str, Path]) -> Path:
        """
        Save script to JSON file (for debugging/analysis)

        Args:
            script: PodcastScript to save
            output_path: Output file path

        Returns:
            Path to saved file
        """
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(script.model_dump(), f, indent=2, default=str)

        logger.info(f"Saved script JSON to {output_path}")
        return output_path


def generate_script_cli(
    extracted_json_path: str,
    output_dir: str,
    num_speakers: int = 2,
    duration_minutes: int = 10,
    model: str = "granite4:latest"
) -> PodcastScript:
    """
    CLI interface for script generation

    Args:
        extracted_json_path: Path to extracted document JSON
        output_dir: Directory to save script
        num_speakers: Number of speakers (1-4)
        duration_minutes: Target duration in minutes
        model: Ollama model to use

    Returns:
        PodcastScript
    """
    # Load extracted document
    with open(extracted_json_path, 'r') as f:
        doc_data = json.load(f)

    # Reconstruct ExtractedDocument
    from ..pdf_processor.models import ExtractedDocument
    extracted_doc = ExtractedDocument(**doc_data)

    # Generate script
    generator = OllamaScriptGenerator(model=model)
    script = generator.generate_script(extracted_doc, num_speakers, duration_minutes)

    # Save outputs
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    base_name = Path(extracted_json_path).stem
    generator.save_script(script, output_dir / f"{base_name}_podcast.txt")
    generator.save_script_json(script, output_dir / f"{base_name}_podcast.json")

    return script


if __name__ == "__main__":
    import sys
    import argparse

    parser = argparse.ArgumentParser(description="Generate podcast script from extracted PDF")
    parser.add_argument("extracted_json", help="Path to extracted document JSON")
    parser.add_argument("--output-dir", default="output/scripts", help="Output directory")
    parser.add_argument("--speakers", type=int, default=2, choices=[1, 2, 3, 4],
                       help="Number of speakers")
    parser.add_argument("--duration", type=int, default=10, help="Target duration in minutes")
    parser.add_argument("--model", default="granite4:latest", help="Ollama model to use")

    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO)
    script = generate_script_cli(
        args.extracted_json,
        args.output_dir,
        args.speakers,
        args.duration,
        args.model
    )

    print(f"✓ Script generation complete!")
    print(f"  - Speakers: {len(script.get_speakers())}")
    print(f"  - Dialogue turns: {len(script.dialogue)}")
    print(f"  - Estimated duration: {script.estimate_duration_minutes():.1f} minutes")
    print(f"  - Output: {args.output_dir}")
