# Saski Analytics - Basketball Video Analysis

**Local GPU Application** - Converted from Google Colab notebook

## 🏀 Overview

A computer vision pipeline for basketball video analysis that:
- **Detects** players, ball, and actions (shots, layups, etc.) using RF-DETR
- **Tracks** players using SAM2 for robust segmentation-based tracking
- **Calculates** per-player statistics (time visible, shots, possessions)
- **Maps** positions to canonical court view via homography (optional)
- **Generates** professional heatmaps and shot charts

## 📁 Project Structure

```
APP/
├── __init__.py              # Package initialization
├── main.py                  # CLI entry point
├── pipeline.py              # Main pipeline orchestrator
├── config.py                # Configuration classes
├── setup_local.py           # Local setup script
├── requirements.txt         # Python dependencies
│
├── utils/                   # Utility modules
│   ├── __init__.py
│   └── video.py             # Video I/O utilities
│
├── detection/               # Object detection
│   ├── __init__.py
│   └── detector.py          # Roboflow RF-DETR detector
│
├── tracking/                # Player tracking
│   ├── __init__.py
│   └── sam2_tracker.py      # SAM2-based tracker
│
├── homography/              # Court calibration
│   ├── __init__.py
│   └── calibrator.py        # Homography calibration tools
│
├── stats/                   # Statistics calculation
│   ├── __init__.py
│   └── calculator.py        # Player stats calculator
│
└── visualization/           # Output generation
    ├── __init__.py
    └── visualizer.py        # Video/chart generators
```

## 🚀 Quick Start

### 1. Install Dependencies

```bash
# Create virtual environment (recommended)
python -m venv venv
.\venv\Scripts\activate  # Windows
source venv/bin/activate  # Linux/Mac

# Install PyTorch with CUDA (adjust for your CUDA version)
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu126

# Install other dependencies
pip install -r APP/requirements.txt

# Install Roboflow sports extension
pip install git+https://github.com/roboflow/sports.git@feat/basketball
```

### 2. Setup Environment

```bash
# Run setup script
python APP/setup_local.py

# Set API key
set ROBOFLOW_API_KEY=your_api_key_here  # Windows
export ROBOFLOW_API_KEY=your_api_key_here  # Linux/Mac
```

### 3. Run Analysis

```bash
# Full pipeline analysis
python -m APP.main analyze videos/source/your_video.mp4

# Detection only
python -m APP.main detect videos/source/your_video.mp4

# Tracking only  
python -m APP.main track videos/source/your_video.mp4 --generate-video

# Homography calibration (interactive)
python -m APP.main calibrate videos/source/your_video.mp4 --frame 100
```

## 💻 Python API Usage

```python
from APP.pipeline import create_pipeline

# Create pipeline with your API key
pipeline = create_pipeline(roboflow_api_key="your_key")

# Run full analysis
results = pipeline.run_full_pipeline("videos/source/game.mp4")

# Access results
print(results.player_stats)  # Player statistics DataFrame
print(results.tracked_detections.head())  # Tracking data

# Or run individual steps
raw_df = pipeline.run_detection("video.mp4")
detections_history, tracked_df = pipeline.run_tracking("video.mp4")
stats_df = pipeline.calculate_stats(tracked_df, raw_df, video_info)
```

## ⚙️ Configuration

Edit `config.py` or pass parameters programmatically:

```python
from APP.config import PipelineConfig

config = PipelineConfig()

# Adjust detection parameters
config.detection.processing_fps = 15
config.detection.confidence_threshold = 0.4

# Adjust tracking parameters
config.tracking.skip_frames = 3

# Use custom config
pipeline = BasketballPipeline(config)
```

## 📊 Outputs

After running the pipeline, you'll find:

```
videos/output/
  └── tracked_your_video.mp4     # Annotated video with tracking

results/
  ├── your_video_stats.csv       # Player statistics
  ├── your_video_stats.png       # Statistics chart
  ├── your_video_positions.csv   # Court positions (if calibrated)
  └── your_video_heatmap.png     # Position heatmap (if calibrated)

detections/
  ├── your_video_raw.csv         # Raw detections
  └── your_video_tracked.csv     # Tracked detections
```

## 🎯 Homography Calibration

For court position mapping:

1. Run calibration:
   ```bash
   python -m APP.main calibrate videos/source/your_video.mp4
   ```

2. Click on 4-8 reference points in the video frame

3. Calibration files are saved to `calibration/`

4. Future runs will automatically use the calibration

## 🔧 Requirements

- **Python**: 3.10+
- **GPU**: NVIDIA GPU with CUDA 11.8+ (recommended)
- **VRAM**: 8GB+ for SAM2 tracking
- **Storage**: ~5GB for SAM2 checkpoints

## 📝 CLI Reference

```
Usage: python -m APP.main <command> [options]

Commands:
  analyze     Run full pipeline (detect + track + stats)
  detect      Run detection only
  track       Run tracking only
  calibrate   Interactive homography calibration
  stats       Calculate stats from existing detections

Options:
  --api-key      Roboflow API key
  --fps          Processing FPS (default: 10)
  --skip-frames  Track every N frames (default: 5)
  --no-video     Skip video generation
  --calibration  Path to calibration file
```

## 🐛 Troubleshooting

**CUDA out of memory:**
- Reduce `tracking.skip_frames` (process fewer frames)
- Reduce video resolution before processing

**SAM2 not loading:**
- Ensure checkpoints are downloaded to `segment-anything-2-real-time/checkpoints/`
- Check Python path includes SAM2 directory

**No detections:**
- Verify video path is correct
- Check Roboflow API key is valid
- Lower `detection.confidence_threshold`

## 📚 Based On

- [Roboflow Basketball Tutorial](https://blog.roboflow.com/identify-basketball-players/)
- [SAM2 Real-time](https://github.com/Gy920/segment-anything-2-real-time)
- Original notebook: `PoC/PoC1.ipynb`
