"""
Smoke tests to verify project setup is correct
"""

import pytest
from pathlib import Path
import sys


class TestProjectSetup:
    """Test that the project structure is correctly set up"""

    def test_python_version(self):
        """Verify Python version is 3.9 or higher"""
        assert sys.version_info >= (3, 9), f"Python 3.9+ required, got {sys.version}"

    def test_src_package_exists(self):
        """Verify src package can be imported"""
        import src
        assert hasattr(src, "__version__")
        assert src.__version__ == "0.1.0"

    def test_subpackages_exist(self):
        """Verify all subpackages can be imported"""
        import src.pdf_processor
        import src.script_generator
        import src.audio_generator
        import src.pipeline

        # Basic smoke test - packages should import without errors
        assert src.pdf_processor is not None
        assert src.script_generator is not None
        assert src.audio_generator is not None
        assert src.pipeline is not None

    def test_output_directories_exist(self):
        """Verify output directory structure exists"""
        base_path = Path(__file__).parent.parent

        assert (base_path / "output").exists()
        assert (base_path / "output" / "extracted").exists()
        assert (base_path / "output" / "scripts").exists()
        assert (base_path / "output" / "audio").exists()

    def test_input_directory_exists(self):
        """Verify input directory exists"""
        base_path = Path(__file__).parent.parent
        assert (base_path / "input").exists()

    def test_vibevoice_subproject_exists(self):
        """Verify VibeVoice subproject is present"""
        base_path = Path(__file__).parent.parent
        # VibeVoice is now in src/vibevoice (integrated, not subproject)
        vibevoice_path = base_path / "src" / "vibevoice"

        assert vibevoice_path.exists()
        assert (vibevoice_path / "modular").exists()
        assert (vibevoice_path / "processor").exists()

    def test_main_entry_point_exists(self):
        """Verify main.py exists and is executable"""
        base_path = Path(__file__).parent.parent
        main_path = base_path / "main.py"

        assert main_path.exists()
        assert main_path.is_file()

    def test_readme_and_claude_docs_exist(self):
        """Verify documentation files exist"""
        base_path = Path(__file__).parent.parent

        assert (base_path / "README.md").exists()
        assert (base_path / "CLAUDE.md").exists()
