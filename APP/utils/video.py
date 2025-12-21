"""
Video utilities for Saski Analytics.

This module provides functions for video I/O, frame extraction,
and video information retrieval.
"""

import cv2
import numpy as np
from pathlib import Path
from typing import Generator, Tuple, Optional
from dataclasses import dataclass


@dataclass
class VideoInfo:
    """Information about a video file."""
    
    path: Path
    width: int
    height: int
    fps: float
    total_frames: int
    duration_seconds: float
    
    @classmethod
    def from_path(cls, video_path: str | Path) -> "VideoInfo":
        """Extract video information from a file path."""
        video_path = Path(video_path)
        
        cap = cv2.VideoCapture(str(video_path))
        if not cap.isOpened():
            raise ValueError(f"Could not open video: {video_path}")
        
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        fps = cap.get(cv2.CAP_PROP_FPS)
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        duration = total_frames / fps if fps > 0 else 0
        
        cap.release()
        
        return cls(
            path=video_path,
            width=width,
            height=height,
            fps=fps,
            total_frames=total_frames,
            duration_seconds=duration
        )
    
    def __str__(self) -> str:
        return (
            f"VideoInfo({self.path.name}: "
            f"{self.width}x{self.height} @ {self.fps:.2f}fps, "
            f"{self.total_frames} frames, {self.duration_seconds:.2f}s)"
        )


def get_frame_generator(
    video_path: str | Path,
    start_frame: int = 0,
    end_frame: Optional[int] = None,
    stride: int = 1
) -> Generator[Tuple[int, np.ndarray], None, None]:
    """
    Generate frames from a video file.
    
    Args:
        video_path: Path to the video file
        start_frame: First frame to yield (0-indexed)
        end_frame: Last frame to yield (exclusive), None for all frames
        stride: Yield every Nth frame
    
    Yields:
        Tuple of (frame_index, frame_array)
    """
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise ValueError(f"Could not open video: {video_path}")
    
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    end_frame = end_frame or total_frames
    
    # Seek to start frame
    if start_frame > 0:
        cap.set(cv2.CAP_PROP_POS_FRAMES, start_frame)
    
    frame_idx = start_frame
    
    try:
        while frame_idx < end_frame:
            ret, frame = cap.read()
            if not ret:
                break
            
            if (frame_idx - start_frame) % stride == 0:
                yield frame_idx, frame
            
            frame_idx += 1
    finally:
        cap.release()


def extract_frame(video_path: str | Path, frame_number: int) -> np.ndarray:
    """
    Extract a single frame from a video.
    
    Args:
        video_path: Path to the video file
        frame_number: Frame index to extract (0-indexed)
    
    Returns:
        Frame as BGR numpy array
    """
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise ValueError(f"Could not open video: {video_path}")
    
    cap.set(cv2.CAP_PROP_POS_FRAMES, frame_number)
    ret, frame = cap.read()
    cap.release()
    
    if not ret:
        raise ValueError(f"Could not read frame {frame_number}")
    
    return frame


class VideoWriter:
    """Context manager for writing video files."""
    
    def __init__(
        self,
        output_path: str | Path,
        width: int,
        height: int,
        fps: float,
        codec: str = "mp4v"
    ):
        self.output_path = Path(output_path)
        self.width = width
        self.height = height
        self.fps = fps
        self.codec = codec
        self.writer = None
    
    def __enter__(self) -> "VideoWriter":
        fourcc = cv2.VideoWriter_fourcc(*self.codec)
        self.writer = cv2.VideoWriter(
            str(self.output_path),
            fourcc,
            self.fps,
            (self.width, self.height)
        )
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.writer:
            self.writer.release()
    
    def write(self, frame: np.ndarray):
        """Write a frame to the video."""
        if self.writer is None:
            raise RuntimeError("VideoWriter not initialized. Use with statement.")
        
        # Resize if necessary
        if frame.shape[1] != self.width or frame.shape[0] != self.height:
            frame = cv2.resize(frame, (self.width, self.height))
        
        self.writer.write(frame)


def compress_video(
    input_path: str | Path,
    output_path: str | Path,
    crf: int = 28
) -> bool:
    """
    Compress a video using FFmpeg with H.264 codec.
    
    Args:
        input_path: Input video path
        output_path: Output video path
        crf: Constant Rate Factor (0-51, lower = better quality)
    
    Returns:
        True if successful, False otherwise
    """
    import subprocess
    
    cmd = [
        "ffmpeg", "-y",
        "-loglevel", "error",
        "-i", str(input_path),
        "-vcodec", "libx264",
        "-crf", str(crf),
        str(output_path)
    ]
    
    try:
        subprocess.run(cmd, check=True)
        return Path(output_path).exists()
    except (subprocess.CalledProcessError, FileNotFoundError):
        return False
