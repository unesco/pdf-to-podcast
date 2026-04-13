# Common Voice Dataset Resources

This directory contains Mozilla Common Voice datasets used for extracting voice samples.

## Quick Start

### 1. Download Datasets

Visit **https://commonvoice.mozilla.org/datasets** and download language datasets:

- **French (Français)** - for `fr` voices
- **Spanish (Español)** - for `es` voices
- **Russian (Русский)** - for `ru` voices
- **Arabic (العربية)** - for `ar` voices

> English and Chinese voices are already included with the library.

### 2. Save Archives Here

Place downloaded `.tar.gz` files directly in this `scripts/resources/` directory:

```bash
scripts/resources/
├── cv-corpus-22.0-delta-2025-06-20-ar.tar.gz    # Arabic
├── cv-corpus-22.0-delta-2025-06-20-es.tar.gz    # Spanish
├── cv-corpus-22.0-delta-2025-06-20-fr.tar.gz    # French
├── cv-corpus-22.0-delta-2025-06-20-ru.tar.gz    # Russian
└── README.md                                     # This file
```

**Note**: The version number (e.g., `22.0-delta-2025-06-20`) may vary. The script auto-detects any version.

### 3. Extract Voices

The extraction script **automatically**:
- ✅ Detects language-suffixed archives (`*-{lang}.tar.gz`)
- ✅ Extracts them temporarily
- ✅ Converts voices to VibeVoice format (24kHz WAV)
- ✅ Cleans up extracted folders
- ✅ Keeps archives for future use

```bash
# Extract all available languages
poetry run python scripts/extract_voices_from_commonvoice.py

# Extract specific language
poetry run python scripts/extract_voices_from_commonvoice.py --lang fr

# Preview without extracting (dry-run)
poetry run python scripts/extract_voices_from_commonvoice.py --lang fr --dry-run -v
```

## How It Works

### Dataset Structure (Before Extraction)

Each Common Voice download contains:
```
cv-corpus-22.0-delta-2025-06-20-fr/    # French dataset (after extraction)
├── clips/                              # Audio files (*.mp3)
│   ├── common_voice_fr_12345.mp3
│   ├── common_voice_fr_12346.mp3
│   └── ...
├── validated.tsv                       # Metadata (speakers, quality, etc.)
├── other.tsv
└── ...
```

### Voice Selection Criteria

The script filters and ranks candidates by:
- **Quality**: `up_votes >= 2` (validated recordings)
- **Duration**: 3-10 seconds (ideal: 4-8 seconds)
- **Age**: Prefers 20s-40s age groups
- **Diversity**: Different speakers, accents, ages
- **Score**: Combines quality + duration + diversity

### Output Format

Extracted voices are saved to `src/vibevoice/voices/`:
```
src/vibevoice/voices/
├── fr-Marie_woman.wav       # French female voice 1
├── fr-Sophie_woman.wav      # French female voice 2
├── fr-Pierre_man.wav        # French male voice 1
├── fr-Laurent_man.wav       # French male voice 2
├── es-Sofia_woman.wav       # Spanish female voice 1
├── ...
└── voices_extraction_log.json
```

**Specifications**:
- Format: WAV
- Sample rate: 24000 Hz
- Bit depth: 16-bit PCM
- Channels: Mono (1)
- Naming: `{lang}-{Name}_{gender}.wav`

## Advanced Usage

### Custom Voice Count

Extract more or fewer voices per gender:
```bash
# 3 female + 3 male per language
poetry run python scripts/extract_voices_from_commonvoice.py --lang fr --count 3

# 1 female + 1 male per language
poetry run python scripts/extract_voices_from_commonvoice.py --lang fr --count 1
```

### Already Extracted Folders

If you've manually extracted archives, the script detects them:
```bash
scripts/resources/
├── cv-corpus-22.0-delta-2025-06-20-fr/    # Already extracted
└── cv-corpus-22.0-delta-2025-06-20-es.tar.gz

# Script uses fr/ directly, extracts es.tar.gz temporarily
poetry run python scripts/extract_voices_from_commonvoice.py
```

### Multiple Versions

The script auto-detects the latest version:
```bash
scripts/resources/
├── cv-corpus-22.0-delta-2025-06-20-fr.tar.gz
└── cv-corpus-23.0-delta-2025-10-15-fr.tar.gz    # Newer version

# Uses version 23.0 (latest)
poetry run python scripts/extract_voices_from_commonvoice.py --lang fr
```

## Cleanup Behavior

### What Gets Cleaned

- ✅ **Extracted folders**: Removed after voice extraction
  - Pattern: `cv-corpus-*-{lang}/`
  - Only if extracted by the script (not manual extractions)

### What Stays

- ✅ **Archives**: `.tar.gz` files kept for future re-extraction
- ✅ **Extracted voices**: `src/vibevoice/voices/*.wav` files
- ✅ **Extraction log**: `src/vibevoice/voices/voices_extraction_log.json`

### Gitignore

Everything in this directory is automatically ignored by git:
```gitignore
scripts/resources/*.tar.gz           # Archives
scripts/resources/cv-corpus-*/       # Extracted folders
scripts/resources/cv-corpus-*-*/     # Language-suffixed folders
```

## Troubleshooting

### Archive Not Found

**Error**: `Dataset not found for language: fr`

**Solution**:
1. Download French dataset from https://commonvoice.mozilla.org/datasets
2. Save as: `scripts/resources/cv-corpus-*-fr.tar.gz`
3. Filename must end with `-fr.tar.gz` (language suffix)

### Extraction Fails

**Error**: `Failed to extract cv-corpus-...-fr.tar.gz`

**Solutions**:
- Check disk space (datasets are 2-10GB each)
- Verify archive is not corrupted (re-download if needed)
- Manually extract and place in `scripts/resources/cv-corpus-*-fr/`

### No Voices Found

**Error**: `No validated samples found for language 'fr'`

**Causes**:
- Archive may be for wrong language
- `validated.tsv` is empty or corrupted
- Quality filters too strict (rare)

**Solution**:
```bash
# Check what's in the dataset
poetry run python scripts/extract_voices_from_commonvoice.py --lang fr --dry-run -v
```

### Wrong Voice Count

**Issue**: Got 3 voices but expected 4 (2 female + 2 male)

**Cause**: Insufficient high-quality samples for one gender

**Solution**:
- Normal for smaller datasets
- Use `--count 1` for guaranteed success
- Or manually add more voice samples

## Dataset Licenses

Common Voice datasets are released under **CC0 (Public Domain)**.

You can:
- ✅ Use for commercial purposes
- ✅ Modify and distribute
- ✅ No attribution required (though appreciated)

See: https://commonvoice.mozilla.org/en/datasets

## Updating Datasets

### New Version Available

When Mozilla releases a new Common Voice version:

1. **Download new version**: `cv-corpus-23.0-...-fr.tar.gz`
2. **Place alongside old**: Both versions can coexist
3. **Script uses latest**: Auto-detects highest version number
4. **Remove old version**: Delete old `.tar.gz` when ready

### Re-extract Voices

To regenerate voices with new dataset:
```bash
# Remove old voices
rm src/vibevoice/voices/fr-*.wav

# Extract from new dataset
poetry run python scripts/extract_voices_from_commonvoice.py --lang fr
```

## Storage Management

### Disk Space

- **Archives**: ~2-10GB per language (compressed)
- **Extracted**: ~5-15GB per language (temporary, auto-cleaned)
- **Voices**: ~1-5MB per language (4 voices × 200-500KB each)

### Keep or Delete Archives

**Keep archives if**:
- You might need different voice selections later
- You want to extract more voices (change `--count`)
- Disk space is not an issue

**Delete archives if**:
- Voices are extracted and working
- You need disk space
- You can re-download if needed

```bash
# After successful extraction, you can remove archives
rm scripts/resources/*.tar.gz

# Re-download later if needed from Common Voice website
```

## Support

For issues:
1. Check this README troubleshooting section
2. Run with `--dry-run -v` for diagnostic info
3. Verify dataset structure matches documentation
4. Open issue at project repository
