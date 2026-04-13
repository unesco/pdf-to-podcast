#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PDF to AI Conversational Summary - Main CLI Entry Point

Convert PDF documents into podcast-style audio conversations.
"""

import argparse
import sys
import os
import json
import logging
import warnings
from pathlib import Path
from typing import Optional
from dotenv import load_dotenv

# Suppress SSL warnings from urllib3
warnings.filterwarnings('ignore', message='urllib3 v2 only supports OpenSSL 1.1.1+')

from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn, TimeElapsedColumn
from rich.panel import Panel
from rich.table import Table
from rich import print as rprint

from src.pdf_processor.docling_extractor import DoclingExtractor
from src.script_generator.ollama_generator import OllamaScriptGenerator
from src.audio_generator.vibevoice_wrapper import VibeVoiceWrapper, AudioGenerationConfig

# Load environment variables
load_dotenv()

# Setup logging
logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

console = Console()


def display_banner():
    """Display application banner"""
    banner = Panel.fit(
        "[bold cyan]PDF to AI Conversational Summary[/bold cyan]\n"
        "[dim]Convert PDFs into podcast-style audio conversations[/dim]\n"
        "[yellow]Version 0.2.0[/yellow]",
        border_style="cyan"
    )
    console.print(banner)
    console.print()


def display_config(args, env_config):
    """Display current configuration"""
    table = Table(title="Configuration", show_header=True, header_style="bold magenta")
    table.add_column("Setting", style="cyan")
    table.add_column("Value", style="yellow")

    if args.input:
        table.add_row("Input PDF", str(args.input))
    if args.extracted:
        table.add_row("Extracted Content", str(args.extracted))

    table.add_row("Number of Speakers", str(args.speakers))
    table.add_row("Duration (minutes)", str(args.duration))
    table.add_row("Language", args.language.upper())
    table.add_row("Ollama Model", env_config['ollama_model'])
    table.add_row("VibeVoice Model", env_config['vibevoice_model'])

    if args.audience:
        table.add_row("Audience", args.audience)

    console.print(table)
    console.print()


def extract_pdf_phase(pdf_path: Path, output_dir: Path):
    """Phase 1: Extract PDF content"""
    console.rule("[bold blue]📄 Phase 1: PDF Extraction[/bold blue]")

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TaskProgressColumn(),
        TimeElapsedColumn(),
        console=console
    ) as progress:

        task = progress.add_task("[cyan]Extracting PDF content...", total=100)

        try:
            extractor = DoclingExtractor()
            progress.update(task, advance=20)

            extracted_doc = extractor.extract_pdf(pdf_path)
            progress.update(task, advance=40)

            # Save outputs
            pdf_name = pdf_path.stem
            json_path = output_dir / f"{pdf_name}.json"
            md_path = output_dir / f"{pdf_name}.md"

            extractor.save_to_json(extracted_doc, json_path)
            progress.update(task, advance=20)

            extractor.save_to_markdown(extracted_doc, md_path)
            progress.update(task, advance=20)

            console.print(f"[green]✓[/green] Extracted {len(extracted_doc.sections)} sections")
            console.print(f"[green]✓[/green] Saved to: {json_path}")
            console.print()

            return json_path, extracted_doc

        except Exception as e:
            console.print(f"[red]✗[/red] Error: {str(e)}")
            raise


def generate_script_phase(
    extracted_path: Path,
    output_dir: Path,
    num_speakers: int,
    duration_minutes: int,
    ollama_model: str,
    language: str = "en",
    audience: Optional[str] = None
):
    """Phase 2: Generate podcast script"""
    console.rule("[bold blue]🎙️  Phase 2: Script Generation[/bold blue]")

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TaskProgressColumn(),
        TimeElapsedColumn(),
        console=console
    ) as progress:

        task = progress.add_task("[cyan]Generating podcast script...", total=100)

        try:
            # Load extracted content
            with open(extracted_path, 'r', encoding='utf-8') as f:
                from src.pdf_processor.models import ExtractedDocument
                extracted_doc = ExtractedDocument(**json.load(f))
            progress.update(task, advance=10)

            # Initialize generator
            temperature = float(os.getenv("OLLAMA_TEMPERATURE", "0.7"))
            generator = OllamaScriptGenerator(
                model=ollama_model,
                temperature=temperature,
                language=language,
                audience_template=audience
            )
            progress.update(task, advance=10)

            # Generate script
            console.print(f"[dim]Using {ollama_model} with temperature {temperature}[/dim]")
            console.print(f"[dim]Language: {language.upper()}[/dim]")
            if audience:
                console.print(f"[dim]Audience: {audience}[/dim]")

            script = generator.generate_script(
                extracted_doc,
                num_speakers=num_speakers,
                target_duration_minutes=duration_minutes
            )
            progress.update(task, advance=60)

            # Save script
            script_name = extracted_path.stem
            script_path = output_dir / f"{script_name}_podcast.txt"
            generator.save_script(script, script_path)
            progress.update(task, advance=20)

            console.print(f"[green]✓[/green] Generated {len(script.dialogue)} dialogue turns")
            console.print(f"[green]✓[/green] Estimated duration: {script.estimate_duration_minutes():.1f} minutes")
            console.print(f"[green]✓[/green] Saved to: {script_path}")
            console.print()

            return script_path

        except Exception as e:
            console.print(f"[red]✗[/red] Error: {str(e)}")
            raise


def generate_audio_phase(
    script_path: Path,
    output_path: Path,
    vibevoice_model: str,
    language: str,
    disable_prefill: bool,
    cfg_scale: float,
    ddpm_steps: int,
    verbose: bool,
    test_mode: bool = False
):
    """Phase 3: Generate audio"""
    console.rule("[bold blue]🎵 Phase 3: Audio Generation[/bold blue]")

    if test_mode:
        console.print(f"[yellow]🧪 TEST MODE:[/yellow] Only processing first 4 dialogue turns")
        console.print(f"[yellow]⚠[/yellow]  Audio generation can take 3-5 minutes...")
    else:
        console.print(f"[yellow]⚠[/yellow]  Audio generation can take 10-30 minutes for full scripts...")
    console.print(f"[dim]Using model: {vibevoice_model}[/dim]")
    console.print(f"[dim]Quality: cfg_scale={cfg_scale}, ddpm_steps={ddpm_steps}[/dim]")
    console.print()

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        TimeElapsedColumn(),
        console=console
    ) as progress:

        task = progress.add_task("[cyan]Generating audio...", total=None)

        try:
            # Initialize wrapper (auto-detects VibeVoice path)
            wrapper = VibeVoiceWrapper()

            # Create config
            config = AudioGenerationConfig(
                model_path=vibevoice_model,
                language=language,
                disable_prefill=disable_prefill,
                cfg_scale=cfg_scale,
                ddpm_inference_steps=ddpm_steps,
                verbose=verbose
            )

            # Generate audio
            result = wrapper.generate_audio(script_path, output_path, config, test_mode=test_mode)

            console.print(f"[green]✓[/green] Generated audio: {result.output_path}")
            if result.duration_seconds:
                console.print(f"[green]✓[/green] Duration: {result.duration_seconds:.1f} seconds")
            console.print()

            return result

        except Exception as e:
            console.print(f"[red]✗[/red] Error: {str(e)}")
            raise


def main():
    """Main CLI entry point"""
    parser = argparse.ArgumentParser(
        description="Convert PDFs into podcast-style audio conversations",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Full pipeline
  python main.py --input input/report.pdf --output output/podcast.wav

  # With specific audience
  python main.py --input input/report.pdf --audience young_people

  # Generate French podcast
  python main.py --input input/report.pdf --language fr

  # Extract PDF only
  python main.py --input input/report.pdf --extract-only

  # Generate script from extracted content
  python main.py --extracted output/extracted/report.json --script-only

Available audiences: expert, general_public, young_people, novice
Available languages: en (English), fr (French), zh (Chinese), es (Spanish), ar (Arabic), ru (Russian)
        """
    )

    parser.add_argument(
        "--input",
        type=Path,
        help="Input PDF file path"
    )

    parser.add_argument(
        "--output",
        type=Path,
        help="Output audio file path"
    )

    parser.add_argument(
        "--extract-only",
        action="store_true",
        help="Only extract PDF content (don't generate script or audio)"
    )

    parser.add_argument(
        "--script-only",
        action="store_true",
        help="Only generate script from extracted content"
    )

    parser.add_argument(
        "--extracted",
        type=Path,
        help="Path to previously extracted content (JSON)"
    )

    parser.add_argument(
        "--speakers",
        type=int,
        default=int(os.getenv("PODCAST_NUM_SPEAKERS", "2")),
        choices=[2, 3, 4],
        help="Number of speakers in the podcast"
    )

    parser.add_argument(
        "--duration",
        type=int,
        default=int(os.getenv("PODCAST_DURATION_MINUTES", "10")),
        help="Target podcast duration in minutes"
    )

    parser.add_argument(
        "--audience",
        type=str,
        choices=["expert", "general_public", "young_people", "novice"],
        help="Target audience for the podcast"
    )

    parser.add_argument(
        "--language",
        type=str,
        choices=["en", "fr", "zh", "es", "ar", "ru"],
        default=os.getenv("PODCAST_LANGUAGE", "en"),
        help="Language for podcast generation (UNESCO official languages: en=English, fr=French, zh=Chinese, es=Spanish, ar=Arabic, ru=Russian)"
    )

    parser.add_argument(
        "--start-from",
        type=int,
        choices=[1, 2, 3],
        help="Start from specific phase: 1=PDF extraction, 2=Script generation, 3=Audio generation"
    )

    parser.add_argument(
        "--script",
        type=Path,
        help="Path to existing script file (for --start-from 3)"
    )

    parser.add_argument(
        "--test-mode",
        action="store_true",
        help="Test mode: only process first 4 dialogue turns (fast audio generation test)"
    )

    args = parser.parse_args()

    # Validate arguments based on start-from
    if args.start_from == 3:
        if not args.script:
            parser.error("--script is required when --start-from 3")
    elif args.start_from == 2:
        if not args.extracted:
            parser.error("--extracted is required when --start-from 2")
    else:
        if not args.input and not args.extracted:
            parser.error("Either --input or --extracted must be provided")

    # Load environment configuration
    env_config = {
        'ollama_model': os.getenv("OLLAMA_MODEL", "granite4:latest"),
        'vibevoice_model': os.getenv("VIBEVOICE_MODEL", "vibevoice/VibeVoice-1.5B"),
        'disable_prefill': os.getenv("VIBEVOICE_DISABLE_PREFILL", "true").lower() == "true",
        'cfg_scale': float(os.getenv("VIBEVOICE_CFG_SCALE", "3.0")),
        'ddpm_steps': int(os.getenv("VIBEVOICE_DDPM_STEPS", "20")),
        'verbose': os.getenv("VIBEVOICE_VERBOSE", "false").lower() == "true",
        'extracted_dir': Path(os.getenv("OUTPUT_EXTRACTED_DIR", "output/extracted")),
        'scripts_dir': Path(os.getenv("OUTPUT_SCRIPTS_DIR", "output/scripts")),
        'audio_dir': Path(os.getenv("OUTPUT_AUDIO_DIR", "output/audio"))
    }

    # Display banner
    display_banner()
    display_config(args, env_config)

    try:
        # Determine starting phase
        start_phase = args.start_from if args.start_from else 1

        # Phase 1: Extract PDF (if needed)
        if start_phase <= 1:
            if args.input:
                extracted_path, _ = extract_pdf_phase(
                    args.input,
                    env_config['extracted_dir']
                )
            else:
                extracted_path = args.extracted

            if args.extract_only:
                console.print("[green]✓[/green] Extraction complete!")
                return 0
        else:
            extracted_path = args.extracted

        # Phase 2: Generate Script
        if start_phase <= 2:
            script_path = generate_script_phase(
                extracted_path,
                env_config['scripts_dir'],
                args.speakers,
                args.duration,
                env_config['ollama_model'],
                args.language,
                args.audience
            )

            if args.script_only:
                console.print("[green]✓[/green] Script generation complete!")
                return 0
        else:
            script_path = args.script

        # Phase 3: Generate Audio
        if start_phase <= 3:
            if args.output:
                output_path = args.output
            else:
                output_path = env_config['audio_dir'] / f"{script_path.stem}.wav"

        generate_audio_phase(
            script_path,
            output_path,
            env_config['vibevoice_model'],
            args.language,
            env_config['disable_prefill'],
            env_config['cfg_scale'],
            env_config['ddpm_steps'],
            env_config['verbose'],
            test_mode=args.test_mode
        )

        # Success summary
        console.rule("[bold green]✓ Pipeline Complete[/bold green]")
        console.print(f"[green]Final output: {output_path}[/green]")
        console.print()

        return 0

    except KeyboardInterrupt:
        console.print("\n[yellow]⚠[/yellow]  Process interrupted by user")
        return 1
    except Exception as e:
        console.print(f"\n[red]✗ Pipeline failed: {str(e)}[/red]")
        logger.exception("Pipeline error")
        return 1


if __name__ == "__main__":
    sys.exit(main())
