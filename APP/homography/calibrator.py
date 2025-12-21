"""
Homography calibration and transformation module.

This module handles court calibration for mapping player positions
from image coordinates to real-world court coordinates.
"""

import cv2
import numpy as np
import pandas as pd
import json
from pathlib import Path
from typing import List, Tuple, Optional, Dict, Any
from dataclasses import dataclass, field
from datetime import datetime

from ..config import HomographyConfig


@dataclass
class CalibrationData:
    """Calibration data for homography transformation."""
    
    points_image: List[Tuple[float, float]]
    points_court: List[Tuple[float, float]]
    point_descriptions: List[str]
    video_path: str
    frame_number: int
    court_type: str = "FIBA"
    court_dimensions_m: Tuple[float, float] = (28.0, 15.0)
    date: str = field(default_factory=lambda: datetime.now().isoformat())
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "metadata": {
                "video_path": self.video_path,
                "frame_number": self.frame_number,
                "date": self.date,
                "court_type": self.court_type,
                "court_dimensions_m": {
                    "length": self.court_dimensions_m[0],
                    "width": self.court_dimensions_m[1]
                },
                "num_points": len(self.points_image)
            },
            "points_image": [list(p) for p in self.points_image],
            "points_court": [list(p) for p in self.points_court],
            "point_descriptions": self.point_descriptions
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CalibrationData":
        """Create from dictionary (loaded from JSON)."""
        meta = data["metadata"]
        return cls(
            points_image=[tuple(p) for p in data["points_image"]],
            points_court=[tuple(p) for p in data["points_court"]],
            point_descriptions=data["point_descriptions"],
            video_path=meta["video_path"],
            frame_number=meta["frame_number"],
            court_type=meta.get("court_type", "FIBA"),
            court_dimensions_m=(
                meta["court_dimensions_m"]["length"],
                meta["court_dimensions_m"]["width"]
            ),
            date=meta.get("date", "")
        )
    
    def save(self, output_path: str | Path):
        """Save calibration to JSON file."""
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(self.to_dict(), f, indent=2, ensure_ascii=False)
        
        print(f"✓ Calibration saved: {output_path}")
    
    @classmethod
    def load(cls, path: str | Path) -> "CalibrationData":
        """Load calibration from JSON file."""
        with open(path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return cls.from_dict(data)


class HomographyCalibrator:
    """
    Handles court homography calibration.
    
    Provides tools for:
    - Interactive point selection
    - Homography matrix computation
    - Validation of calibration quality
    """
    
    def __init__(self, config: Optional[HomographyConfig] = None):
        """
        Initialize calibrator.
        
        Args:
            config: Homography configuration
        """
        self.config = config or HomographyConfig()
        self.calibration_data: Optional[CalibrationData] = None
        self.H: Optional[np.ndarray] = None
    
    def select_points_interactive(
        self,
        frame: np.ndarray,
        window_name: str = "Select Calibration Points"
    ) -> List[Tuple[int, int]]:
        """
        Interactive point selection using OpenCV window.
        
        Args:
            frame: Reference frame for calibration
            window_name: Name of the OpenCV window
        
        Returns:
            List of selected points (x, y)
        """
        points = []
        display_frame = frame.copy()
        
        def mouse_callback(event, x, y, flags, param):
            nonlocal display_frame
            if event == cv2.EVENT_LBUTTONDOWN:
                points.append((x, y))
                point_num = len(points)
                
                cv2.circle(display_frame, (x, y), 8, (0, 255, 0), -1)
                cv2.putText(
                    display_frame, str(point_num), (x + 10, y - 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2
                )
                print(f"Point {point_num}: ({x}, {y})")
        
        cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)
        cv2.resizeWindow(window_name, 1280, 720)
        cv2.setMouseCallback(window_name, mouse_callback)
        
        print("\n📌 INSTRUCTIONS:")
        print("   - Left click: Add calibration point")
        print("   - 'r': Reset selection")
        print("   - 'q' or ESC: Finish\n")
        print("Recommended order:")
        print("   1. Top-left corner of court")
        print("   2. Top-right corner")
        print("   3. Bottom-right corner")
        print("   4. Bottom-left corner")
        print("   5-8. (Optional) Additional points\n")
        
        while True:
            cv2.imshow(window_name, display_frame)
            key = cv2.waitKey(1) & 0xFF
            
            if key == ord('r'):
                points = []
                display_frame = frame.copy()
                print("🔄 Points reset")
            elif key == ord('q') or key == 27:
                break
        
        cv2.destroyAllWindows()
        print(f"\n✓ Selection finished: {len(points)} points")
        
        return points
    
    def get_default_court_points(self, num_points: int) -> Tuple[List[Tuple[float, float]], List[str]]:
        """
        Get default court coordinates for common point configurations.
        
        Args:
            num_points: Number of calibration points
        
        Returns:
            Tuple of (court_points, descriptions)
        """
        length = self.config.court_length_m
        width = self.config.court_width_m
        
        if num_points == 4:
            points = [
                (0, 0),
                (length, 0),
                (length, width),
                (0, width)
            ]
            descriptions = [
                "Top-left corner",
                "Top-right corner",
                "Bottom-right corner",
                "Bottom-left corner"
            ]
        elif num_points == 8:
            points = [
                (0, 0),
                (length, 0),
                (length, width),
                (0, width),
                (length/2, width/2),
                (5.8, 0),
                (5.8, width),
                (length/2, 0)
            ]
            descriptions = [
                "Top-left corner",
                "Top-right corner",
                "Bottom-right corner",
                "Bottom-left corner",
                "Court center",
                "Free throw line (top)",
                "Free throw line (bottom)",
                "Center baseline (top)"
            ]
        else:
            points = [(0, 0)] * num_points
            descriptions = [f"Point {i+1}" for i in range(num_points)]
        
        return points, descriptions
    
    def compute_homography(
        self,
        points_image: List[Tuple[float, float]],
        points_court: List[Tuple[float, float]]
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        Compute homography matrix from point correspondences.
        
        Args:
            points_image: Points in image coordinates (pixels)
            points_court: Points in court coordinates (meters)
        
        Returns:
            Tuple of (homography_matrix, inlier_mask)
        """
        src_pts = np.array(points_image, dtype=np.float32)
        dst_pts = np.array(points_court, dtype=np.float32)
        
        if len(points_image) > 4:
            H, status = cv2.findHomography(src_pts, dst_pts, cv2.RANSAC, 5.0)
            inliers = np.sum(status)
            print(f"📊 RANSAC: {inliers}/{len(points_image)} inliers")
        else:
            H, status = cv2.findHomography(src_pts, dst_pts, 0)
            status = np.ones((len(points_image), 1))
        
        self.H = H
        return H, status
    
    def validate_calibration(
        self,
        points_image: List[Tuple[float, float]],
        points_court: List[Tuple[float, float]],
        H: Optional[np.ndarray] = None
    ) -> Tuple[float, float, List[float]]:
        """
        Validate calibration by computing reprojection errors.
        
        Args:
            points_image: Original image points
            points_court: Expected court points
            H: Homography matrix (uses stored if None)
        
        Returns:
            Tuple of (mean_error, max_error, individual_errors)
        """
        H = H if H is not None else self.H
        if H is None:
            raise ValueError("No homography matrix available")
        
        transformed = self.transform_points(points_image, H)
        
        errors = []
        for original, trans in zip(points_court, transformed):
            error = np.linalg.norm(np.array(original) - trans)
            errors.append(error)
        
        mean_error = np.mean(errors)
        max_error = np.max(errors)
        
        return mean_error, max_error, errors
    
    def transform_points(
        self,
        points: List[Tuple[float, float]],
        H: Optional[np.ndarray] = None
    ) -> np.ndarray:
        """
        Transform points from image to court coordinates.
        
        Args:
            points: Points in image coordinates
            H: Homography matrix (uses stored if None)
        
        Returns:
            Transformed points as numpy array
        """
        H = H if H is not None else self.H
        if H is None:
            raise ValueError("No homography matrix available")
        
        pts = np.array(points, dtype=np.float32).reshape(-1, 1, 2)
        transformed = cv2.perspectiveTransform(pts, H)
        return transformed.reshape(-1, 2)
    
    def save_homography(self, output_path: str | Path):
        """Save homography matrix to .npy file."""
        if self.H is None:
            raise ValueError("No homography matrix to save")
        
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        np.save(output_path, self.H)
        print(f"✓ Homography matrix saved: {output_path}")
    
    def load_homography(self, path: str | Path):
        """Load homography matrix from .npy file."""
        self.H = np.load(path)
        print(f"✓ Homography matrix loaded: {path}")


class CourtTransformer:
    """
    Transforms player positions from image to court coordinates.
    """
    
    def __init__(
        self,
        homography_matrix: np.ndarray,
        config: Optional[HomographyConfig] = None
    ):
        """
        Initialize transformer.
        
        Args:
            homography_matrix: 3x3 homography matrix
            config: Homography configuration
        """
        self.H = homography_matrix
        self.config = config or HomographyConfig()
    
    @classmethod
    def from_file(cls, matrix_path: str | Path, config: Optional[HomographyConfig] = None) -> "CourtTransformer":
        """Load transformer from saved matrix file."""
        H = np.load(matrix_path)
        return cls(H, config)
    
    def transform_point(self, x: float, y: float) -> Tuple[float, float]:
        """Transform single point to court coordinates."""
        pt = np.array([[[x, y]]], dtype=np.float32)
        transformed = cv2.perspectiveTransform(pt, self.H)
        return tuple(transformed[0, 0])
    
    def transform_bbox_bottom_center(
        self,
        x1: float, y1: float, x2: float, y2: float
    ) -> Tuple[float, float]:
        """Transform bottom center of bounding box (player feet position)."""
        bottom_center_x = (x1 + x2) / 2
        bottom_center_y = y2
        return self.transform_point(bottom_center_x, bottom_center_y)
    
    def transform_detections(
        self,
        detections_df: pd.DataFrame
    ) -> pd.DataFrame:
        """
        Transform all detections to court coordinates.
        
        Args:
            detections_df: DataFrame with x1, y1, x2, y2 columns
        
        Returns:
            DataFrame with added court_x, court_y columns
        """
        df = detections_df.copy()
        
        court_positions = []
        for _, row in df.iterrows():
            court_x, court_y = self.transform_bbox_bottom_center(
                row['x1'], row['y1'], row['x2'], row['y2']
            )
            court_positions.append((court_x, court_y))
        
        df['court_x'] = [p[0] for p in court_positions]
        df['court_y'] = [p[1] for p in court_positions]
        
        return df
    
    def is_point_on_court(self, court_x: float, court_y: float) -> bool:
        """Check if a point is within court bounds."""
        return (
            0 <= court_x <= self.config.court_length_m and
            0 <= court_y <= self.config.court_width_m
        )


def draw_basketball_court(
    width_m: float = 28,
    height_m: float = 15,
    scale: int = 50
) -> np.ndarray:
    """
    Draw a FIBA basketball court.
    
    Args:
        width_m: Court width in meters (28 for FIBA)
        height_m: Court height in meters (15 for FIBA)
        scale: Pixels per meter
    
    Returns:
        Court image as BGR numpy array
    """
    width_px = int(width_m * scale)
    height_px = int(height_m * scale)
    
    # Create court with wood color
    court = np.ones((height_px, width_px, 3), dtype=np.uint8)
    court[:] = (200, 150, 100)  # Wood color (BGR)
    
    line_color = (0, 0, 0)  # Black
    
    # Court border
    cv2.rectangle(court, (0, 0), (width_px-1, height_px-1), line_color, 2)
    
    # Center line
    center_x = width_px // 2
    cv2.line(court, (center_x, 0), (center_x, height_px), line_color, 2)
    
    # Center circle
    center_y = height_px // 2
    cv2.circle(court, (center_x, center_y), int(1.8 * scale), line_color, 2)
    
    # Three-point lines (simplified)
    three_point_dist = int(6.75 * scale)
    cv2.ellipse(
        court, (int(5.25*scale), center_y),
        (three_point_dist, three_point_dist),
        0, -90, 90, line_color, 2
    )
    cv2.ellipse(
        court, (int(22.75*scale), center_y),
        (three_point_dist, three_point_dist),
        0, 90, 270, line_color, 2
    )
    
    return court
