"""
Configuration settings for Saski Analytics pipeline.

This module contains all configurable parameters for the basketball
video analysis pipeline.
"""

from pathlib import Path
from dataclasses import dataclass, field
from typing import Optional, List
import os


@dataclass
class PathConfig:
    """Configuration for file paths and directories."""
    
    # Base directory (defaults to APP parent folder)
    base_dir: Path = field(default_factory=lambda: Path(__file__).parent.parent)
    
    # Video directories
    videos_source: Path = field(init=False)
    videos_output: Path = field(init=False)
    
    # Results directories
    results_dir: Path = field(init=False)
    detections_dir: Path = field(init=False)
    calibration_dir: Path = field(init=False)
    
    # SAM2 directory
    sam2_dir: Path = field(init=False)
    
    def __post_init__(self):
        self.videos_source = self.base_dir / "videos" / "source"
        self.videos_output = self.base_dir / "videos" / "output"
        self.results_dir = self.base_dir / "results"
        self.detections_dir = self.base_dir / "detections"
        self.calibration_dir = self.base_dir / "calibration"
        self.sam2_dir = self.base_dir / "segment-anything-2-real-time"
    
    def create_directories(self):
        """Create all required directories if they don't exist."""
        for path in [self.videos_source, self.videos_output, 
                     self.results_dir, self.detections_dir, self.calibration_dir]:
            path.mkdir(parents=True, exist_ok=True)


@dataclass
class APIConfig:
    """Configuration for external API keys."""
    
    roboflow_api_key: str = field(
        default_factory=lambda: os.environ.get("ROBOFLOW_API_KEY", "")
    )
    hf_token: str = field(
        default_factory=lambda: os.environ.get("HF_TOKEN", "")
    )
    
    def validate(self):
        """Validate that required API keys are set."""
        if not self.roboflow_api_key:
            raise ValueError(
                "ROBOFLOW_API_KEY not set. "
                "Set it via environment variable or pass directly."
            )


@dataclass
class DetectionConfig:
    """Configuration for object detection."""
    
    # Roboflow model ID for basketball detection
    model_id: str = "basketball-player-detection-3-ycjdo/4"
    
    # Processing parameters
    processing_fps: int = 10  # Target FPS for processing
    confidence_threshold: float = 0.3  # Minimum detection confidence
    iou_threshold: float = 0.9  # NMS IOU threshold
    
    # Player class IDs from the model
    # 0: ball, 1: ball-in-basket, 2: number, 3: player, 
    # 4: player-in-possession, 5: player-jump-shot, 
    # 6: player-layup-dunk, 7: player-shot-block, 8: referee, 9: rim
    player_class_ids: List[int] = field(
        default_factory=lambda: [3, 4, 5, 6, 7]
    )
    
    # Action class IDs
    action_class_ids: List[int] = field(
        default_factory=lambda: [4, 5, 6, 7]  # possession, jump-shot, layup, block
    )


@dataclass
class TrackingConfig:
    """Configuration for SAM2 tracking."""
    
    # SAM2 model checkpoint
    sam2_checkpoint: str = "checkpoints/sam2.1_hiera_large.pt"
    sam2_config: str = "sam2.1/sam2.1_hiera_l.yaml"
    
    # Tracking optimization
    skip_frames: int = 5  # Process 1 of every N frames
    
    # Post-processing
    min_segment_area: int = 100  # Minimum mask area in pixels
    relative_distance_filter: float = 0.03  # Edge filtering distance


@dataclass
class HomographyConfig:
    """Configuration for court homography calibration."""
    
    # Court dimensions (FIBA standard)
    court_length_m: float = 28.0
    court_width_m: float = 15.0
    court_type: str = "FIBA"
    
    # Visualization scale (pixels per meter)
    visualization_scale: int = 50
    
    # Calibration validation
    max_acceptable_error_m: float = 1.0


@dataclass
class VisualizationConfig:
    """Configuration for output visualizations."""
    
    # Video output settings
    output_codec: str = "mp4v"
    compressed_crf: int = 28  # FFmpeg CRF for compression
    
    # Annotation colors (hex)
    player_colors: List[str] = field(
        default_factory=lambda: [
            "#ffff00", "#ff9b00", "#ff66ff", "#3399ff", 
            "#ff66b2", "#ff8080", "#b266ff", "#9999ff", 
            "#66ffff", "#33ff99", "#66ff66", "#99ff00"
        ]
    )
    
    # Heatmap settings
    heatmap_colormap: str = "hot"
    heatmap_alpha: float = 0.7
    
    # Shot chart settings
    shot_made_color: str = "#00ff00"
    shot_missed_color: str = "#ff0000"


@dataclass
class PipelineConfig:
    """Main configuration class combining all settings."""
    
    paths: PathConfig = field(default_factory=PathConfig)
    api: APIConfig = field(default_factory=APIConfig)
    detection: DetectionConfig = field(default_factory=DetectionConfig)
    tracking: TrackingConfig = field(default_factory=TrackingConfig)
    homography: HomographyConfig = field(default_factory=HomographyConfig)
    visualization: VisualizationConfig = field(default_factory=VisualizationConfig)
    
    # Device configuration
    device: str = "cuda"  # "cuda" or "cpu"
    
    def __post_init__(self):
        """Initialize and validate configuration."""
        self.paths.create_directories()
    
    @classmethod
    def from_env(cls) -> "PipelineConfig":
        """Create configuration from environment variables."""
        config = cls()
        
        # Override device if CUDA not available
        try:
            import torch
            if not torch.cuda.is_available():
                config.device = "cpu"
                print("⚠️ CUDA not available, using CPU")
        except ImportError:
            config.device = "cpu"
        
        return config


# Default configuration instance
default_config = PipelineConfig()


def get_config() -> PipelineConfig:
    """Get the default pipeline configuration."""
    return default_config
