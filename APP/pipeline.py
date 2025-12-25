"""
Main pipeline orchestrator for Saski Analytics.

This module combines all components into a unified pipeline
for basketball video analysis.
"""

import numpy as np
import pandas as pd
from pathlib import Path
from typing import Optional, List, Dict, Any
from dataclasses import dataclass
import supervision as sv

from .config import PipelineConfig, get_config
from .utils.video import VideoInfo, get_frame_generator, compress_video
from .detection import Detector
from .tracking import TrackerManager, analyze_tracking_stability
from .homography import HomographyCalibrator, CourtTransformer, CalibrationData
from .stats import (
    calculate_player_stats,
    save_stats,
    print_stats_summary,
    calculate_advanced_player_stats,
    export_advanced_stats_to_csv,
    print_advanced_stats_summary
)
from .visualization import VideoAnnotator, HeatmapGenerator, StatsVisualizer


@dataclass
class PipelineResults:
    """Results from the full pipeline execution."""
    
    video_info: VideoInfo
    raw_detections: pd.DataFrame
    tracked_detections: pd.DataFrame
    player_stats: pd.DataFrame
    output_video_path: Optional[Path] = None
    positions_on_court: Optional[pd.DataFrame] = None
    
    def summary(self) -> str:
        """Generate a summary of the results."""
        lines = [
            "="*60,
            "📊 PIPELINE RESULTS SUMMARY",
            "="*60,
            f"Video: {self.video_info.path.name}",
            f"Duration: {self.video_info.duration_seconds:.2f}s",
            f"Raw detections: {len(self.raw_detections)}",
            f"Tracked detections: {len(self.tracked_detections)}",
            f"Unique players: {self.tracked_detections['track_id'].nunique()}",
            "-"*60,
            "Player Statistics:",
            self.player_stats.to_string(index=False),
            "="*60
        ]
        return "\n".join(lines)


class BasketballPipeline:
    """
    Main pipeline for basketball video analysis.
    
    Orchestrates detection, tracking, statistics, and visualization.
    """
    
    def __init__(self, config: Optional[PipelineConfig] = None):
        """
        Initialize the pipeline.
        
        Args:
            config: Pipeline configuration (uses defaults if None)
        """
        self.config = config or get_config()
        
        # Initialize components (lazy loading)
        self._detector: Optional[Detector] = None
        self._tracker_manager: Optional[TrackerManager] = None
        self._video_annotator: Optional[VideoAnnotator] = None
        self._homography_calibrator: Optional[HomographyCalibrator] = None
        self._court_transformer: Optional[CourtTransformer] = None
    
    @property
    def detector(self) -> Detector:
        """Get or create detector instance."""
        if self._detector is None:
            self._detector = Detector(
                api_key=self.config.api.roboflow_api_key,
                config=self.config.detection
            )
        return self._detector
    
    @property
    def tracker_manager(self) -> TrackerManager:
        """Get or create tracker manager instance."""
        if self._tracker_manager is None:
            self._tracker_manager = TrackerManager(
                config=self.config.tracking,
                paths=self.config.paths
            )
        return self._tracker_manager
    
    @property
    def video_annotator(self) -> VideoAnnotator:
        """Get or create video annotator instance."""
        if self._video_annotator is None:
            self._video_annotator = VideoAnnotator(self.config.visualization)
        return self._video_annotator
    
    @property
    def homography_calibrator(self) -> HomographyCalibrator:
        """Get or create homography calibrator instance."""
        if self._homography_calibrator is None:
            self._homography_calibrator = HomographyCalibrator(
                self.config.homography
            )
        return self._homography_calibrator
    
    def run_detection(
        self,
        video_path: str | Path,
        save_csv: bool = True
    ) -> pd.DataFrame:
        """
        Run object detection on video.
        
        Args:
            video_path: Path to input video
            save_csv: Whether to save results to CSV
        
        Returns:
            DataFrame with detections
        """
        video_path = Path(video_path)
        video_info = VideoInfo.from_path(video_path)
        
        print(f"\n🎬 Running detection on: {video_path.name}")
        print(video_info)
        
        detections_df = self.detector.detect_video(video_path, video_info)
        
        if save_csv:
            csv_path = self.config.paths.detections_dir / f"{video_path.stem}_raw.csv"
            self.detector.save_detections(detections_df, csv_path, video_path.stem)
        
        return detections_df
    
    def run_tracking(
        self,
        video_path: str | Path,
        save_csv: bool = True
    ) -> tuple[List[sv.Detections], pd.DataFrame]:
        """
        Run player tracking on video.
        
        Args:
            video_path: Path to input video
            save_csv: Whether to save results to CSV
        
        Returns:
            Tuple of (detections_history, tracked_df)
        """
        video_path = Path(video_path)
        video_info = VideoInfo.from_path(video_path)
        
        print(f"\n🎯 Running tracking on: {video_path.name}")
        
        # Get first frame detections for initialization
        first_frame = next(get_frame_generator(video_path))[1]
        
        # Load detector if needed
        self.detector.load_model()
        
        # Detect players in first frame
        from inference import get_model
        result = self.detector.model.infer(
            first_frame,
            confidence=self.config.detection.confidence_threshold,
            iou_threshold=self.config.detection.iou_threshold
        )[0]
        
        detections = sv.Detections.from_inference(result)
        player_detections = detections[
            np.isin(detections.class_id, self.config.detection.player_class_ids)
        ]
        player_detections.tracker_id = np.arange(1, len(player_detections) + 1)
        
        print(f"   Initial players detected: {len(player_detections)}")
        
        # Run tracking
        detections_history = self.tracker_manager.track_video(
            video_path, player_detections, video_info
        )
        
        # Convert to DataFrame
        tracked_df = self.tracker_manager.detections_to_dataframe(
            detections_history, video_info
        )
        
        # Analyze stability
        stability_stats = analyze_tracking_stability(tracked_df)
        print(f"\n📊 Tracking stability:")
        print(stability_stats.to_string(index=False))
        
        if save_csv:
            csv_path = self.config.paths.detections_dir / f"{video_path.stem}_tracked.csv"
            self.tracker_manager.save_tracked_detections(tracked_df, csv_path)
        
        return detections_history, tracked_df
    
    def generate_output_video(
        self,
        video_path: str | Path,
        detections_history: List[sv.Detections],
        compress: bool = True
    ) -> Path:
        """
        Generate annotated output video.
        
        Args:
            video_path: Path to input video
            detections_history: List of detections per frame
            compress: Whether to compress output with H.264
        
        Returns:
            Path to output video
        """
        video_path = Path(video_path)
        video_info = VideoInfo.from_path(video_path)
        
        output_name = f"tracked_{video_path.stem}.mp4"
        output_path = self.config.paths.videos_output / output_name
        
        self.video_annotator.generate_annotated_video(
            video_path, detections_history, output_path, video_info
        )
        
        if compress:
            compressed_path = output_path.with_stem(f"{output_path.stem}_compressed")
            if compress_video(output_path, compressed_path, self.config.visualization.compressed_crf):
                print(f"✓ Compressed video: {compressed_path}")
                return compressed_path
        
        return output_path
    
    def calculate_stats(
        self,
        tracked_df: pd.DataFrame,
        raw_df: pd.DataFrame,
        video_info: VideoInfo,
        save_csv: bool = True,
        video_name: Optional[str] = None
    ) -> pd.DataFrame:
        """
        Calculate player statistics using advanced calculator.

        Args:
            tracked_df: Tracked detections DataFrame
            raw_df: Raw detections DataFrame
            video_info: Video information
            save_csv: Whether to save results to CSV
            video_name: Video name for output file naming

        Returns:
            DataFrame with advanced player statistics
        """
        print("\n📊 Calculating advanced player statistics...")

        # Calculate advanced stats
        advanced_stats = calculate_advanced_player_stats(
            tracked_df, raw_df, video_info.fps
        )

        # Print summary
        print_advanced_stats_summary(advanced_stats)

        # Convert to DataFrame
        stats_df = pd.DataFrame([s.to_dict() for s in advanced_stats])

        if save_csv:
            stem = video_name or "video"
            csv_path = self.config.paths.results_dir / f"{stem}_stats.csv"

            # Export to CSV
            stats_df.to_csv(csv_path, index=False)
            print(f"\n✓ Statistics saved: {csv_path}")

            # Generate stats chart
            visualizer = StatsVisualizer(self.config.visualization)
            chart_path = self.config.paths.results_dir / f"{stem}_stats.png"
            visualizer.generate_stats_chart(stats_df, chart_path)

        return stats_df
    
    def calibrate_homography(
        self,
        video_path: str | Path,
        frame_number: int = 100
    ) -> CalibrationData:
        """
        Run interactive homography calibration.
        
        Args:
            video_path: Path to video for calibration
            frame_number: Frame number to use for calibration
        
        Returns:
            CalibrationData object
        """
        from .utils.video import extract_frame
        
        video_path = Path(video_path)
        frame = extract_frame(video_path, frame_number)
        
        print(f"\n🎯 Starting homography calibration")
        print(f"   Video: {video_path.name}")
        print(f"   Frame: {frame_number}")
        
        # Interactive point selection
        points_image = self.homography_calibrator.select_points_interactive(frame)
        
        if len(points_image) < 4:
            raise ValueError("Need at least 4 points for calibration")
        
        # Get default court points
        points_court, descriptions = self.homography_calibrator.get_default_court_points(
            len(points_image)
        )
        
        # Compute homography
        H, _ = self.homography_calibrator.compute_homography(points_image, points_court)
        
        # Validate
        mean_error, max_error, _ = self.homography_calibrator.validate_calibration(
            points_image, points_court
        )
        
        print(f"\n📊 Calibration validation:")
        print(f"   Mean error: {mean_error:.4f}m")
        print(f"   Max error: {max_error:.4f}m")
        
        if mean_error > self.config.homography.max_acceptable_error_m:
            print(f"⚠️ Warning: Error exceeds threshold ({self.config.homography.max_acceptable_error_m}m)")
        
        # Create and save calibration data
        calibration = CalibrationData(
            points_image=points_image,
            points_court=points_court,
            point_descriptions=descriptions,
            video_path=str(video_path),
            frame_number=frame_number
        )
        
        # Save files
        calib_path = self.config.paths.calibration_dir / "homography_calibration.json"
        matrix_path = self.config.paths.calibration_dir / "homography_matrix.npy"
        
        calibration.save(calib_path)
        self.homography_calibrator.save_homography(matrix_path)
        
        return calibration
    
    def transform_positions(
        self,
        tracked_df: pd.DataFrame,
        matrix_path: Optional[str | Path] = None
    ) -> pd.DataFrame:
        """
        Transform tracked positions to court coordinates.
        
        Args:
            tracked_df: Tracked detections DataFrame
            matrix_path: Path to homography matrix (uses default if None)
        
        Returns:
            DataFrame with added court_x, court_y columns
        """
        if matrix_path is None:
            matrix_path = self.config.paths.calibration_dir / "homography_matrix.npy"
        
        if not Path(matrix_path).exists():
            raise FileNotFoundError(
                f"Homography matrix not found: {matrix_path}\n"
                "Run calibrate_homography() first."
            )
        
        if self._court_transformer is None:
            self._court_transformer = CourtTransformer.from_file(
                matrix_path, self.config.homography
            )
        
        print("\n🗺️ Transforming positions to court coordinates...")
        positions_df = self._court_transformer.transform_detections(tracked_df)
        
        # Filter points outside court
        valid_count = positions_df.apply(
            lambda row: self._court_transformer.is_point_on_court(
                row['court_x'], row['court_y']
            ),
            axis=1
        ).sum()
        
        print(f"   Valid positions on court: {valid_count}/{len(positions_df)}")
        
        return positions_df
    
    def run_full_pipeline(
        self,
        video_path: str | Path,
        generate_video: bool = True,
        calibration_path: Optional[str | Path] = None
    ) -> PipelineResults:
        """
        Run the complete analysis pipeline.
        
        Args:
            video_path: Path to input video
            generate_video: Whether to generate annotated output video
            calibration_path: Path to existing calibration (None to skip court mapping)
        
        Returns:
            PipelineResults with all outputs
        """
        video_path = Path(video_path)
        video_info = VideoInfo.from_path(video_path)
        
        print("\n" + "="*60)
        print("🏀 SASKI ANALYTICS - FULL PIPELINE")
        print("="*60)
        print(f"Video: {video_path.name}")
        print(f"Duration: {video_info.duration_seconds:.2f}s")
        print(f"Resolution: {video_info.width}x{video_info.height}")
        print("="*60)
        
        # 1. Detection
        raw_df = self.run_detection(video_path)
        
        # 2. Tracking
        detections_history, tracked_df = self.run_tracking(video_path)
        
        # 3. Generate output video
        output_video_path = None
        if generate_video:
            output_video_path = self.generate_output_video(
                video_path, detections_history
            )
        
        # 4. Calculate statistics
        stats_df = self.calculate_stats(
            tracked_df, raw_df, video_info, 
            video_name=video_path.stem
        )
        
        # 5. Court position mapping (if calibration exists)
        positions_df = None
        if calibration_path or (self.config.paths.calibration_dir / "homography_matrix.npy").exists():
            try:
                positions_df = self.transform_positions(tracked_df, calibration_path)
                
                # Save positions
                pos_path = self.config.paths.results_dir / f"{video_path.stem}_positions.csv"
                positions_df.to_csv(pos_path, index=False)
                print(f"✓ Positions saved: {pos_path}")
                
                # Generate heatmap
                heatmap_gen = HeatmapGenerator(
                    self.config.homography, 
                    self.config.visualization
                )
                heatmap_path = self.config.paths.results_dir / f"{video_path.stem}_heatmap.png"
                heatmap_gen.generate_heatmap(positions_df, output_path=heatmap_path)
                
            except FileNotFoundError as e:
                print(f"⚠️ Skipping court mapping: {e}")
        
        # Create results
        results = PipelineResults(
            video_info=video_info,
            raw_detections=raw_df,
            tracked_detections=tracked_df,
            player_stats=stats_df,
            output_video_path=output_video_path,
            positions_on_court=positions_df
        )
        
        print("\n" + results.summary())
        
        return results


def create_pipeline(
    roboflow_api_key: Optional[str] = None,
    **kwargs
) -> BasketballPipeline:
    """
    Factory function to create a configured pipeline.
    
    Args:
        roboflow_api_key: Roboflow API key (uses env var if None)
        **kwargs: Additional configuration overrides
    
    Returns:
        Configured BasketballPipeline instance
    """
    config = get_config()
    
    if roboflow_api_key:
        config.api.roboflow_api_key = roboflow_api_key
    
    config.api.validate()
    
    return BasketballPipeline(config)
