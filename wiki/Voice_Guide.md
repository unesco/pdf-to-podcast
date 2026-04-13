# 🎙️ Voice Customization Guide

This guide explains how to add custom voice samples for different languages to improve TTS quality for UNESCO's official languages.

## 📋 Current Voice Status

### ✅ Available Voices

**English (en)**
- `en-Alice_woman.wav` - Female voice
- `en-Frank_man.wav` - Male voice
- `en-Mary_woman_bgm.wav` - Female voice with background music support
- `en-Carter_man.wav` - Male voice
- `en-Maya_woman.wav` - Female voice

**Chinese (zh)**
- `zh-Xinran_woman.wav` - Female voice
- `zh-Bowen_man.wav` - Male voice
- `zh-Anchen_man_bgm.wav` - Male voice with background music support

**Other (in)**
- `in-Samuel_man.wav` - Male voice (Hindi/Indian)

### ❌ Missing Voices

The following UNESCO languages need voice samples:
- **French (fr)** - No voices available
- **Spanish (es)** - No voices available
- **Arabic (ar)** - No voices available
- **Russian (ru)** - No voices available

## 🎯 How to Add Voice Samples

### Step 1: Prepare Voice Sample

**Requirements:**
- **Format**: WAV audio file
- **Sample Rate**: 16kHz or 24kHz recommended
- **Duration**: 3-20 seconds of clear speech
- **Quality**: High-quality recording, no background noise
- **Content**: Natural conversational speech in the target language
- **Speaker**: Native speaker with clear pronunciation

### Step 2: Naming Convention

Follow this naming pattern:
```
{language_code}-{Name}_{gender}.wav
```

**Examples:**
```bash
fr-Marie_woman.wav       # French female voice
fr-Pierre_man.wav        # French male voice
es-Sofia_woman.wav       # Spanish female voice
es-Carlos_man.wav        # Spanish male voice
ar-Layla_woman.wav       # Arabic female voice
ar-Omar_man.wav          # Arabic male voice
ru-Natasha_woman.wav     # Russian female voice
ru-Dmitri_man.wav        # Russian male voice
```

**Optional suffix:**
- `_bgm.wav` - If the sample has background music (for podcast with music)

### Step 3: Add to Voices Directory

1. Place your voice file in:
   ```bash
   src/vibevoice/voices/
   ```

2. The system will automatically detect and use it based on language code

### Step 4: Update Language Mapping (Optional)

If you want to explicitly list your voices, edit `src/audio_generator/vibevoice_wrapper.py`:

```python
LANGUAGE_VOICES = {
    "en": ["en-Alice", "en-Frank", "en-Mary", "en-Carter", "en-Maya"],
    "zh": ["zh-Xinran", "zh-Bowen", "zh-Anchen"],
    "fr": ["fr-Marie", "fr-Pierre"],  # Add your French voices
    "es": ["es-Sofia", "es-Carlos"],  # Add your Spanish voices
    "ar": ["ar-Layla", "ar-Omar"],    # Add your Arabic voices
    "ru": ["ru-Natasha", "ru-Dmitri"] # Add your Russian voices
}
```

## 🔍 Where to Find Voice Samples

### Option 1: Record Your Own
- Use a native speaker
- Record 5-10 seconds of natural conversation
- Use high-quality microphone
- Export as WAV (16kHz or 24kHz)

### Option 2: Public TTS Datasets
- **Common Voice** (Mozilla): https://commonvoice.mozilla.org/
- **LibriVox**: https://librivox.org/ (public domain audiobooks)
- **VoxCeleb**: http://www.robots.ox.ac.uk/~vgg/data/voxceleb/
- **M-AILABS Speech Dataset**: https://www.caito.de/2019/01/the-m-ailabs-speech-dataset/

### Option 3: TTS Services
Generate samples using:
- **Google Cloud TTS**: Multiple languages, high quality
- **Amazon Polly**: Wide language support
- **Microsoft Azure TTS**: Neural voices in many languages
- **ElevenLabs**: High-quality voice cloning

**Important**: Ensure you have rights to use any voice samples!

## 🎨 Recommended Voices per Language

### French (fr)
- **Female**: Soft, clear Parisian French
- **Male**: Professional, neutral French accent
- Minimum: 2 voices (1 male, 1 female)

### Spanish (es)
- **Female**: Neutral Latin American or Castilian Spanish
- **Male**: Clear, professional Spanish
- Minimum: 2 voices (1 male, 1 female)

### Arabic (ar)
- **Female**: Modern Standard Arabic (MSA)
- **Male**: Clear MSA pronunciation
- Minimum: 2 voices (1 male, 1 female)
- Note: Consider regional variations if needed

### Russian (ru)
- **Female**: Standard Moscow Russian
- **Male**: Professional Russian pronunciation
- Minimum: 2 voices (1 male, 1 female)

## 🧪 Testing Your Voices

After adding voices, test them:

```bash
# Test French voices
poetry run python main.py --input input/test.pdf --language fr --speakers 2 --test-mode

# Test Spanish voices
poetry run python main.py --input input/test.pdf --language es --speakers 2 --test-mode

# Check which voices are being used (check logs)
poetry run python main.py --input input/test.pdf --language fr --speakers 2 2>&1 | grep "Speaker voice mapping"
```

## 📊 Voice Quality Tips

### Best Practices
1. **Clarity**: Choose samples with clear articulation
2. **Consistency**: Use similar recording quality across all voices
3. **Natural**: Avoid overly synthetic or robotic samples
4. **Duration**: 3-10 seconds is optimal (not too short, not too long)
5. **Diversity**: Include both male and female voices

### Audio Specifications
```
Format:        WAV
Sample Rate:   16000 Hz or 24000 Hz
Bit Depth:     16-bit PCM
Channels:      Mono (1 channel)
Duration:      3-20 seconds
```

## 🔧 Troubleshooting

### Issue: "No voices found for language 'fr'"

**Solution**: Add at least one voice file with `fr-` prefix to `src/vibevoice/voices/`

### Issue: Voice sounds wrong for the language

**Problem**: System falls back to English voices when no language-specific voices are found

**Solution**:
1. Check voice file naming follows `{lang}-{Name}_{gender}.wav`
2. Ensure file is in correct directory
3. Restart the generation process

### Issue: Poor quality audio output

**Possible Causes**:
- Low-quality voice sample (noisy, low bitrate)
- Mismatch between sample content and target language
- Incompatible audio format

**Solution**:
- Use high-quality recordings
- Ensure voice sample is in the same language as the script
- Convert to proper WAV format (16kHz, 16-bit, mono)

## 📝 Example Workflow

### Adding French Voices

1. **Record or obtain 2-4 French voice samples**
   ```bash
   fr-Marie_woman.wav    # 5 seconds of French speech
   fr-Pierre_man.wav     # 5 seconds of French speech
   ```

2. **Place in voices directory**
   ```bash
   cp fr-Marie_woman.wav src/vibevoice/voices/
   cp fr-Pierre_man.wav src/vibevoice/voices/
   ```

3. **Verify detection**
   ```bash
   ls src/vibevoice/voices/fr-*
   # Should show:
   # src/vibevoice/voices/fr-Marie_woman.wav
   # src/vibevoice/voices/fr-Pierre_man.wav
   ```

4. **Test**
   ```bash
   poetry run python main.py \
       --input input/report.pdf \
       --language fr \
       --speakers 2 \
       --test-mode
   ```

5. **Check logs for confirmation**
   ```
   INFO - Speaker voice mapping (fr): Speaker 1→fr-Marie_woman, Speaker 2→fr-Pierre_man
   ```

## 🌍 Community Contributions

Have high-quality voice samples for UNESCO languages? Consider contributing!

1. Ensure you have rights to share the voices
2. Follow the naming convention
3. Test with the system
4. Submit via pull request with:
   - Voice files
   - Source/origin information
   - License/usage rights

## 📚 Additional Resources

- **VibeVoice Documentation**: https://github.com/vibevoice-community/VibeVoice
- **Voice Sample Guidelines**: See VibeVoice repo for technical specs
- **Audio Processing**: Use `ffmpeg` or `sox` for format conversion

---

**Need help?** Check the main [README.md](README.md) or open an issue.
