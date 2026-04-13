#!/usr/bin/env python3
"""
Extract voice samples from Mozilla Common Voice dataset
Converts to VibeVoice-compatible WAV format (24kHz, 16-bit, mono)

Usage:
    python scripts/extract_voices_from_commonvoice.py
    python scripts/extract_voices_from_commonvoice.py --lang es
    python scripts/extract_voices_from_commonvoice.py --dry-run
"""

import argparse
import json
import logging
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import pandas as pd
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn
from rich.table import Table

# Rich console for beautiful output
console = Console()
logger = logging.getLogger(__name__)

# Voice naming by language (culturally appropriate names)
VOICE_NAMES = {
    'es': {'female': ['Sofia', 'Maria'], 'male': ['Carlos', 'Diego']},
    'fr': {'female': ['Marie', 'Sophie'], 'male': ['Pierre', 'Laurent']},
    'ru': {'female': ['Natasha', 'Olga'], 'male': ['Dmitri', 'Ivan']},
    'ar': {'female': ['Layla', 'Amira'], 'male': ['Omar', 'Hassan']},
    'en': {'female': ['Alice', 'Emma'], 'male': ['James', 'Oliver']}  # For testing
}

# Target audio specifications (VibeVoice compatible)
TARGET_SAMPLE_RATE = 24000  # Hz
TARGET_BIT_DEPTH = 16
TARGET_CHANNELS = 1  # Mono

# Quality filters
MIN_DURATION = 3.0  # seconds
MAX_DURATION = 10.0  # seconds
IDEAL_MIN_DURATION = 4.0
IDEAL_MAX_DURATION = 8.0
MIN_QUALITY_VOTES = 2


class VoiceExtractor:
    """Extract and convert voice samples from Common Voice dataset"""

    def __init__(self, cv_root: Path, output_dir: Path, voices_per_gender: int = 2):
        self.cv_root = Path(cv_root)
        self.output_dir = Path(output_dir)
        self.voices_per_gender = voices_per_gender
        self.extraction_log = {}

        # Verify ffmpeg is available
        if not self._check_ffmpeg():
            raise RuntimeError("ffmpeg not found. Please install ffmpeg first.")

    def _check_ffmpeg(self) -> bool:
        """Check if ffmpeg is installed"""
        try:
            subprocess.run(['ffmpeg', '-version'],
                          capture_output=True, check=True)
            return True
        except (subprocess.CalledProcessError, FileNotFoundError):
            return False

    def _find_dataset_path(self, lang: str, resources_dir: Path) -> Optional[Tuple[Path, bool]]:
        """
        Find dataset path for language, checking archives and extracted folders

        Returns:
            Tuple of (dataset_path, needs_cleanup) or None if not found
            - dataset_path: Path to the dataset directory
            - needs_cleanup: True if folder was extracted and should be deleted after
        """
        # Pattern 1: Language-suffixed archive (cv-corpus-*-{lang}.tar.gz)
        archives = list(resources_dir.glob(f'cv-corpus-*-{lang}.tar.*'))
        if archives:
            archive = archives[0]
            console.print(f"[cyan]Found archive: {archive.name}[/cyan]")

            # Extract to temporary location
            extracted_dir = self._extract_archive(archive, resources_dir, lang)
            if extracted_dir:
                return extracted_dir, True  # Needs cleanup

        # Pattern 2: Already extracted language-suffixed folder (cv-corpus-*-{lang}/)
        lang_dirs = list(resources_dir.glob(f'cv-corpus-*-{lang}'))
        if lang_dirs:
            console.print(f"[cyan]Found extracted folder: {lang_dirs[0].name}[/cyan]")
            return lang_dirs[0], False  # No cleanup needed

        # Pattern 3: Legacy structure (cv-corpus-*/{lang}/)
        legacy_dirs = list(resources_dir.glob(f'cv-corpus-*/{lang}'))
        if legacy_dirs:
            console.print(f"[cyan]Found legacy structure: {legacy_dirs[0].parent.name}/{lang}/[/cyan]")
            return legacy_dirs[0], False  # No cleanup needed

        return None

    def _extract_archive(self, archive_path: Path, extract_to: Path, lang: str) -> Optional[Path]:
        """Extract tar archive and return the extracted directory path for the language"""
        try:
            console.print(f"[yellow]Extracting {archive_path.name}...[/yellow]")

            with tarfile.open(archive_path, 'r:*') as tar:
                # Get the root directory name from archive
                members = tar.getmembers()
                if not members:
                    console.print(f"[red]✗[/red] Empty archive: {archive_path}")
                    return None

                root_dir = members[0].name.split('/')[0]
                extracted_root = extract_to / root_dir

                # Extract
                tar.extractall(path=extract_to)
                console.print(f"[green]✓[/green] Extracted to: {root_dir}/")

                # Check if it's a legacy structure (has lang subfolder)
                lang_subdir = extracted_root / lang
                if lang_subdir.exists() and (lang_subdir / 'validated.tsv').exists():
                    console.print(f"[cyan]Using language subfolder: {lang}/[/cyan]")
                    return lang_subdir

                # Otherwise assume flat structure
                if (extracted_root / 'validated.tsv').exists():
                    return extracted_root

                console.print(f"[red]✗[/red] No validated.tsv found in extracted archive")
                return None

        except Exception as e:
            console.print(f"[red]✗[/red] Failed to extract {archive_path}: {e}")
            return None

    def _cleanup_dataset(self, dataset_path: Path):
        """Remove extracted dataset directory (removes root, not just language subfolder)"""
        try:
            if dataset_path.exists() and dataset_path.is_dir():
                # If this is a language subfolder (legacy structure), remove the parent
                if dataset_path.parent.name.startswith('cv-corpus-'):
                    cleanup_path = dataset_path.parent
                else:
                    cleanup_path = dataset_path

                console.print(f"[yellow]Cleaning up: {cleanup_path.name}/[/yellow]")
                shutil.rmtree(cleanup_path)
                console.print(f"[green]✓[/green] Removed temporary folder")
        except Exception as e:
            console.print(f"[yellow]⚠[/yellow] Could not remove {dataset_path}: {e}")

    def get_audio_duration(self, audio_path: Path) -> Optional[float]:
        """Get audio duration in seconds using ffprobe"""
        try:
            result = subprocess.run([
                'ffprobe', '-v', 'error',
                '-show_entries', 'format=duration',
                '-of', 'default=noprint_wrappers=1:nokey=1',
                str(audio_path)
            ], capture_output=True, text=True, check=True)

            duration = float(result.stdout.strip())
            return duration
        except (subprocess.CalledProcessError, ValueError) as e:
            logger.warning(f"Failed to get duration for {audio_path}: {e}")
            return None

    def filter_candidates(self, df: pd.DataFrame, gender: str, lang: str) -> pd.DataFrame:
        """Filter voice candidates by quality criteria"""

        # Filter by gender
        gender_filter = (df['gender'] == gender)
        candidates = df[gender_filter].copy()

        logger.info(f"Found {len(candidates)} {gender} samples for {lang}")

        # Filter by quality (up_votes)
        if 'up_votes' in candidates.columns:
            candidates = candidates[candidates['up_votes'] >= MIN_QUALITY_VOTES]
            logger.info(f"After quality filter: {len(candidates)} samples")

        # Filter by age preference (20s-40s preferred)
        preferred_ages = ['twenties', 'thirties', 'fourties']
        if 'age' in candidates.columns:
            age_mask = candidates['age'].isin(preferred_ages) | candidates['age'].isna()
            candidates = candidates[age_mask]
            logger.info(f"After age filter: {len(candidates)} samples")

        return candidates

    def check_duration(self, audio_path: Path) -> bool:
        """Check if audio duration is within acceptable range"""
        duration = self.get_audio_duration(audio_path)
        if duration is None:
            return False
        return MIN_DURATION <= duration <= MAX_DURATION

    def score_candidate(self, row: pd.Series, audio_path: Path) -> float:
        """Score a candidate based on multiple criteria (higher is better)"""
        score = 0.0

        # Duration score (prefer 4-8 seconds)
        duration = self.get_audio_duration(audio_path)
        if duration:
            if IDEAL_MIN_DURATION <= duration <= IDEAL_MAX_DURATION:
                score += 10.0
            elif MIN_DURATION <= duration <= MAX_DURATION:
                score += 5.0

        # Quality score (up_votes)
        if 'up_votes' in row.index and pd.notna(row['up_votes']):
            score += min(row['up_votes'] * 2, 10.0)

        # Age preference score
        if 'age' in row.index and row['age'] in ['twenties', 'thirties']:
            score += 5.0
        elif 'age' in row.index and row['age'] == 'fourties':
            score += 3.0

        # Has accent info (diversity)
        if 'accents' in row.index and pd.notna(row['accents']) and row['accents'].strip():
            score += 3.0

        return score

    def select_best_voices(self, candidates: pd.DataFrame, lang_dir: Path,
                          count: int) -> List[Dict]:
        """Select top N voices ensuring diversity"""

        selected = []
        clips_dir = lang_dir / 'clips'

        # Score all candidates
        scored_candidates = []
        for idx, row in candidates.iterrows():
            audio_path = clips_dir / row['path']

            if not audio_path.exists():
                continue

            if not self.check_duration(audio_path):
                continue

            score = self.score_candidate(row, audio_path)
            scored_candidates.append({
                'row': row,
                'score': score,
                'audio_path': audio_path,
                'client_id': row.get('client_id', '')
            })

        # Sort by score (descending)
        scored_candidates.sort(key=lambda x: x['score'], reverse=True)

        # Select top candidates ensuring speaker diversity
        used_client_ids = set()
        for candidate in scored_candidates:
            if len(selected) >= count:
                break

            # Ensure different speakers
            client_id = candidate['client_id']
            if client_id and client_id in used_client_ids:
                continue

            selected.append(candidate)
            if client_id:
                used_client_ids.add(client_id)

        return selected

    def convert_to_wav(self, input_path: Path, output_path: Path) -> bool:
        """Convert MP3 to WAV with target specifications"""
        try:
            # FFmpeg command for conversion
            cmd = [
                'ffmpeg', '-i', str(input_path),
                '-ar', str(TARGET_SAMPLE_RATE),  # Sample rate
                '-ac', str(TARGET_CHANNELS),      # Mono
                '-sample_fmt', 's16',             # 16-bit
                '-y',                              # Overwrite
                str(output_path)
            ]

            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            return True

        except subprocess.CalledProcessError as e:
            logger.error(f"Conversion failed for {input_path}: {e.stderr}")
            return False

    def validate_wav(self, wav_path: Path) -> bool:
        """Validate generated WAV file meets specifications"""
        try:
            # Get audio info with ffprobe
            result = subprocess.run([
                'ffprobe', '-v', 'error',
                '-show_entries', 'stream=codec_name,sample_rate,channels',
                '-of', 'json',
                str(wav_path)
            ], capture_output=True, text=True, check=True)

            info = json.loads(result.stdout)
            stream = info['streams'][0]

            # Validate specs
            if int(stream['sample_rate']) != TARGET_SAMPLE_RATE:
                logger.error(f"Invalid sample rate: {stream['sample_rate']}")
                return False

            if int(stream['channels']) != TARGET_CHANNELS:
                logger.error(f"Invalid channels: {stream['channels']}")
                return False

            return True

        except Exception as e:
            logger.error(f"Validation failed for {wav_path}: {e}")
            return False

    def extract_language_voices(self, lang: str, dry_run: bool = False) -> Dict[str, Path]:
        """Extract voices for one language"""

        console.print(f"\n[bold blue]Processing language: {lang.upper()}[/bold blue]")

        # Find dataset (archives, extracted folders, or legacy structure)
        resources_dir = self.cv_root.parent if self.cv_root.name.startswith('cv-corpus') else self.cv_root
        dataset_result = self._find_dataset_path(lang, resources_dir)

        if not dataset_result:
            console.print(f"[red]✗[/red] Dataset not found for language: {lang}")
            console.print(f"[yellow]Please download Common Voice dataset for '{lang}' from:[/yellow]")
            console.print(f"[cyan]https://commonvoice.mozilla.org/datasets[/cyan]")
            console.print(f"[yellow]Save as:[/yellow] scripts/resources/cv-corpus-*-{lang}.tar.gz")
            return {}

        lang_dir, needs_cleanup = dataset_result

        # Read metadata
        tsv_path = lang_dir / 'validated.tsv'
        if not tsv_path.exists():
            console.print(f"[red]✗[/red] Metadata not found: {tsv_path}")
            if needs_cleanup:
                self._cleanup_dataset(lang_dir)
            return {}

        try:
            df = pd.read_csv(tsv_path, sep='\t')
            console.print(f"[green]✓[/green] Loaded {len(df)} validated samples")
        except Exception as e:
            console.print(f"[red]✗[/red] Failed to read metadata: {e}")
            if needs_cleanup:
                self._cleanup_dataset(lang_dir)
            return {}

        extracted_files = {}

        try:
            # Check if gender data is available
            has_gender_data = 'gender' in df.columns and df['gender'].notna().any()

            if has_gender_data:
                # Extract female voices
                console.print(f"\n[cyan]Selecting female voices...[/cyan]")
                female_candidates = self.filter_candidates(df, 'female_feminine', lang)
                female_voices = self.select_best_voices(
                    female_candidates, lang_dir, self.voices_per_gender
                )

                # Extract male voices
                console.print(f"[cyan]Selecting male voices...[/cyan]")
                male_candidates = self.filter_candidates(df, 'male_masculine', lang)
                male_voices = self.select_best_voices(
                    male_candidates, lang_dir, self.voices_per_gender
                )

                # Process and convert
                all_voices = [
                    (*female_voices, 'female'),
                    (*male_voices, 'male')
                ]
            else:
                # No gender data - extract best voices regardless of gender
                console.print(f"\n[yellow]⚠[/yellow] No gender data available - selecting best {self.voices_per_gender * 2} voices")
                console.print(f"[cyan]Selecting voices...[/cyan]")

                # Filter by quality without gender
                all_candidates = df.copy()

                # Filter by quality (up_votes)
                if 'up_votes' in all_candidates.columns:
                    all_candidates = all_candidates[all_candidates['up_votes'] >= MIN_QUALITY_VOTES]
                    logger.info(f"After quality filter: {len(all_candidates)} samples")

                # Filter by age preference (20s-40s preferred)
                preferred_ages = ['twenties', 'thirties', 'fourties']
                if 'age' in all_candidates.columns:
                    age_mask = all_candidates['age'].isin(preferred_ages) | all_candidates['age'].isna()
                    all_candidates = all_candidates[age_mask]
                    logger.info(f"After age filter: {len(all_candidates)} samples")

                # Select best voices (total count = 2 * voices_per_gender)
                selected_voices = self.select_best_voices(
                    all_candidates, lang_dir, self.voices_per_gender * 2
                )

                # Tag all as 'unknown' gender for naming
                all_voices = [(selected_voices, 'unknown')]

            voice_names = VOICE_NAMES.get(lang, VOICE_NAMES['en'])

            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                BarColumn(),
                console=console
            ) as progress:

                # Process each gender group
                for voices_list, gender_type in all_voices:
                    if not voices_list:
                        continue

                    if gender_type == 'female':
                        task_name = "Converting female voices..."
                        gender_suffix = "woman"
                        names_list = voice_names['female']
                    elif gender_type == 'male':
                        task_name = "Converting male voices..."
                        gender_suffix = "man"
                        names_list = voice_names['male']
                    else:  # unknown gender
                        task_name = "Converting voices..."
                        gender_suffix = "voice"
                        # Mix of male and female names
                        names_list = voice_names['female'] + voice_names['male']

                    task = progress.add_task(task_name, total=len(voices_list))

                    for idx, voice_data in enumerate(voices_list):
                        name = names_list[idx % len(names_list)]
                        output_name = f"{lang}-{name}_{gender_suffix}.wav"
                        output_path = self.output_dir / output_name

                        if not dry_run:
                            if self.convert_to_wav(voice_data['audio_path'], output_path):
                                if self.validate_wav(output_path):
                                    extracted_files[output_name] = output_path
                                    self.extraction_log[output_name] = {
                                        'source': voice_data['row']['path'],
                                        'client_id': voice_data['row'].get('client_id', ''),
                                        'age': voice_data['row'].get('age', ''),
                                        'accent': voice_data['row'].get('accents', ''),
                                        'score': voice_data['score'],
                                        'duration': self.get_audio_duration(voice_data['audio_path'])
                                    }
                                    console.print(f"  [green]✓[/green] {output_name}")
                                else:
                                    console.print(f"  [red]✗[/red] {output_name} (validation failed)")
                            else:
                                console.print(f"  [red]✗[/red] {output_name} (conversion failed)")
                        else:
                            console.print(f"  [yellow]→[/yellow] Would create: {output_name}")
                            console.print(f"    Source: {voice_data['row']['path']}")
                            console.print(f"    Score: {voice_data['score']:.1f}")

                        progress.update(task, advance=1)

            if extracted_files:
                console.print(f"\n[green]✓[/green] Extracted {len(extracted_files)} voices for {lang}")

        finally:
            # Cleanup extracted folder if it was auto-extracted from archive
            if needs_cleanup:
                self._cleanup_dataset(lang_dir)

        return extracted_files

    def extract_all(self, languages: List[str], dry_run: bool = False):
        """Extract voices for all specified languages"""

        all_extracted = {}

        for lang in languages:
            extracted = self.extract_language_voices(lang, dry_run)
            all_extracted.update(extracted)

        # Save extraction log
        if not dry_run and self.extraction_log:
            log_path = self.output_dir / 'voices_extraction_log.json'
            with open(log_path, 'w') as f:
                json.dump(self.extraction_log, f, indent=2)
            console.print(f"\n[green]✓[/green] Extraction log saved to: {log_path}")

        # Summary
        console.print("\n[bold green]Extraction Complete![/bold green]")

        table = Table(title="Extracted Voices Summary")
        table.add_column("Language", style="cyan")
        table.add_column("Voices", style="green")
        table.add_column("Location", style="blue")

        for lang in languages:
            lang_voices = [f for f in all_extracted.keys() if f.startswith(f"{lang}-")]
            if lang_voices:
                table.add_row(
                    lang.upper(),
                    str(len(lang_voices)),
                    str(self.output_dir)
                )

        console.print(table)


def main():
    parser = argparse.ArgumentParser(
        description='Extract voice samples from Common Voice dataset',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Extract all missing languages (es, fr, ru, ar)
  python %(prog)s

  # Extract specific language
  python %(prog)s --lang es

  # Preview selection without converting
  python %(prog)s --dry-run

  # Custom number of voices per gender
  python %(prog)s --count 3
        """
    )

    parser.add_argument('--cv-root', type=Path,
                       default='scripts/resources',
                       help='Directory containing Common Voice archives/folders (default: scripts/resources/)')

    parser.add_argument('--output-dir', type=Path,
                       default='src/vibevoice/voices',
                       help='Output directory for voice samples')

    parser.add_argument('--lang', type=str, choices=['es', 'fr', 'ru', 'ar', 'en'],
                       help='Specific language to extract (default: all missing)')

    parser.add_argument('--count', type=int, default=2,
                       help='Number of voices per gender (default: 2)')

    parser.add_argument('--dry-run', action='store_true',
                       help='Preview selection without converting')

    parser.add_argument('-v', '--verbose', action='store_true',
                       help='Verbose output')

    args = parser.parse_args()

    # Setup logging
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format='%(levelname)s: %(message)s'
    )

    # Determine languages to extract
    if args.lang:
        languages = [args.lang]
    else:
        languages = ['es', 'fr', 'ru', 'ar']  # Missing languages

    # Create output directory
    args.output_dir.mkdir(parents=True, exist_ok=True)

    # Run extraction
    try:
        extractor = VoiceExtractor(
            cv_root=args.cv_root,
            output_dir=args.output_dir,
            voices_per_gender=args.count
        )

        extractor.extract_all(languages, dry_run=args.dry_run)

    except KeyboardInterrupt:
        console.print("\n[yellow]Extraction cancelled by user[/yellow]")
        sys.exit(1)
    except Exception as e:
        console.print(f"\n[red]Error: {e}[/red]")
        if args.verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
