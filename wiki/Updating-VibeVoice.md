# Updating VibeVoice Library

This guide explains how to update the VibeVoice TTS library when new versions are released on [GitHub](https://github.com/vibevoice-community/VibeVoice).

## Table of Contents

- [Overview](#overview)
- [When to Update](#when-to-update)
- [Before You Update](#before-you-update)
- [Update Process](#update-process)
- [Troubleshooting](#troubleshooting)
- [Rollback Procedure](#rollback-procedure)
- [Version Tracking](#version-tracking)
- [Alternative Approaches](#alternative-approaches)

---

## Overview

### Current Integration Approach

VibeVoice is **vendored** (copied) into this project at `src/vibevoice/`. This means:

- ✅ **Self-contained**: All code lives in one repository
- ✅ **Simple setup**: No git submodule complexity
- ✅ **Stable**: Updates only when you choose
- ❌ **Manual updates**: Requires manual steps to sync with upstream
- ❌ **Harder to track**: Need to manually track which version you're using

### What's Included

The vendored VibeVoice includes:
- Core library: `src/vibevoice/`
- Voice samples: `src/vibevoice/voices/`
- Configuration files: `src/vibevoice/configs/`
- Processing modules: `src/vibevoice/processor/`, `src/vibevoice/schedule/`

---

## When to Update

### Check for New Versions

1. **Visit the GitHub repository**: https://github.com/vibevoice-community/VibeVoice
2. **Check the commits**: Look at recent commits to see what's changed
3. **Review releases**: Check if there are any tagged releases
4. **Read changelog**: Look for breaking changes or important fixes

### Reasons to Update

✅ **Update if:**
- Bug fixes for issues you're experiencing
- New features you need (e.g., new voice models, improved quality)
- Performance improvements
- Security patches

⚠️ **Be cautious if:**
- Major version changes (potential breaking changes)
- Significant API changes
- Your current version is working perfectly
- You're close to a production deadline

---

## Before You Update

### 1. Check Current Version

First, identify which version you're currently using:

```bash
# Check git log for when VibeVoice was last updated
git log --all -- src/vibevoice/ | head -20

# Look for .vibevoice_version file (if it exists)
cat .vibevoice_version 2>/dev/null || echo "No version file found"
```

### 2. Review What's Changed

```bash
# Clone the latest version to /tmp for inspection
git clone https://github.com/vibevoice-community/VibeVoice.git /tmp/VibeVoice_latest

# Compare with your current version
diff -r src/vibevoice /tmp/VibeVoice_latest/vibevoice --brief | head -20
```

### 3. Backup Your Project

```bash
# Create a full backup (recommended)
cd ..
cp -r pdf-ai-conversationnal-summary pdf-ai-conversationnal-summary.backup
cd pdf-ai-conversationnal-summary

# Or create a git branch
git checkout -b update-vibevoice
```

---

## Update Process

### Step-by-Step Instructions

#### 1. Backup Current VibeVoice

```bash
# Create timestamped backup
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
mv src/vibevoice src/vibevoice.backup_$TIMESTAMP
```

#### 2. Clone Latest Version

```bash
# Clone to temporary location
git clone https://github.com/vibevoice-community/VibeVoice.git /tmp/VibeVoice

# Record the commit hash for tracking
cd /tmp/VibeVoice
VIBEVOICE_COMMIT=$(git rev-parse HEAD)
VIBEVOICE_DATE=$(git log -1 --format=%cd --date=short)
cd -

echo "Updating to VibeVoice commit: $VIBEVOICE_COMMIT ($VIBEVOICE_DATE)"
```

#### 3. Move Package to src/

```bash
# Copy the vibevoice package
mv /tmp/VibeVoice/vibevoice src/vibevoice

# Clean up temporary clone
rm -rf /tmp/VibeVoice
```

#### 4. Fix Import Paths (If Needed)

Your project uses `from src.vibevoice...` instead of `from vibevoice...`:

```bash
# Update imports automatically (macOS/BSD)
find src/vibevoice -type f -name "*.py" -exec sed -i '' 's/^from vibevoice\./from src.vibevoice./g' {} \;

# For Linux, use:
# find src/vibevoice -type f -name "*.py" -exec sed -i 's/^from vibevoice\./from src.vibevoice./g' {} \;
```

#### 5. Update Dependencies

```bash
# Reinstall dependencies
poetry install

# Or if using pip:
# pip install -e .
```

#### 6. Test the Installation

Run comprehensive tests to ensure everything works:

```bash
# Quick test with test mode (4 dialogue turns, ~2 min)
poetry run python main.py --script output/scripts/report_sci_podcast.txt --start-from 3 --test-mode

# Full test with a complete script
poetry run python main.py --script output/scripts/report_sci_podcast.txt --start-from 3

# Run pytest if available
poetry run pytest src/audio_generator/test_vibevoice_wrapper.py -v
```

#### 7. Record Version (Recommended)

```bash
# Create version tracking file
cat > .vibevoice_version <<EOF
commit: $VIBEVOICE_COMMIT
date: $VIBEVOICE_DATE
updated: $(date +%Y-%m-%d)
notes: Updated VibeVoice library
EOF

# Add to git
git add .vibevoice_version
```

#### 8. Clean Up Backup (If Successful)

```bash
# Only do this if tests passed!
rm -rf src/vibevoice.backup_*
```

#### 9. Commit the Update

```bash
git add src/vibevoice
git commit -m "chore: Update VibeVoice to $VIBEVOICE_COMMIT

Updated VibeVoice library from upstream repository.

Commit: $VIBEVOICE_COMMIT
Date: $VIBEVOICE_DATE
Tested: ✓ Audio generation working
"
```

---

## Troubleshooting

### Common Issues

#### Issue 1: Import Errors After Update

**Symptom:**
```
ModuleNotFoundError: No module named 'vibevoice.xxx'
```

**Solution:**
```bash
# Re-run import path fix
find src/vibevoice -type f -name "*.py" -exec sed -i '' 's/^from vibevoice\./from src.vibevoice./g' {} \;

# Reinstall
poetry install
```

#### Issue 2: Audio Quality Degraded

**Symptom:** Generated audio sounds worse than before

**Solution:**
```bash
# Check if quality parameters changed
grep -r "cfg_scale\|ddpm_inference_steps" src/vibevoice/

# Verify your .env settings are still applied
cat .env | grep VIBEVOICE
```

#### Issue 3: New Dependencies Required

**Symptom:**
```
ImportError: cannot import name 'xxx' from 'xxx'
```

**Solution:**
```bash
# Check pyproject.toml for new dependencies
diff src/vibevoice.backup_*/pyproject.toml src/vibevoice/pyproject.toml

# Update your pyproject.toml if needed
# Then:
poetry lock
poetry install
```

#### Issue 4: Tests Fail After Update

**Symptom:** Tests that worked before now fail

**Solution:**
```bash
# Roll back immediately (see Rollback Procedure below)
mv src/vibevoice src/vibevoice.broken
mv src/vibevoice.backup_* src/vibevoice

# Then investigate the issue with the broken version
diff -r src/vibevoice src/vibevoice.broken
```

---

## Rollback Procedure

If the update breaks something, you can easily roll back:

### Quick Rollback

```bash
# 1. Remove broken version
rm -rf src/vibevoice

# 2. Restore from backup (use most recent)
LATEST_BACKUP=$(ls -dt src/vibevoice.backup_* | head -1)
mv $LATEST_BACKUP src/vibevoice

# 3. Reinstall
poetry install

# 4. Verify it works
poetry run python main.py --script output/scripts/report_sci_podcast.txt --start-from 3 --test-mode
```

### Git Branch Rollback

If you created a branch:

```bash
# Discard all changes
git checkout main
git branch -D update-vibevoice
```

---

## Version Tracking

### Manual Version File

Create `.vibevoice_version` to track which version you're using:

```bash
cat > .vibevoice_version <<EOF
commit: <COMMIT_HASH>
date: <COMMIT_DATE>
updated: $(date +%Y-%m-%d)
notes: Any relevant notes
EOF
```

### Check Current Version

```bash
# View version info
cat .vibevoice_version

# Compare with upstream
cd /tmp
git clone https://github.com/vibevoice-community/VibeVoice.git
cd VibeVoice
git log --oneline | head -10
```

### Add to Git

```bash
# Track version file in git
git add .vibevoice_version
git commit -m "docs: Add VibeVoice version tracking"
```

---

## Alternative Approaches

### Option 1: Git Subtree (Advanced)

Convert to git subtree for easier upstream tracking:

```bash
# Initial setup (one-time)
git subtree add --prefix=src/vibevoice https://github.com/vibevoice-community/VibeVoice.git main --squash

# Future updates
git subtree pull --prefix=src/vibevoice https://github.com/vibevoice-community/VibeVoice.git main --squash
```

**Pros:**
- ✅ Easy to update with one command
- ✅ Tracks upstream history
- ✅ Can push changes back upstream

**Cons:**
- ❌ More complex git history
- ❌ Harder to understand for contributors
- ❌ Still need to fix import paths after each update

### Option 2: Git Submodule

Use git submodule for direct upstream linking:

```bash
# Remove vendored version
rm -rf src/vibevoice

# Add as submodule
git submodule add https://github.com/vibevoice-community/VibeVoice.git vendor/VibeVoice

# Symlink to src/
ln -s ../vendor/VibeVoice/vibevoice src/vibevoice

# Update submodule
git submodule update --remote
```

**Pros:**
- ✅ Direct link to upstream
- ✅ Clear version tracking

**Cons:**
- ❌ More complex for contributors
- ❌ Requires everyone to run `git submodule update`
- ❌ Still need import path fixes

### Option 3: Automated Update Script

Create `scripts/update_vibevoice.sh`:

```bash
#!/bin/bash
# Automates the entire update process
# Usage: ./scripts/update_vibevoice.sh

set -e  # Exit on error

echo "🔄 Starting VibeVoice update..."

# Backup
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
mv src/vibevoice src/vibevoice.backup_$TIMESTAMP

# Clone
git clone https://github.com/vibevoice-community/VibeVoice.git /tmp/VibeVoice
cd /tmp/VibeVoice
COMMIT=$(git rev-parse HEAD)
DATE=$(git log -1 --format=%cd --date=short)
cd -

# Move
mv /tmp/VibeVoice/vibevoice src/vibevoice

# Fix imports
find src/vibevoice -type f -name "*.py" -exec sed -i '' 's/^from vibevoice\./from src.vibevoice./g' {} \;

# Install
poetry install

# Test
echo "🧪 Testing installation..."
poetry run python main.py --script output/scripts/report_sci_podcast.txt --start-from 3 --test-mode

# Version tracking
cat > .vibevoice_version <<EOF
commit: $COMMIT
date: $DATE
updated: $(date +%Y-%m-%d)
EOF

echo "✅ Update complete! Commit: $COMMIT"
echo "   Backup saved at: src/vibevoice.backup_$TIMESTAMP"
```

**Usage:**
```bash
chmod +x scripts/update_vibevoice.sh
./scripts/update_vibevoice.sh
```

---

## Best Practices

### Before Updating
1. ✅ Always create a backup
2. ✅ Review upstream changes
3. ✅ Test in a separate branch
4. ✅ Check for breaking changes in commit messages

### During Update
1. ✅ Run comprehensive tests
2. ✅ Verify audio quality hasn't degraded
3. ✅ Check all features still work
4. ✅ Record version information

### After Update
1. ✅ Update documentation if APIs changed
2. ✅ Commit with clear message
3. ✅ Keep backup for a few days
4. ✅ Monitor for any issues in production use

---

## Getting Help

### If Update Fails
1. Check [Troubleshooting](#troubleshooting) section
2. Roll back using [Rollback Procedure](#rollback-procedure)
3. Open an issue on VibeVoice GitHub: https://github.com/vibevoice-community/VibeVoice/issues
4. Check project discussions for similar issues

### Resources
- **VibeVoice GitHub**: https://github.com/vibevoice-community/VibeVoice
- **VibeVoice HuggingFace**: https://huggingface.co/vibevoice
- **Project README**: [../README.md](../README.md)
- **CLAUDE.md Guide**: [../CLAUDE.md](../CLAUDE.md)

---

**Last Updated**: 2025-10-05
**Maintainer**: Project Contributors
