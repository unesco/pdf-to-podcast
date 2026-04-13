"""
VibeVoice audio generation wrapper - Direct library integration
"""

import os
import logging
import time
import torch
from pathlib import Path
from typing import Optional, Union, Dict, List

from src.vibevoice.modular.modeling_vibevoice_inference import VibeVoiceForConditionalGenerationInference
from src.vibevoice.processor.vibevoice_processor import VibeVoiceProcessor

from .models import AudioGenerationConfig, GeneratedAudio


logger = logging.getLogger(__name__)


class VibeVoiceWrapper:
    """Wrapper for VibeVoice audio generation using direct library API"""

    # Language-aware voice mappings
    # Format: language_code -> [list of available voices for that language]
    LANGUAGE_VOICES = {
        "en": ["en-Alice", "en-Frank", "en-Mary", "en-Carter", "en-Maya"],
        "zh": ["zh-Xinran", "zh-Bowen", "zh-Anchen"],
        "fr": [],  # To be added - users should add French voice samples
        "es": [],  # To be added - users should add Spanish voice samples
        "ar": [],  # To be added - users should add Arabic voice samples
        "ru": []   # To be added - users should add Russian voice samples
    }

    # Default voice mappings for backward compatibility
    DEFAULT_VOICES = {
        "Host": "en-Alice",
        "Guest": "en-Frank",
        "Dr. Martinez": "en-Mary",
        "Dr. Johnson": "en-Carter",
        "Speaker 1": "en-Alice",
        "Speaker 2": "en-Frank",
        "Speaker 3": "en-Mary",
        "Speaker 4": "en-Carter",
    }

    def __init__(self, vibevoice_path: Optional[Path] = None):
        """
        Initialize VibeVoice wrapper

        Args:
            vibevoice_path: Path to VibeVoice directory (default: auto-detect)
        """
        if vibevoice_path is None:
            # Auto-detect VibeVoice path (now in src/vibevoice)
            vibevoice_path = Path(__file__).parent.parent / "vibevoice"

        self.vibevoice_path = Path(vibevoice_path)

        if not self.vibevoice_path.exists():
            raise FileNotFoundError(f"VibeVoice not found at {self.vibevoice_path}")

        # Voice samples directory
        self.voices_dir = self.vibevoice_path / "voices"
        if not self.voices_dir.exists():
            raise FileNotFoundError(f"Voices directory not found at {self.voices_dir}")

        # Load available voices
        self.available_voices = self._load_available_voices()

        # Model and processor (lazy loaded)
        self.model = None
        self.processor = None
        self.device = None

        logger.info(f"VibeVoiceWrapper initialized with path: {self.vibevoice_path}")
        logger.info(f"Found {len(self.available_voices)} voice files")

    def _load_available_voices(self) -> Dict[str, Path]:
        """Load available voice files from voices directory"""
        voices = {}
        for wav_file in self.voices_dir.glob("*.wav"):
            # Use filename without extension as key (e.g., "en-Alice")
            name = wav_file.stem
            voices[name] = wav_file
        return voices

    def _get_voice_path(self, speaker_name: str) -> Path:
        """
        Get voice file path for a given speaker name

        Args:
            speaker_name: Name like "Alice", "Frank", or "en-Alice_woman"

        Returns:
            Path to voice WAV file
        """
        # First try exact match
        if speaker_name in self.available_voices:
            return self.available_voices[speaker_name]

        # Try with "en-" prefix
        prefixed = f"en-{speaker_name}"
        if prefixed in self.available_voices:
            return self.available_voices[prefixed]

        # Try partial matching (case insensitive)
        speaker_lower = speaker_name.lower()
        for voice_name, voice_path in self.available_voices.items():
            if speaker_lower in voice_name.lower() or voice_name.lower().startswith(speaker_lower):
                logger.info(f"Matched '{speaker_name}' to voice '{voice_name}'")
                return voice_path

        # Default to first available voice
        default_voice = list(self.available_voices.values())[0]
        logger.warning(f"No voice found for '{speaker_name}', using default: {default_voice.name}")
        return default_voice

    def _get_speaker_voices(
        self,
        speakers: List[str],
        custom_voices: Optional[Dict[str, str]] = None,
        language: str = "en"
    ) -> Dict[str, Path]:
        """
        Map speakers to voice file paths with language-aware selection

        Args:
            speakers: List of speaker names from script
            custom_voices: Custom voice mappings (optional)
            language: Language code (en, fr, zh, es, ar, ru)

        Returns:
            Dictionary mapping speaker names to voice file paths
        """
        voice_paths = {}

        # Get available voices for the language
        lang_voices = self.LANGUAGE_VOICES.get(language, [])

        # If no voices for language, try to detect available voices with language prefix
        if not lang_voices:
            lang_prefix = f"{language}-"
            lang_voices = [v for v in self.available_voices.keys() if v.startswith(lang_prefix)]

            # Fallback to English if no voices found for language
            if not lang_voices:
                logger.warning(
                    f"No voices found for language '{language}'. "
                    f"Using English voices. Add {language}-*.wav files to voices/ directory."
                )
                lang_voices = self.LANGUAGE_VOICES.get("en", ["en-Alice", "en-Frank"])

        for speaker in speakers:
            # Check custom mapping first
            if custom_voices and speaker in custom_voices:
                voice_name = custom_voices[speaker]
                voice_paths[speaker] = self._get_voice_path(voice_name)
            # Check default mapping (for backward compatibility)
            elif speaker in self.DEFAULT_VOICES and language == "en":
                voice_name = self.DEFAULT_VOICES[speaker]
                voice_paths[speaker] = self._get_voice_path(voice_name)
            # Language-aware mapping by index
            else:
                idx = speakers.index(speaker)
                voice_name = lang_voices[idx % len(lang_voices)]
                voice_paths[speaker] = self._get_voice_path(voice_name)

        logger.info(f"Speaker voice mapping ({language}): {', '.join([f'{s}→{v.stem}' for s, v in voice_paths.items()])}")
        return voice_paths

    def _load_model(self, model_path: str):
        """Load VibeVoice model and processor"""
        if self.model is not None:
            logger.info("Model already loaded, reusing")
            return

        logger.info(f"Loading VibeVoice model: {model_path}")

        # Detect device
        if torch.cuda.is_available():
            self.device = "cuda"
            load_dtype = torch.bfloat16
            attn_impl = "flash_attention_2"
        elif torch.backends.mps.is_available():
            self.device = "mps"
            load_dtype = torch.float32  # MPS requires float32
            attn_impl = "sdpa"  # flash_attention_2 not supported on MPS
        else:
            self.device = "cpu"
            load_dtype = torch.float32
            attn_impl = "sdpa"

        logger.info(f"Using device: {self.device}, dtype: {load_dtype}, attention: {attn_impl}")

        # Load processor
        self.processor = VibeVoiceProcessor.from_pretrained(model_path)

        # Load model with device-specific settings
        try:
            if self.device == "mps":
                self.model = VibeVoiceForConditionalGenerationInference.from_pretrained(
                    model_path,
                    torch_dtype=load_dtype,
                    attn_implementation=attn_impl,
                    device_map=None,  # load then move
                )
                self.model.to("mps")
            elif self.device == "cuda":
                self.model = VibeVoiceForConditionalGenerationInference.from_pretrained(
                    model_path,
                    torch_dtype=load_dtype,
                    device_map="cuda",
                    attn_implementation=attn_impl,
                )
            else:  # cpu
                self.model = VibeVoiceForConditionalGenerationInference.from_pretrained(
                    model_path,
                    torch_dtype=load_dtype,
                    device_map="cpu",
                    attn_implementation=attn_impl,
                )
        except Exception as e:
            if attn_impl == 'flash_attention_2':
                logger.warning(f"Failed to load with flash_attention_2, falling back to sdpa: {e}")
                self.model = VibeVoiceForConditionalGenerationInference.from_pretrained(
                    model_path,
                    torch_dtype=load_dtype,
                    device_map=(self.device if self.device in ("cuda", "cpu") else None),
                    attn_implementation='sdpa'
                )
                if self.device == "mps":
                    self.model.to("mps")
            else:
                raise

        # Set model to eval mode
        self.model.eval()

        logger.info("Model loaded successfully")

    def generate_audio(
        self,
        script_path: Union[str, Path],
        output_path: Union[str, Path],
        config: Optional[AudioGenerationConfig] = None,
        test_mode: bool = False,
        max_test_turns: int = 4
    ) -> GeneratedAudio:
        """
        Generate audio from a script file using direct VibeVoice library API

        Args:
            script_path: Path to script .txt file (VibeVoice format: "Speaker N: text")
            output_path: Path for output audio file
            config: AudioGenerationConfig (optional)
            test_mode: If True, only process first max_test_turns dialogue turns
            max_test_turns: Number of dialogue turns to process in test mode

        Returns:
            GeneratedAudio object

        Raises:
            RuntimeError: If audio generation fails
        """
        script_path = Path(script_path)
        output_path = Path(output_path)

        if not script_path.exists():
            raise FileNotFoundError(f"Script not found: {script_path}")

        if config is None:
            config = AudioGenerationConfig()

        # Load model if not already loaded
        self._load_model(config.model_path)

        # Configure diffusion steps (from config)
        self.model.set_ddpm_inference_steps(num_steps=config.ddpm_inference_steps)
        logger.info(f"Using cfg_scale={config.cfg_scale}, ddpm_steps={config.ddpm_inference_steps}")

        # Read and parse script
        with open(script_path, 'r', encoding='utf-8') as f:
            script_content = f.read()

        # Parse script and truncate if test mode
        script_lines = []
        speakers = []
        turn_count = 0

        for line in script_content.strip().split('\n'):
            line = line.strip()
            if not line or ':' not in line:
                continue

            # Check test mode limit
            if test_mode and turn_count >= max_test_turns:
                logger.info(f"Test mode: limiting to first {max_test_turns} dialogue turns")
                break

            speaker = line.split(':', 1)[0].strip()

            # Track unique speakers
            if speaker not in speakers:
                speakers.append(speaker)

            script_lines.append(line)
            turn_count += 1

        # Combine script
        full_script = '\n'.join(script_lines)
        full_script = full_script.replace("'", "'")  # Normalize quotes

        logger.info(f"Processing {len(script_lines)} dialogue turns with {len(speakers)} speakers")

        # Get voice mappings (language-aware)
        speaker_voice_paths = self._get_speaker_voices(speakers, config.speaker_voices, config.language)

        # Prepare voice samples in speaker order
        voice_samples = [str(speaker_voice_paths[speaker]) for speaker in speakers]

        # Prepare inputs
        logger.info("Preparing model inputs...")
        inputs = self.processor(
            text=[full_script],  # Batch processing
            voice_samples=[voice_samples],  # Batch processing
            padding=True,
            return_tensors="pt",
            return_attention_mask=True,
        )

        # Move tensors to device
        target_device = self.device if self.device != "cpu" else "cpu"
        for k, v in inputs.items():
            if torch.is_tensor(v):
                inputs[k] = v.to(target_device)

        # Generate audio
        logger.info("Generating audio...")
        start_time = time.time()

        try:
            outputs = self.model.generate(
                **inputs,
                max_new_tokens=None,
                cfg_scale=config.cfg_scale,
                tokenizer=self.processor.tokenizer,
                generation_config={'do_sample': False},
                verbose=config.verbose,
                is_prefill=not config.disable_prefill,
            )
        except Exception as e:
            logger.error(f"Audio generation failed: {e}")
            raise RuntimeError(f"Audio generation failed: {e}")

        generation_time = time.time() - start_time
        logger.info(f"Generation completed in {generation_time:.2f} seconds")

        # Calculate audio duration
        duration_seconds = None
        if outputs.speech_outputs and outputs.speech_outputs[0] is not None:
            sample_rate = 24000
            audio_samples = outputs.speech_outputs[0].shape[-1] if len(outputs.speech_outputs[0].shape) > 0 else len(outputs.speech_outputs[0])
            duration_seconds = audio_samples / sample_rate
            rtf = generation_time / duration_seconds if duration_seconds > 0 else float('inf')
            logger.info(f"Generated {duration_seconds:.2f}s audio (RTF: {rtf:.2f}x)")

        # Save output
        output_path.parent.mkdir(parents=True, exist_ok=True)

        self.processor.save_audio(
            outputs.speech_outputs[0],  # First batch item
            output_path=str(output_path),
        )

        logger.info(f"Audio saved to {output_path}")

        # Create result object
        generated_audio = GeneratedAudio(
            script_path=script_path,
            audio_path=output_path,
            duration_seconds=duration_seconds,
            num_speakers=len(speakers),
            language=config.language,
            speaker_voices={s: speaker_voice_paths[s].stem for s in speakers},
            model_used=config.model_path,
            metadata={
                "output_format": config.output_format,
                "disable_prefill": config.disable_prefill,
                "test_mode": test_mode,
                "generation_time": generation_time,
            }
        )

        return generated_audio
