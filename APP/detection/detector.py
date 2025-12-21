"""
Object detection module using Roboflow RF-DETR model.

This module handles basketball player and action detection
using the pre-trained Roboflow model.
"""

import numpy as np
import pandas as pd
from pathlib import Path
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass
from tqdm import tqdm

from ..config import DetectionConfig, PathConfig
from ..utils.video import VideoInfo, get_frame_generator


@dataclass
class Detection:
    """Single detection from the model."""
    
    frame_idx: int
    timestamp_s: float
    class_name: str
    class_id: int
    x1: float
    y1: float
    x2: float
    y2: float
    confidence: float
    
    @property
    def bbox(self) -> Tuple[float, float, float, float]:
        """Return bounding box as (x1, y1, x2, y2)."""
        return (self.x1, self.y1, self.x2, self.y2)
    
    @property
    def center(self) -> Tuple[float, float]:
        """Return center point of bounding box."""
        return ((self.x1 + self.x2) / 2, (self.y1 + self.y2) / 2)
    
    @property
    def bottom_center(self) -> Tuple[float, float]:
        """Return bottom center point (feet position)."""
        return ((self.x1 + self.x2) / 2, self.y2)
    
    @property
    def width(self) -> float:
        return self.x2 - self.x1
    
    @property
    def height(self) -> float:
        return self.y2 - self.y1
    
    @property
    def area(self) -> float:
        return self.width * self.height


class Detector:
    """Basketball player and action detector using Roboflow."""
    
    # Class name mapping from model
    CLASS_NAMES = {
        0: "ball",
        1: "ball-in-basket",
        2: "number",
        3: "player",
        4: "player-in-possession",
        5: "player-jump-shot",
        6: "player-layup-dunk",
        7: "player-shot-block",
        8: "referee",
        9: "rim"
    }
    
    def __init__(
        self,
        api_key: str,
        config: Optional[DetectionConfig] = None
    ):
        """
        Initialize the detector.
        
        Args:
            api_key: Roboflow API key
            config: Detection configuration (uses defaults if None)
        """
        self.config = config or DetectionConfig()
        self.api_key = api_key
        self.model = None
        
    def load_model(self):
        """Load the Roboflow model."""
        from inference import get_model
        
        print(f"🔄 Loading detection model: {self.config.model_id}")
        self.model = get_model(
            model_id=self.config.model_id,
            api_key=self.api_key
        )
        print("✓ Model loaded successfully")
    
    def detect_frame(self, frame: np.ndarray) -> List[Detection]:
        """
        Run detection on a single frame.
        
        Args:
            frame: BGR image array
        
        Returns:
            List of Detection objects
        """
        if self.model is None:
            self.load_model()
        
        results = self.model.infer(
            frame,
            confidence=self.config.confidence_threshold,
            iou_threshold=self.config.iou_threshold
        )[0]
        
        detections = []
        for pred in results.predictions:
            det = Detection(
                frame_idx=0,  # Will be set by caller
                timestamp_s=0.0,  # Will be set by caller
                class_name=pred.class_name,
                class_id=pred.class_id,
                x1=pred.x - pred.width / 2,
                y1=pred.y - pred.height / 2,
                x2=pred.x + pred.width / 2,
                y2=pred.y + pred.height / 2,
                confidence=pred.confidence
            )
            detections.append(det)
        
        return detections
    
    def detect_video(
        self,
        video_path: str | Path,
        video_info: Optional[VideoInfo] = None,
        progress: bool = True
    ) -> pd.DataFrame:
        """
        Run detection on all frames of a video.
        
        Args:
            video_path: Path to video file
            video_info: Pre-computed video info (computed if None)
            progress: Show progress bar
        
        Returns:
            DataFrame with all detections
        """
        if video_info is None:
            video_info = VideoInfo.from_path(video_path)
        
        # Calculate frame stride for target FPS
        stride = max(1, int(video_info.fps / self.config.processing_fps))
        
        print(f"📊 Processing configuration:")
        print(f"   Video FPS: {video_info.fps:.2f}")
        print(f"   Processing FPS: {self.config.processing_fps}")
        print(f"   Frame stride: {stride}")
        print(f"   Frames to process: ~{video_info.total_frames // stride}")
        
        detections = []
        frame_gen = get_frame_generator(video_path, stride=stride)
        
        if progress:
            frame_gen = tqdm(
                frame_gen,
                total=video_info.total_frames // stride,
                desc="Detecting"
            )
        
        for frame_idx, frame in frame_gen:
            frame_detections = self.detect_frame(frame)
            
            timestamp_s = frame_idx / video_info.fps
            
            for det in frame_detections:
                det.frame_idx = frame_idx
                det.timestamp_s = timestamp_s
                detections.append(det)
        
        # Convert to DataFrame
        df = pd.DataFrame([
            {
                "frame_idx": d.frame_idx,
                "timestamp_s": d.timestamp_s,
                "class_name": d.class_name,
                "class_id": d.class_id,
                "x1": d.x1,
                "y1": d.y1,
                "x2": d.x2,
                "y2": d.y2,
                "confidence": d.confidence
            }
            for d in detections
        ])
        
        print(f"\n✓ Detection complete:")
        print(f"   Total detections: {len(df)}")
        if len(df) > 0:
            print(f"   Classes detected: {df['class_name'].unique().tolist()}")
        
        return df
    
    def filter_players(self, detections_df: pd.DataFrame) -> pd.DataFrame:
        """Filter detections to include only player classes."""
        return detections_df[
            detections_df['class_id'].isin(self.config.player_class_ids)
        ].copy()
    
    def filter_actions(self, detections_df: pd.DataFrame) -> pd.DataFrame:
        """Filter detections to include only action classes."""
        return detections_df[
            detections_df['class_id'].isin(self.config.action_class_ids)
        ].copy()
    
    def save_detections(
        self,
        detections_df: pd.DataFrame,
        output_path: str | Path,
        video_id: Optional[str] = None
    ):
        """
        Save detections to CSV file.
        
        Args:
            detections_df: DataFrame with detections
            output_path: Output CSV path
            video_id: Optional video identifier to add as column
        """
        df = detections_df.copy()
        if video_id:
            df.insert(0, "video_id", video_id)
        
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(output_path, index=False)
        
        print(f"✓ Detections saved: {output_path}")
        print(f"   Records: {len(df)}")


def get_class_counts(detections_df: pd.DataFrame) -> Dict[str, int]:
    """Get count of detections per class."""
    return detections_df['class_name'].value_counts().to_dict()
