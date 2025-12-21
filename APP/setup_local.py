#!/usr/bin/env python
"""
Setup script for Saski Analytics.

This script handles initial setup including:
- SAM2 repository cloning
- Model checkpoint downloads
- Directory creation
- Environment validation
"""

import subprocess
import sys
from pathlib import Path


def check_python_version():
    """Check Python version is compatible."""
    if sys.version_info < (3, 10):
        print("❌ Python 3.10 or higher is required")
        return False
    print(f"✓ Python {sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}")
    return True


def check_cuda():
    """Check CUDA availability."""
    try:
        import torch
        if torch.cuda.is_available():
            print(f"✓ CUDA available: {torch.cuda.get_device_name(0)}")
            print(f"  CUDA version: {torch.version.cuda}")
            return True
        else:
            print("⚠️ CUDA not available - will use CPU (slower)")
            return True
    except ImportError:
        print("⚠️ PyTorch not installed yet")
        return True


def create_directories(base_dir: Path):
    """Create required project directories."""
    dirs = [
        base_dir / "videos" / "source",
        base_dir / "videos" / "output",
        base_dir / "results",
        base_dir / "detections",
        base_dir / "calibration",
    ]
    
    for d in dirs:
        d.mkdir(parents=True, exist_ok=True)
        print(f"✓ Created: {d}")


def clone_sam2(base_dir: Path):
    """Clone SAM2 real-time repository."""
    sam2_dir = base_dir / "segment-anything-2-real-time"
    
    if sam2_dir.exists():
        print(f"✓ SAM2 directory exists: {sam2_dir}")
        return True
    
    print("🔄 Cloning SAM2 repository...")
    try:
        subprocess.run([
            "git", "clone",
            "https://github.com/Gy920/segment-anything-2-real-time.git",
            str(sam2_dir)
        ], check=True)
        print(f"✓ SAM2 cloned to: {sam2_dir}")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to clone SAM2: {e}")
        return False


def install_sam2(base_dir: Path):
    """Install SAM2 package."""
    sam2_dir = base_dir / "segment-anything-2-real-time"
    
    if not sam2_dir.exists():
        print("❌ SAM2 directory not found. Run clone first.")
        return False
    
    print("🔄 Installing SAM2...")
    try:
        subprocess.run([
            sys.executable, "-m", "pip", "install", "-e", str(sam2_dir)
        ], check=True)
        
        # Build extensions
        subprocess.run([
            sys.executable, "setup.py", "build_ext", "--inplace"
        ], cwd=sam2_dir, check=True)
        
        print("✓ SAM2 installed")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to install SAM2: {e}")
        return False


def download_sam2_checkpoints(base_dir: Path):
    """Download SAM2 model checkpoints."""
    sam2_dir = base_dir / "segment-anything-2-real-time"
    checkpoints_dir = sam2_dir / "checkpoints"
    checkpoint_file = checkpoints_dir / "sam2.1_hiera_large.pt"
    
    if checkpoint_file.exists():
        print(f"✓ SAM2 checkpoint exists: {checkpoint_file}")
        return True
    
    print("🔄 Downloading SAM2 checkpoints...")
    download_script = checkpoints_dir / "download_ckpts.sh"
    
    if not download_script.exists():
        print(f"❌ Download script not found: {download_script}")
        return False
    
    try:
        # On Windows, we need to use bash or download manually
        if sys.platform == "win32":
            print("⚠️ On Windows, please download checkpoints manually:")
            print("   1. Go to: https://github.com/facebookresearch/sam2")
            print("   2. Download sam2.1_hiera_large.pt")
            print(f"   3. Place it in: {checkpoints_dir}")
            
            # Try using Git Bash if available
            try:
                subprocess.run(["bash", str(download_script)], 
                             cwd=checkpoints_dir, check=True)
                print("✓ Checkpoints downloaded")
                return True
            except (FileNotFoundError, subprocess.CalledProcessError):
                return False
        else:
            subprocess.run(["bash", str(download_script)], 
                         cwd=checkpoints_dir, check=True)
            print("✓ Checkpoints downloaded")
            return True
            
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to download checkpoints: {e}")
        return False


def check_api_keys():
    """Check if API keys are configured."""
    import os
    
    roboflow_key = os.environ.get("ROBOFLOW_API_KEY", "")
    
    if roboflow_key:
        print("✓ ROBOFLOW_API_KEY is set")
    else:
        print("⚠️ ROBOFLOW_API_KEY not set")
        print("   Set it with: export ROBOFLOW_API_KEY='your_key'")
        print("   Or pass it when creating the pipeline")


def main():
    """Run setup."""
    print("="*60)
    print("🏀 SASKI ANALYTICS - SETUP")
    print("="*60)
    
    # Determine base directory (parent of APP)
    base_dir = Path(__file__).parent.parent
    print(f"Base directory: {base_dir}\n")
    
    # Run checks
    steps = [
        ("Checking Python version", lambda: check_python_version()),
        ("Checking CUDA", lambda: check_cuda()),
        ("Creating directories", lambda: (create_directories(base_dir), True)[1]),
        ("Checking API keys", lambda: (check_api_keys(), True)[1]),
    ]
    
    # Optional SAM2 setup
    print("\n" + "-"*60)
    print("SAM2 Setup (required for tracking)")
    print("-"*60)
    
    sam2_steps = [
        ("Cloning SAM2 repository", lambda: clone_sam2(base_dir)),
        ("Installing SAM2", lambda: install_sam2(base_dir)),
        ("Downloading checkpoints", lambda: download_sam2_checkpoints(base_dir)),
    ]
    
    all_passed = True
    
    for name, check in steps:
        print(f"\n{name}...")
        if not check():
            all_passed = False
    
    print("\n" + "-"*60)
    response = input("Setup SAM2 for tracking? [y/N]: ").strip().lower()
    
    if response == 'y':
        for name, check in sam2_steps:
            print(f"\n{name}...")
            if not check():
                print(f"⚠️ {name} failed - tracking may not work")
    
    print("\n" + "="*60)
    if all_passed:
        print("✅ Setup complete!")
        print("\nNext steps:")
        print("  1. Set ROBOFLOW_API_KEY environment variable")
        print("  2. Place videos in: videos/source/")
        print("  3. Run: python -m APP.main analyze videos/source/your_video.mp4")
    else:
        print("⚠️ Setup completed with warnings")
    print("="*60)


if __name__ == "__main__":
    main()
