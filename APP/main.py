#!/usr/bin/env python
"""
Saski Analytics - Command Line Interface

Usage:
    python -m APP.main <command> [options]
    
Commands:
    detect      Run detection only
    track       Run tracking only  
    analyze     Run full pipeline (detect + track + stats)
    calibrate   Run homography calibration
    stats       Calculate stats from existing detections
    
Examples:
    python -m APP.main analyze videos/source/game.mp4
    python -m APP.main calibrate videos/source/game.mp4 --frame 100
    python -m APP.main detect videos/source/game.mp4 --fps 15
"""

import argparse
import sys
from pathlib import Path


def setup_environment():
    """Setup environment for local GPU execution."""
    import os
    import torch
    
    # Check CUDA availability
    if torch.cuda.is_available():
        print(f"✓ CUDA available: {torch.cuda.get_device_name(0)}")
        print(f"  Memory: {torch.cuda.get_device_properties(0).total_memory / 1e9:.2f} GB")
        os.environ["ONNXRUNTIME_EXECUTION_PROVIDERS"] = "[CUDAExecutionProvider]"
    else:
        print("⚠️ CUDA not available, using CPU")
        os.environ["ONNXRUNTIME_EXECUTION_PROVIDERS"] = "[CPUExecutionProvider]"


def cmd_analyze(args):
    """Run full analysis pipeline."""
    from .pipeline import create_pipeline
    
    setup_environment()
    
    pipeline = create_pipeline(roboflow_api_key=args.api_key)
    
    # Override config if specified
    if args.fps:
        pipeline.config.detection.processing_fps = args.fps
    if args.skip_frames:
        pipeline.config.tracking.skip_frames = args.skip_frames
    
    results = pipeline.run_full_pipeline(
        args.video,
        generate_video=not args.no_video,
        calibration_path=args.calibration
    )
    
    print("\n✅ Analysis complete!")
    return 0


def cmd_detect(args):
    """Run detection only."""
    from .pipeline import create_pipeline
    
    setup_environment()
    
    pipeline = create_pipeline(roboflow_api_key=args.api_key)
    
    if args.fps:
        pipeline.config.detection.processing_fps = args.fps
    
    raw_df = pipeline.run_detection(args.video)
    
    print(f"\n✅ Detection complete: {len(raw_df)} detections")
    return 0


def cmd_track(args):
    """Run tracking only."""
    from .pipeline import create_pipeline
    
    setup_environment()
    
    pipeline = create_pipeline(roboflow_api_key=args.api_key)
    
    if args.skip_frames:
        pipeline.config.tracking.skip_frames = args.skip_frames
    
    detections_history, tracked_df = pipeline.run_tracking(args.video)
    
    if args.generate_video:
        pipeline.generate_output_video(args.video, detections_history)
    
    print(f"\n✅ Tracking complete: {tracked_df['track_id'].nunique()} players tracked")
    return 0


def cmd_calibrate(args):
    """Run homography calibration."""
    from .pipeline import create_pipeline
    
    pipeline = create_pipeline()
    
    try:
        calibration = pipeline.calibrate_homography(args.video, args.frame)
        print("\n✅ Calibration complete!")
        print(f"   Points: {len(calibration.points_image)}")
    except ValueError as e:
        print(f"\n❌ Calibration failed: {e}")
        return 1
    
    return 0


def cmd_stats(args):
    """Calculate stats from existing detections."""
    import pandas as pd
    from .utils.video import VideoInfo
    from .stats import calculate_player_stats, save_stats, print_stats_summary
    from .config import get_config
    
    config = get_config()
    
    # Load existing detections
    video_stem = Path(args.video).stem
    
    tracked_path = config.paths.detections_dir / f"{video_stem}_tracked.csv"
    raw_path = config.paths.detections_dir / f"{video_stem}_raw.csv"
    
    if not tracked_path.exists():
        print(f"❌ Tracked detections not found: {tracked_path}")
        return 1
    
    if not raw_path.exists():
        print(f"❌ Raw detections not found: {raw_path}")
        return 1
    
    tracked_df = pd.read_csv(tracked_path)
    raw_df = pd.read_csv(raw_path)
    video_info = VideoInfo.from_path(args.video)
    
    stats_df = calculate_player_stats(tracked_df, raw_df, video_info.fps)
    print_stats_summary(stats_df)
    
    output_path = config.paths.results_dir / f"{video_stem}_stats.csv"
    save_stats(stats_df, output_path)
    
    print("\n✅ Stats calculation complete!")
    return 0


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Saski Analytics - Basketball Video Analysis",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )
    
    subparsers = parser.add_subparsers(dest="command", help="Command to run")
    
    # Analyze command
    analyze_parser = subparsers.add_parser("analyze", help="Run full analysis pipeline")
    analyze_parser.add_argument("video", type=str, help="Path to input video")
    analyze_parser.add_argument("--api-key", type=str, help="Roboflow API key")
    analyze_parser.add_argument("--fps", type=int, help="Processing FPS")
    analyze_parser.add_argument("--skip-frames", type=int, help="Track every N frames")
    analyze_parser.add_argument("--no-video", action="store_true", help="Skip video generation")
    analyze_parser.add_argument("--calibration", type=str, help="Path to calibration file")
    
    # Detect command
    detect_parser = subparsers.add_parser("detect", help="Run detection only")
    detect_parser.add_argument("video", type=str, help="Path to input video")
    detect_parser.add_argument("--api-key", type=str, help="Roboflow API key")
    detect_parser.add_argument("--fps", type=int, help="Processing FPS")
    
    # Track command
    track_parser = subparsers.add_parser("track", help="Run tracking only")
    track_parser.add_argument("video", type=str, help="Path to input video")
    track_parser.add_argument("--api-key", type=str, help="Roboflow API key")
    track_parser.add_argument("--skip-frames", type=int, help="Track every N frames")
    track_parser.add_argument("--generate-video", action="store_true", help="Generate output video")
    
    # Calibrate command
    calib_parser = subparsers.add_parser("calibrate", help="Run homography calibration")
    calib_parser.add_argument("video", type=str, help="Path to input video")
    calib_parser.add_argument("--frame", type=int, default=100, help="Frame number for calibration")
    
    # Stats command
    stats_parser = subparsers.add_parser("stats", help="Calculate stats from existing detections")
    stats_parser.add_argument("video", type=str, help="Path to original video (for FPS)")
    
    args = parser.parse_args()
    
    if args.command is None:
        parser.print_help()
        return 1
    
    # Route to appropriate command
    commands = {
        "analyze": cmd_analyze,
        "detect": cmd_detect,
        "track": cmd_track,
        "calibrate": cmd_calibrate,
        "stats": cmd_stats,
    }
    
    return commands[args.command](args)


if __name__ == "__main__":
    sys.exit(main())
