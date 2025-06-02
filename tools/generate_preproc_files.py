#!/usr/bin/env python3
"""
Generate preprocessed JSON files from Future Homes Standard wrapper inputs.

This script processes wrapper JSON files through the FHS preprocessing pipeline
and copies the resulting preprocessed files to the preproc directory for use
in validation tests.

Usage:
    python3 tools/generate_preproc_files.py

Requirements:
    - Weather file: ../London_weather_CIBSE_format.csv (relative to repo root)
    - Tariff file: test/demo_files/tariff_data_25-06-2024.csv
    - Wrapper files: test/demo_files/wrappers/future_homes_standard/*.json
"""

import subprocess
import sys
import shutil
from pathlib import Path

# Paths relative to repo root
PATH_ROOT = Path(__file__).parent.parent
PATH_SRC = PATH_ROOT / "src"
PATH_HEM = PATH_SRC / "hem.py"
PATH_WRAPPERS = PATH_ROOT / "test" / "demo_files" / "wrappers" / "future_homes_standard"
PATH_PREPROC = PATH_ROOT / "test" / "demo_files" / "preproc"
PATH_WEATHER = PATH_ROOT.parent / "London_weather_CIBSE_format.csv"
PATH_TARIFF = PATH_ROOT / "test" / "demo_files" / "tariff_data_25-06-2024.csv"


def main():
    """Generate all preprocessed files from wrapper inputs."""
    print("🔄 Generating preprocessed files from FHS wrapper inputs...")
    print(f"   Repository root: {PATH_ROOT}")
    
    # Validate required files exist
    if not _validate_dependencies():
        return 1
    
    # Find wrapper files to process
    wrapper_files = list(PATH_WRAPPERS.glob("*.json"))
    if not wrapper_files:
        print(f"❌ No wrapper files found matching pattern: {PATH_WRAPPERS}/demoFHS_*.json")
        return 1
    
    print(f"📁 Found {len(wrapper_files)} wrapper file(s) to process:")
    for wrapper_file in wrapper_files:
        print(f"   - {wrapper_file.name}")
    
    # Ensure preproc directory exists
    PATH_PREPROC.mkdir(parents=True, exist_ok=True)
    print(f"📂 Preprocessed files will be saved to: {PATH_PREPROC}")
    
    # Process each wrapper file
    success_count = 0
    for wrapper_file in wrapper_files:
        try:
            _process_wrapper_file(wrapper_file)
            success_count += 1
        except Exception as e:
            print(f"❌ Failed to process {wrapper_file.name}: {e}")
    
    # Summary
    print(f"\n📊 Processing Summary:")
    print(f"   ✅ Successfully processed: {success_count}/{len(wrapper_files)} files")
    if success_count < len(wrapper_files):
        print(f"   ❌ Failed: {len(wrapper_files) - success_count} files")
        return 1
    
    print(f"\n🎉 All preprocessed files generated successfully!")
    print(f"   Location: {PATH_PREPROC}")
    print(f"   Ready for validation tests!")
    return 0


def _validate_dependencies():
    """Check that all required files and directories exist."""
    print("🔍 Validating dependencies...")
    
    missing_files = []
    
    # Check HEM script
    if not PATH_HEM.exists():
        missing_files.append(f"HEM script: {PATH_HEM}")
    
    # Check weather file
    if not PATH_WEATHER.exists():
        missing_files.append(f"Weather file: {PATH_WEATHER}")
    
    # Check tariff file
    if not PATH_TARIFF.exists():
        missing_files.append(f"Tariff file: {PATH_TARIFF}")
    
    # Check wrappers directory
    if not PATH_WRAPPERS.exists():
        missing_files.append(f"Wrappers directory: {PATH_WRAPPERS}")
    
    if missing_files:
        print("❌ Missing required files/directories:")
        for missing in missing_files:
            print(f"   - {missing}")
        print("\nPlease ensure all dependencies are available before running this script.")
        return False
    
    print("✅ All dependencies found")
    return True


def _process_wrapper_file(wrapper_file):
    """Process a single wrapper file through FHS preprocessing."""
    print(f"\n🔄 Processing {wrapper_file.name}...")
    
    # Build command to run hem.py with preprocess-only
    cmd = [
        sys.executable,
        str(PATH_HEM),
        str(wrapper_file),
        "--CIBSE-weather-file", str(PATH_WEATHER),
        "--tariff-file", str(PATH_TARIFF),
        "--future-homes-standard",
        "--display-progress",
        "--no-validate-json",
        "--preprocess-only"
    ]
    
    print(f"   📝 Command: {' '.join(cmd)}")
    
    # Run the preprocessing command
    result = subprocess.run(cmd, capture_output=True, text=True, cwd=PATH_ROOT)
    
    if result.returncode != 0:
        error_msg = f"Preprocessing failed with return code {result.returncode}"
        if result.stderr:
            error_msg += f"\nStderr: {result.stderr}"
        if result.stdout:
            error_msg += f"\nStdout: {result.stdout}"
        raise RuntimeError(error_msg)
    
    # Find the generated preproc file
    results_dir = wrapper_file.parent / f"{wrapper_file.stem}__results"
    preproc_file = results_dir / f"{wrapper_file.stem}__FHS__preproc.json"
    
    if not preproc_file.exists():
        raise FileNotFoundError(f"Expected preproc file not found: {preproc_file}")
    
    # Copy to preproc directory with standardized naming
    target_file = PATH_PREPROC / f"{wrapper_file.stem}__FHS__preproc.json"
    shutil.copy2(preproc_file, target_file)
    
    print(f"   ✅ Generated: {target_file.name}")
    
    # Optionally clean up results directory
    # Uncomment the next line if you want to automatically remove results directories
    # shutil.rmtree(results_dir, ignore_errors=True)


def _print_usage():
    """Print usage information."""
    print(__doc__)


if __name__ == "__main__":
    try:
        exit_code = main()
        sys.exit(exit_code)
    except KeyboardInterrupt:
        print("\n⚠️  Operation cancelled by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n💥 Unexpected error: {e}")
        sys.exit(1)
