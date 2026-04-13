# PDF to Podcast AI Generator

> Transform scientific PDFs into engaging podcast-style audio conversations using AI

[![UNESCO Data & AI](https://img.shields.io/badge/UNESCO-Data%20%26%20AI-0077B6?logo=united-nations&logoColor=white)](https://github.com/unesco)
[![Python](https://img.shields.io/badge/Python-3.9+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Tests](https://img.shields.io/badge/Tests-47%2F48%20Passing-brightgreen.svg)](#testing)

> **Based on [VibeVoice](https://github.com/vibe-voice/VibeVoice)** by Microsoft Research — a frontier long conversational Text-to-Speech model. This project wraps VibeVoice in an end-to-end PDF-to-podcast pipeline with multilingual support for UNESCO's 6 official languages.

## 📋 Table of Contents

- [Overview](#overview)
- [Features](#features)
- [Quick Start](#quick-start)
- [Installation](#installation)
- [Usage](#usage)
- [Configuration](#configuration)
- [Testing](#testing)
- [Documentation](#documentation)
- [Contributing](#contributing)

---

## Overview

An end-to-end pipeline that automatically converts PDF documents into professional podcast audio with multiple speakers and natural conversation flow.

### Pipeline

```
PDF Document → Extract Content → Generate Script → Synthesize Audio → Podcast
```

**Phase 1: Extract** • [Docling](https://github.com/DS4SD/docling) extracts structured content from PDFs
**Phase 2: Script** • [Ollama](https://ollama.com/) + [Granite4](https://ollama.com/library/granite4) creates conversational dialogue
**Phase 3: Audio** • [VibeVoice](https://github.com/vibevoice-community/VibeVoice) synthesizes natural multi-speaker audio

### AI Models Used

| Model | Size | Purpose |
|-------|------|---------|
| [Granite Docling](https://huggingface.co/ibm-granite/granite-docling-258M) | 258M | Document understanding |
| [Granite4](https://ollama.com/library/granite4) | 2.1GB | Script generation |
| [VibeVoice-1.5B](https://huggingface.co/vibevoice/VibeVoice-1.5B) | ~3GB | Text-to-speech (recommended) |
| [VibeVoice-7B](https://huggingface.co/vibevoice/VibeVoice-7B) | ~14GB | TTS - higher quality (optional) |

---

## Features

✨ **Core Capabilities**
- 📄 Smart PDF extraction preserving document structure
- 🎯 Audience-tailored scripts (expert, general public, young people, novice)
- 🌍 **Multi-language support** - UNESCO's 6 official languages (English, French, Chinese, Spanish, Arabic, Russian)
- 🎙️ Multi-speaker audio (2-4 speakers) with natural voices
- ⚡ Test mode for quick verification (~3 min vs 10+ min)
- 🎨 Beautiful CLI with progress indicators

⚙️ **Technical Features**
- Phase selection (start from any phase)
- Language-aware script generation and TTS
- Configurable via environment variables
- Comprehensive test suite (47/48 passing)
- Poetry-based dependency management
- Direct VibeVoice library integration

---

## Quick Start

### Prerequisites

- **Python** ≥ 3.9
- **Poetry** (for dependency management)
- **Ollama** (for script generation)
- **GPU** recommended (CUDA/MPS or CPU fallback)

### 1. Install Ollama

```bash
# macOS
brew install ollama

# Linux
curl -fsSL https://ollama.com/install.sh | sh

# Pull Granite4 model
ollama pull granite4:latest
```

### 2. Install Project

```bash
# Clone repository
git clone <your-repo-url>
cd pdf-ai-conversational-summary

# Install dependencies
poetry install

# Configure environment
cp .env.template .env
# Edit .env as needed
```

### 3. Run Pipeline

```bash
# Full pipeline (PDF → Audio)
poetry run python main.py --input input/report_sci.pdf

# Quick test (audio generation only, 4 turns)
poetry run python main.py --script output/scripts/report_sci_podcast.txt --start-from 3 --test-mode

# With specific audience and language
poetry run python main.py --input input/paper.pdf --audience young_people --language fr

# Generate French podcast
poetry run python main.py --input input/report.pdf --language fr --duration 5
```

---

## Installation

### Using Poetry (Recommended)

```bash
# Install Poetry if not already installed
curl -sSL https://install.python-poetry.org | python3 -

# Clone and install
git clone <your-repo-url>
cd pdf-ai-conversational-summary
poetry install
```

### Manual Setup (Alternative)

```bash
# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # or `.venv\Scripts\activate` on Windows

# Install dependencies
pip install -e .
```

### Verify Installation

```bash
# Check all components
poetry run python -c "import docling, ollama, torch; print('✓ All dependencies installed')"

# Run tests
poetry run pytest --tb=short
```

---

## Usage

### Basic Commands

```bash
# Full pipeline: PDF → Script → Audio
poetry run python main.py --input input/document.pdf

# Specify output location
poetry run python main.py --input input/document.pdf --output output/my_podcast.wav

# Custom speakers and duration
poetry run python main.py --input input/document.pdf --speakers 3 --duration 15
```

### Audience-Tailored Generation

Generate scripts optimized for different audiences:

```bash
# For researchers and academics
poetry run python main.py --input input/paper.pdf --audience expert

# For general public
poetry run python main.py --input input/paper.pdf --audience general_public

# For teens and young adults
poetry run python main.py --input input/paper.pdf --audience young_people

# For beginners
poetry run python main.py --input input/paper.pdf --audience novice
```

### Multi-Language Support (UNESCO Official Languages)

Generate podcasts in any of UNESCO's 6 official languages:

```bash
# English (default)
poetry run python main.py --input input/report.pdf --language en

# French
poetry run python main.py --input input/report.pdf --language fr --audience general_public

# Chinese
poetry run python main.py --input input/report.pdf --language zh --speakers 2

# Spanish
poetry run python main.py --input input/report.pdf --language es --duration 15

# Arabic
poetry run python main.py --input input/report.pdf --language ar --audience expert

# Russian
poetry run python main.py --input input/report.pdf --language ru --speakers 3
```

**Language Codes:**
- `en` - English
- `fr` - Français (French)
- `zh` - 中文 (Chinese)
- `es` - Español (Spanish)
- `ar` - العربية (Arabic)
- `ru` - Русский (Russian)

The language setting affects both script generation (Ollama generates dialogue in the target language) and audio synthesis (VibeVoice TTS).

**Voice Support Status:**
- ✅ **English & Chinese**: Native voices included
- ⚠️ **French, Spanish, Arabic, Russian**: Falls back to English voices (add your own voices!)

**📖 Adding Voices**: See [VOICE_GUIDE.md](VOICE_GUIDE.md) for complete instructions on adding multi-language voice samples.

### Phase Selection

Skip earlier phases when you have intermediate outputs:

```bash
# Start from Phase 1: PDF Extraction (default)
poetry run python main.py --input input/report.pdf

# Start from Phase 2: Script Generation (requires extracted JSON)
poetry run python main.py --extracted output/extracted/report.json --start-from 2

# Start from Phase 3: Audio Generation (requires script TXT)
poetry run python main.py --script output/scripts/report_podcast.txt --start-from 3
```

### Test Mode

Quick verification with first 4 dialogue turns (~3 min vs 10+ min):

```bash
# Test audio generation only
poetry run python main.py --script output/scripts/report_sci_podcast.txt --start-from 3 --test-mode

# Full pipeline with test mode
poetry run python main.py --input input/report.pdf --test-mode
```

### Duration Control

The `--duration` parameter controls target podcast length. The system now ensures scripts reach the target duration:

```bash
# 5-minute podcast
poetry run python main.py --input input/report.pdf --duration 5

# 15-minute podcast
poetry run python main.py --input input/report.pdf --duration 15

# 30-minute podcast (requires long source document)
poetry run python main.py --input input/long_report.pdf --duration 30
```

**How it works:**
- System allocates sufficient tokens for LLM generation (duration × 400 × 1.5 buffer)
- Validates generated script meets minimum 80% of target duration
- Warns if source document is too short for target duration
- Adjust `OLLAMA_TOKEN_MULTIPLIER` in `.env` for fine-tuning (higher = longer scripts)

**Note:** Actual duration depends on source document length. For longer podcasts, ensure your PDF has sufficient content.

---

## Configuration

### Environment Variables

Copy `.env.template` to `.env` and customize:

```bash
# === OLLAMA CONFIGURATION ===
OLLAMA_MODEL=granite4:latest
OLLAMA_TEMPERATURE=0.7
# Token multiplier for script length (higher = longer scripts)
OLLAMA_TOKEN_MULTIPLIER=400

# === PODCAST SETTINGS ===
PODCAST_DURATION_MINUTES=10
PODCAST_NUM_SPEAKERS=2
SCRIPT_TARGET_WORDS=1500

# Language for podcast generation (UNESCO official languages)
# Options: en (English), fr (French), zh (Chinese), es (Spanish), ar (Arabic), ru (Russian)
PODCAST_LANGUAGE=en

# === VIBEVOICE CONFIGURATION ===
VIBEVOICE_MODEL=vibevoice/VibeVoice-1.5B
VIBEVOICE_DISABLE_PREFILL=false
VIBEVOICE_CFG_SCALE=1.3
VIBEVOICE_DDPM_STEPS=10

# === OUTPUT SETTINGS ===
OUTPUT_EXTRACTED_DIR=output/extracted
OUTPUT_SCRIPTS_DIR=output/scripts
OUTPUT_AUDIO_DIR=output/audio
```

### Command Line Arguments

```bash
# View all options
poetry run python main.py --help

# Common options
--input PATH          Input PDF file
--output PATH         Output audio file
--speakers N          Number of speakers (2-4, default: 2)
--duration N          Target duration in minutes (default: 10)
--language LANG       Language (en|fr|zh|es|ar|ru, default: en)
--audience TYPE       Audience type (expert|general_public|young_people|novice)
--test-mode          Process only first 4 dialogue turns
--start-from PHASE   Start from phase 1/2/3
```

---

## Testing

### Run Tests

```bash
# All tests
poetry run pytest

# Specific module
poetry run pytest src/pdf_processor/test_docling_extractor.py

# With coverage
poetry run pytest --cov=src --cov-report=html

# Verbose output
poetry run pytest -v
```

### Test Status

| Phase | Tests | Status |
|-------|-------|--------|
| PDF Extraction | 12/12 | ✅ Passing |
| Script Generation | 17/17 | ✅ Passing |
| Audio Synthesis | 11/11 | ✅ Passing |
| Integration | 7/7 | ✅ Passing |
| **Total** | **47/48** | **98% Pass Rate** |

---

## Documentation

### Project Documentation

- 📖 [Updating VibeVoice](wiki/Updating-VibeVoice.md) - Complete update guide with troubleshooting
- 🎙️ [Voice Customization Guide](VOICE_GUIDE.md) - Add multi-language voice samples for TTS
- 📋 [Project Structure](#project-structure) - Directory organization
- 🤖 [CLAUDE.md](CLAUDE.md) - AI assistant context and architecture

### Project Structure

```
pdf-ai-conversational-summary/
├── main.py                     # CLI entry point
├── pyproject.toml              # Poetry configuration
├── .env.template               # Environment template
├── prompts/                    # Audience-specific templates
│   ├── expert.json
│   ├── general_public.json
│   ├── young_people.json
│   └── novice.json
├── src/
│   ├── pdf_processor/          # Phase 1: PDF extraction
│   ├── script_generator/       # Phase 2: Script generation
│   ├── audio_generator/        # Phase 3: Audio synthesis
│   └── vibevoice/              # VibeVoice library (integrated)
├── wiki/                       # Documentation
│   └── Updating-VibeVoice.md
├── input/                      # Input PDFs
└── output/                     # Generated outputs
    ├── extracted/              # Extracted content (JSON)
    ├── scripts/                # Generated scripts (TXT)
    └── audio/                  # Final podcasts (WAV)
```

### External Resources

- [VibeVoice GitHub](https://github.com/vibevoice-community/VibeVoice)
- [Docling Documentation](https://ds4sd.github.io/docling/)
- [Ollama Library](https://ollama.com/library)
- [Granite4 Model Card](https://ollama.com/library/granite4)

---

## Advanced Usage

### Adding Multi-Language Voices

To improve TTS quality for non-English languages, add native voice samples:

```bash
# 1. Prepare voice samples (WAV format, 3-20 seconds)
# Example: fr-Marie_woman.wav (French female voice)

# 2. Place in voices directory
cp your-voice-sample.wav src/vibevoice/voices/

# 3. Follow naming convention: {lang}-{Name}_{gender}.wav
# Examples:
#   fr-Marie_woman.wav    (French)
#   es-Carlos_man.wav     (Spanish)
#   ar-Layla_woman.wav    (Arabic)
#   ru-Dmitri_man.wav     (Russian)

# 4. System auto-detects and uses them
poetry run python main.py --input report.pdf --language fr
```

**📖 Complete Guide**: See [VOICE_GUIDE.md](VOICE_GUIDE.md) for:
- Detailed voice requirements and specifications
- Where to find or create voice samples
- Troubleshooting and quality tips
- Recommended voices for each UNESCO language

#### Automated Voice Extraction from Common Voice

For bulk voice extraction from Mozilla Common Voice dataset:

```bash
# 1. Download Common Voice dataset for each language
# Visit: https://commonvoice.mozilla.org/datasets
# - Select language (e.g., French, Spanish, Russian, Arabic)
# - Download the dataset (usually ~2-10GB per language)
# - Extract to: scripts/resources/cv-corpus-<VERSION>/
#
# Save downloads to: scripts/resources/cv-corpus-*-{lang}.tar.gz

# 2. Extract voices - script auto-handles everything:
poetry run python scripts/extract_voices_from_commonvoice.py

# Or extract specific language:
poetry run python scripts/extract_voices_from_commonvoice.py --lang fr

# Preview before extracting (dry-run):
poetry run python scripts/extract_voices_from_commonvoice.py --lang fr --dry-run -v
```

**What happens automatically:**
- ✅ Detects `.tar.gz` archives (`cv-corpus-*-fr.tar.gz`)
- ✅ Extracts temporarily, selects best voices
- ✅ Converts to 24kHz WAV, validates output
- ✅ Cleans up folders (keeps archives)

**Result:** Voices saved to `src/vibevoice/voices/`:
```
fr-Marie_woman.wav, fr-Sophie_woman.wav, fr-Pierre_man.wav, fr-Laurent_man.wav
es-Sofia_woman.wav, es-Maria_woman.wav, es-Carlos_man.wav, es-Diego_man.wav
... etc.
```

📖 **Full documentation**: [scripts/resources/README.md](scripts/resources/README.md)

### VibeVoice Updates

When new VibeVoice versions are released, update with:

```bash
./scripts/update_vibevoice.sh  # Automated (if created)
```

Or manually - see **[📖 Wiki: Updating VibeVoice](wiki/Updating-VibeVoice.md)** for:
- Step-by-step update process
- Troubleshooting guide
- Rollback procedures
- Alternative approaches

### Individual Phase Execution

```bash
# Phase 1: Extract PDF only
poetry run python main.py --input input/report.pdf --extract-only

# Phase 2: Generate script only
poetry run python main.py --extracted output/extracted/report.json --script-only

# Phase 3: Generate audio only (from script)
poetry run python main.py --script output/scripts/report_podcast.txt --start-from 3
```

### Module-Level Execution

```bash
# Direct module execution (advanced)
poetry run python -m src.pdf_processor.docling_extractor input/report.pdf
poetry run python -m src.script_generator.ollama_generator output/extracted/report.json
poetry run python -m src.audio_generator.vibevoice_wrapper output/scripts/report.txt
```

---

## Known Limitations

- ⚠️ VibeVoice works best with English content (Chinese support experimental)
- ⚠️ Long PDFs may need chunking for LLM processing
- ⚠️ Audio generation requires significant GPU memory (especially 7B model)
- ⚠️ Currently supports single PDF input (batch processing planned)

---

## Contributing

This project follows test-driven development:

1. **Write tests** for new features
2. **Implement** the feature
3. **Run tests** to ensure everything passes
4. **Document** changes in README/wiki

### Development Workflow

```bash
# Install dev dependencies
poetry install --with dev

# Format code
poetry run black src/

# Lint code
poetry run ruff check src/

# Run tests
poetry run pytest -v
```

---

## Migration Guide (v0.1 → v0.2)

Upgrading from v0.1.0 (uv/venv) to v0.2.0 (Poetry)? See breaking changes:

### Key Changes

1. **Poetry replaces uv** - Use `poetry run python` instead of `.venv/bin/python`
2. **VibeVoice location** - Moved from `VibeVoice/` to `src/vibevoice/`
3. **Import paths** - All VibeVoice imports now use `src.vibevoice.*`

### Migration Steps

```bash
# 1. Backup configuration
cp .env .env.backup

# 2. Remove old environment
rm -rf .venv

# 3. Install Poetry
curl -sSL https://install.python-poetry.org | python3 -

# 4. Install dependencies
poetry install

# 5. Restore configuration
cp .env.backup .env

# 6. Test
poetry run python main.py --script output/scripts/test.txt --start-from 3 --test-mode
```

---

## License

- **Main Project**: MIT License (TBD)
- **VibeVoice** (`src/vibevoice/`): MIT License

---

## Credits

- **VibeVoice**: Microsoft Research (community-maintained fork)
- **Granite Docling**: IBM Research
- **Granite4 LLM**: IBM
- **Ollama**: Ollama team for local LLM infrastructure

---

## Support

- 🐛 [Report Issues](../../issues)
- 💬 [Discussions](../../discussions)
- 📖 [Wiki Documentation](wiki/)

---

**Version**: 0.2.0 • **Status**: MVP Complete 🎉