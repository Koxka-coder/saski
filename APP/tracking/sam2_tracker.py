"""
SAM2 Tracker module for robust player tracking.

This module provides player tracking using SAM2 (Segment Anything Model 2)
which uses segmentation for more robust tracking than bbox-only methods.
"""

import numpy as np
import pandas as pd
from pathlib import Path
from typing import List, Dict, Optional, Tuple, Any
from dataclasses import dataclass, field
from tqdm import tqdm
import sys
import os

import torch
import supervision as sv

from ..config import TrackingConfig, PathConfig
from ..utils.video import VideoInfo, get_frame_generator


@dataclass
class TrackedDetection:
    """Detection with tracking information."""
    
    frame_idx: int
    timestamp_s: float
    track_id: int
    x1: float
    y1: float
    x2: float
    y2: float
    has_mask: bool = False
    confidence: float = 1.0
    
    @property
    def bbox(self) -> Tuple[float, float, float, float]:
        return (self.x1, self.y1, self.x2, self.y2)
    
    @property
    def bottom_center(self) -> Tuple[float, float]:
        """Return bottom center point (feet position)."""
        return ((self.x1 + self.x2) / 2, self.y2)


class SAM2Tracker:
    """
    Tracker based on SAM2 for robust segmentation-based tracking.
    
    Unlike ByteTrack which only uses bounding boxes, SAM2:
    - Generates precise segmentation masks
    - Maintains stable IDs even with occlusions
    - Uses temporal propagation for consistent tracking
    """
    
    def __init__(self, predictor: Any):
        """
        Initialize SAM2 tracker.
        
        Args:
            predictor: SAM2 camera predictor instance
        """
        self.predictor = predictor
        self._prompted = False
    
    def prompt_first_frame(
        self,
        frame: np.ndarray,
        detections: sv.Detections
    ) -> None:
        """
        Initialize tracker with detections from first frame.
        
        Args:
            frame: First frame (BGR)
            detections: Detections with bounding boxes and tracker_ids
        """
        if len(detections) == 0:
            raise ValueError("Detections must contain at least one box")
        
        # Assign tracker_ids if not present
        if detections.tracker_id is None:
            detections.tracker_id = np.arange(1, len(detections) + 1)
        
        with torch.inference_mode(), torch.autocast("cuda", dtype=torch.bfloat16):
            self.predictor.load_first_frame(frame)
            for xyxy, obj_id in zip(detections.xyxy, detections.tracker_id):
                bbox = np.asarray([xyxy], dtype=np.float32)
                self.predictor.add_new_prompt(
                    frame_idx=0,
                    obj_id=int(obj_id),
                    bbox=bbox,
                )
        
        self._prompted = True
    
    def propagate(self, frame: np.ndarray) -> sv.Detections:
        """
        Propagate tracks to the next frame.
        
        Args:
            frame: Current frame (BGR)
        
        Returns:
            sv.Detections with masks, bboxes, and tracker_ids
        """
        if not self._prompted:
            raise RuntimeError("Call prompt_first_frame before propagate")
        
        with torch.inference_mode(), torch.autocast("cuda", dtype=torch.bfloat16):
            tracker_ids, mask_logits = self.predictor.track(frame)
        
        tracker_ids = np.asarray(tracker_ids, dtype=np.int32)
        masks = (mask_logits > 0.0).cpu().numpy()
        masks = np.squeeze(masks).astype(bool)
        
        if masks.ndim == 2:
            masks = masks[None, ...]
        
        # Filter segments by distance to remove artifacts
        masks = np.array([
            sv.filter_segments_by_distance(mask, relative_distance=0.03, mode="edge")
            for mask in masks
        ])
        
        # Convert masks to bounding boxes
        xyxy = sv.mask_to_xyxy(masks=masks)
        detections = sv.Detections(xyxy=xyxy, mask=masks, tracker_id=tracker_ids)
        
        return detections
    
    def reset(self) -> None:
        """Reset tracker state."""
        self._prompted = False


class TrackerManager:
    """
    Manager for SAM2 tracking pipeline.
    
    Handles model loading, tracking execution, and result processing.
    """
    
    def __init__(
        self,
        config: Optional[TrackingConfig] = None,
        paths: Optional[PathConfig] = None
    ):
        """
        Initialize tracker manager.
        
        Args:
            config: Tracking configuration
            paths: Path configuration
        """
        self.config = config or TrackingConfig()
        self.paths = paths or PathConfig()
        self.predictor = None
        self.tracker = None
    
    def load_sam2(self) -> None:
        """Load SAM2 model and create predictor."""
        sam2_dir = self.paths.sam2_dir
        
        if not sam2_dir.exists():
            raise FileNotFoundError(
                f"SAM2 directory not found: {sam2_dir}\n"
                "Please clone the SAM2 repository first:\n"
                "git clone https://github.com/Gy920/segment-anything-2-real-time.git"
            )
        
        # Clean previously loaded sam2 modules
        modules_to_remove = [key for key in sys.modules.keys() if key.startswith('sam2')]
        for mod in modules_to_remove:
            del sys.modules[mod]
        
        # Add SAM2 to path
        sam2_path = str(sam2_dir)
        if sam2_path in sys.path:
            sys.path.remove(sam2_path)
        sys.path.insert(0, sam2_path)
        
        original_dir = os.getcwd()
        os.chdir(sam2_dir)
        
        try:
            # Clear Hydra if initialized
            from hydra.core.global_hydra import GlobalHydra
            if GlobalHydra.instance().is_initialized():
                GlobalHydra.instance().clear()
            
            # Initialize Hydra with config directory
            from hydra import initialize_config_dir
            
            config_dir = str(sam2_dir / "sam2" / "configs")
            initialize_config_dir(config_dir=config_dir, version_base="1.2")
            
            from sam2.build_sam import build_sam2_camera_predictor
            
            # Verify checkpoint exists
            checkpoint_path = sam2_dir / self.config.sam2_checkpoint
            if not checkpoint_path.exists():
                raise FileNotFoundError(
                    f"SAM2 checkpoint not found: {checkpoint_path}\n"
                    "Run: cd segment-anything-2-real-time/checkpoints && bash download_ckpts.sh"
                )
            
            print(f"🔄 Loading SAM2 model...")
            print(f"   Checkpoint: {self.config.sam2_checkpoint}")
            print(f"   Config: {self.config.sam2_config}")
            
            self.predictor = build_sam2_camera_predictor(
                self.config.sam2_config,
                str(checkpoint_path)
            )
            
            print("✓ SAM2 loaded successfully")
            
        finally:
            os.chdir(original_dir)
    
    def create_tracker(self) -> SAM2Tracker:
        """Create a new SAM2 tracker instance."""
        if self.predictor is None:
            self.load_sam2()
        
        return SAM2Tracker(self.predictor)
    
    def track_video(
        self,
        video_path: str | Path,
        initial_detections: sv.Detections,
        video_info: Optional[VideoInfo] = None,
        progress: bool = True
    ) -> List[sv.Detections]:
        """
        Track players through entire video.
        
        Args:
            video_path: Path to video file
            initial_detections: Detections from first frame with tracker_ids
            video_info: Pre-computed video info
            progress: Show progress bar
        
        Returns:
            List of detections for each processed frame
        """
        if video_info is None:
            video_info = VideoInfo.from_path(video_path)
        
        # Create tracker and initialize with first frame
        tracker = self.create_tracker()
        
        # Get first frame
        first_frame = next(get_frame_generator(video_path))[1]
        tracker.prompt_first_frame(first_frame, initial_detections)
        
        print(f"📊 Tracking configuration:")
        print(f"   Skip frames: {self.config.skip_frames}")
        print(f"   Frames to process: ~{video_info.total_frames // self.config.skip_frames}")
        
        # Collect sparse detections (processed frames only)
        detections_sparse = []
        
        frame_gen = get_frame_generator(video_path)
        if progress:
            frame_gen = tqdm(frame_gen, total=video_info.total_frames, desc="Tracking")
        
        for frame_idx, frame in frame_gen:
            if frame_idx % self.config.skip_frames == 0:
                tracked_dets = tracker.propagate(frame)
                detections_sparse.append({
                    'frame_idx': frame_idx,
                    'detections': tracked_dets
                })
        
        # Interpolate intermediate frames
        print("\n🔄 Interpolating intermediate frames...")
        detections_history = self._interpolate_detections(
            detections_sparse,
            video_info.total_frames
        )
        
        print(f"✓ Tracking complete:")
        print(f"   Processed frames: {len(detections_sparse)}")
        print(f"   Total frames (interpolated): {len(detections_history)}")
        
        return detections_history
    
    def _interpolate_detections(
        self,
        sparse_detections: List[Dict],
        total_frames: int
    ) -> List[sv.Detections]:
        """Interpolate detections for frames between processed frames."""
        
        def interpolate_bboxes(det1, det2, alpha):
            if det1 is None or det2 is None or len(det1) == 0 or len(det2) == 0:
                return det1 if det1 is not None else det2
            
            xyxy_interp = det1.xyxy * (1 - alpha) + det2.xyxy * alpha
            
            return sv.Detections(
                xyxy=xyxy_interp,
                tracker_id=det1.tracker_id,
                mask=None
            )
        
        detections_history = []
        
        for i in range(len(sparse_detections) - 1):
            curr = sparse_detections[i]
            next_det = sparse_detections[i + 1]
            
            detections_history.append(curr['detections'])
            
            frames_between = next_det['frame_idx'] - curr['frame_idx']
            for j in range(1, frames_between):
                alpha = j / frames_between
                interpolated = interpolate_bboxes(
                    curr['detections'],
                    next_det['detections'],
                    alpha
                )
                detections_history.append(interpolated)
        
        # Add last detection
        if sparse_detections:
            detections_history.append(sparse_detections[-1]['detections'])
        
        return detections_history
    
    def detections_to_dataframe(
        self,
        detections_history: List[sv.Detections],
        video_info: VideoInfo
    ) -> pd.DataFrame:
        """
        Convert detection history to DataFrame.
        
        Args:
            detections_history: List of detections per frame
            video_info: Video information for timestamps
        
        Returns:
            DataFrame with tracked detections
        """
        records = []
        
        for frame_idx, dets in enumerate(detections_history):
            if len(dets) == 0:
                continue
            
            for i in range(len(dets)):
                record = {
                    'frame_idx': frame_idx,
                    'timestamp_s': frame_idx / video_info.fps,
                    'track_id': f"P{dets.tracker_id[i]}" if dets.tracker_id is not None else f"P{i+1}",
                    'class_name': 'player',
                    'x1': dets.xyxy[i][0],
                    'y1': dets.xyxy[i][1],
                    'x2': dets.xyxy[i][2],
                    'y2': dets.xyxy[i][3],
                    'confidence': 1.0,
                    'has_mask': dets.mask is not None
                }
                records.append(record)
        
        return pd.DataFrame(records)
    
    def save_tracked_detections(
        self,
        df: pd.DataFrame,
        output_path: str | Path
    ):
        """Save tracked detections to CSV."""
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(output_path, index=False)
        
        print(f"✓ Tracked detections saved: {output_path}")
        print(f"   Records: {len(df)}")
        print(f"   Unique tracks: {df['track_id'].nunique()}")


def analyze_tracking_stability(tracked_df: pd.DataFrame) -> pd.DataFrame:
    """
    Analyze tracking stability and generate statistics.
    
    Args:
        tracked_df: DataFrame with tracked detections
    
    Returns:
        DataFrame with tracking statistics per track_id
    """
    stats = tracked_df.groupby('track_id').agg({
        'frame_idx': ['min', 'max', 'count']
    }).reset_index()
    
    stats.columns = ['track_id', 'first_frame', 'last_frame', 'appearances']
    stats['duration'] = stats['last_frame'] - stats['first_frame'] + 1
    stats['coverage_pct'] = (stats['appearances'] / stats['duration'] * 100).round(1)
    
    return stats
