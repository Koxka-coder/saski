"""
Visualization module for basketball analytics.

This module handles:
- Video annotation with bounding boxes and masks
- Heatmap generation
- Shot chart generation
- Statistics charts
"""

import cv2
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib import patches
from pathlib import Path
from typing import List, Dict, Optional, Tuple
from tqdm import tqdm

import supervision as sv

from ..config import VisualizationConfig, HomographyConfig
from ..utils.video import VideoInfo, VideoWriter, get_frame_generator
from ..homography import draw_basketball_court


def get_color_palette(config: Optional[VisualizationConfig] = None) -> sv.ColorPalette:
    """Get color palette for annotations."""
    config = config or VisualizationConfig()
    return sv.ColorPalette.from_hex(config.player_colors)


class VideoAnnotator:
    """Annotates video frames with detections and tracking info."""
    
    def __init__(self, config: Optional[VisualizationConfig] = None):
        """
        Initialize annotator.
        
        Args:
            config: Visualization configuration
        """
        self.config = config or VisualizationConfig()
        self.color_palette = get_color_palette(self.config)
        
        # Initialize supervision annotators
        self.box_annotator = sv.BoxAnnotator(
            color=self.color_palette,
            thickness=2,
            color_lookup=sv.ColorLookup.TRACK
        )
        self.label_annotator = sv.LabelAnnotator(
            color=self.color_palette,
            text_color=sv.Color.BLACK,
            color_lookup=sv.ColorLookup.TRACK,
            text_scale=0.6,
            text_position=sv.Position.TOP_LEFT
        )
        self.mask_annotator = sv.MaskAnnotator(
            color=self.color_palette,
            color_lookup=sv.ColorLookup.TRACK,
            opacity=0.5
        )
    
    def annotate_frame(
        self,
        frame: np.ndarray,
        detections: sv.Detections,
        show_masks: bool = True,
        show_labels: bool = True,
        frame_idx: Optional[int] = None
    ) -> np.ndarray:
        """
        Annotate a single frame with detections.
        
        Args:
            frame: BGR frame to annotate
            detections: Supervision detections object
            show_masks: Whether to show segmentation masks
            show_labels: Whether to show labels
            frame_idx: Frame index to display (optional)
        
        Returns:
            Annotated frame
        """
        annotated = frame.copy()
        
        if len(detections) == 0:
            return annotated
        
        # Filter small detections
        detections = detections[detections.area > 100]
        
        if len(detections) == 0:
            return annotated
        
        # Add masks if available
        if show_masks and detections.mask is not None:
            annotated = self.mask_annotator.annotate(
                scene=annotated,
                detections=detections
            )
        
        # Add boxes
        annotated = self.box_annotator.annotate(
            scene=annotated,
            detections=detections
        )
        
        # Add labels
        if show_labels and detections.tracker_id is not None:
            labels = [f"P{tid}" for tid in detections.tracker_id]
            annotated = self.label_annotator.annotate(
                scene=annotated,
                detections=detections,
                labels=labels
            )
        
        # Add frame number
        if frame_idx is not None:
            cv2.putText(
                annotated, f"Frame: {frame_idx}", (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2
            )
        
        return annotated
    
    def generate_annotated_video(
        self,
        video_path: str | Path,
        detections_history: List[sv.Detections],
        output_path: str | Path,
        video_info: Optional[VideoInfo] = None,
        show_masks: bool = True,
        progress: bool = True
    ):
        """
        Generate annotated video with all tracked detections.
        
        Args:
            video_path: Input video path
            detections_history: List of detections per frame
            output_path: Output video path
            video_info: Pre-computed video info
            show_masks: Whether to show segmentation masks
            progress: Show progress bar
        """
        if video_info is None:
            video_info = VideoInfo.from_path(video_path)
        
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        print(f"🎬 Generating annotated video: {output_path.name}")
        print(f"   Resolution: {video_info.width}x{video_info.height}")
        print(f"   FPS: {video_info.fps}")
        
        with VideoWriter(
            output_path, video_info.width, video_info.height, video_info.fps
        ) as writer:
            frame_gen = get_frame_generator(video_path)
            
            if progress:
                frame_gen = tqdm(
                    frame_gen,
                    total=len(detections_history),
                    desc="Writing video"
                )
            
            for frame_idx, frame in frame_gen:
                if frame_idx >= len(detections_history):
                    break
                
                dets = detections_history[frame_idx]
                annotated = self.annotate_frame(
                    frame, dets, show_masks, True, frame_idx
                )
                writer.write(annotated)
        
        if output_path.exists():
            size_mb = output_path.stat().st_size / (1024 * 1024)
            print(f"✓ Video generated: {output_path}")
            print(f"   Size: {size_mb:.2f} MB")


class HeatmapGenerator:
    """Generates player position heatmaps on court view."""
    
    def __init__(
        self,
        court_config: Optional[HomographyConfig] = None,
        vis_config: Optional[VisualizationConfig] = None
    ):
        """
        Initialize heatmap generator.
        
        Args:
            court_config: Court/homography configuration
            vis_config: Visualization configuration
        """
        self.court_config = court_config or HomographyConfig()
        self.vis_config = vis_config or VisualizationConfig()
    
    def generate_heatmap(
        self,
        positions_df: pd.DataFrame,
        track_id: Optional[str] = None,
        output_path: Optional[str | Path] = None,
        title: Optional[str] = None,
        bins: int = 50
    ) -> plt.Figure:
        """
        Generate heatmap for player positions.
        
        Args:
            positions_df: DataFrame with court_x, court_y columns
            track_id: Filter by specific track_id (None for all)
            output_path: Save path (optional)
            title: Plot title
            bins: Number of histogram bins
        
        Returns:
            Matplotlib figure
        """
        df = positions_df.copy()
        
        if track_id is not None:
            df = df[df['track_id'] == track_id]
            title = title or f"Heatmap - Player {track_id}"
        else:
            title = title or "Position Heatmap - All Players"
        
        # Filter points within court bounds
        court_length = self.court_config.court_length_m
        court_width = self.court_config.court_width_m
        
        df = df[
            (df['court_x'] >= 0) & (df['court_x'] <= court_length) &
            (df['court_y'] >= 0) & (df['court_y'] <= court_width)
        ]
        
        if len(df) == 0:
            print(f"⚠️ No valid positions for heatmap")
            return None
        
        # Create figure
        fig, ax = plt.subplots(figsize=(14, 8))
        
        # Draw court background
        scale = self.court_config.visualization_scale
        court_img = draw_basketball_court(court_length, court_width, scale)
        
        # Create 2D histogram
        heatmap, xedges, yedges = np.histogram2d(
            df['court_x'], df['court_y'],
            bins=bins,
            range=[[0, court_length], [0, court_width]]
        )
        
        # Show court
        ax.imshow(
            cv2.cvtColor(court_img, cv2.COLOR_BGR2RGB),
            extent=[0, court_length, court_width, 0],
            aspect='auto'
        )
        
        # Overlay heatmap
        extent = [0, court_length, court_width, 0]
        heatmap = heatmap.T  # Transpose for correct orientation
        ax.imshow(
            heatmap,
            extent=extent,
            origin='upper',
            cmap=self.vis_config.heatmap_colormap,
            alpha=self.vis_config.heatmap_alpha
        )
        
        ax.set_title(title, fontsize=14, fontweight='bold')
        ax.set_xlabel('Court Length (m)')
        ax.set_ylabel('Court Width (m)')
        
        plt.tight_layout()
        
        if output_path:
            output_path = Path(output_path)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            plt.savefig(output_path, dpi=150, bbox_inches='tight')
            print(f"✓ Heatmap saved: {output_path}")
        
        return fig


class ShotChartGenerator:
    """Generates shot charts showing shooting locations and results."""
    
    def __init__(
        self,
        court_config: Optional[HomographyConfig] = None,
        vis_config: Optional[VisualizationConfig] = None
    ):
        """
        Initialize shot chart generator.
        
        Args:
            court_config: Court/homography configuration
            vis_config: Visualization configuration
        """
        self.court_config = court_config or HomographyConfig()
        self.vis_config = vis_config or VisualizationConfig()
    
    def generate_shot_chart(
        self,
        shots_df: pd.DataFrame,
        output_path: Optional[str | Path] = None,
        title: str = "Shot Chart"
    ) -> plt.Figure:
        """
        Generate shot chart.
        
        Args:
            shots_df: DataFrame with court_x, court_y, made (bool) columns
            output_path: Save path (optional)
            title: Plot title
        
        Returns:
            Matplotlib figure
        """
        fig, ax = plt.subplots(figsize=(14, 8))
        
        # Draw court
        court_length = self.court_config.court_length_m
        court_width = self.court_config.court_width_m
        scale = self.court_config.visualization_scale
        
        court_img = draw_basketball_court(court_length, court_width, scale)
        ax.imshow(
            cv2.cvtColor(court_img, cv2.COLOR_BGR2RGB),
            extent=[0, court_length, court_width, 0],
            aspect='auto'
        )
        
        # Plot shots
        if 'made' in shots_df.columns:
            made = shots_df[shots_df['made'] == True]
            missed = shots_df[shots_df['made'] == False]
            
            ax.scatter(
                made['court_x'], made['court_y'],
                c=self.vis_config.shot_made_color,
                s=100, marker='o', label='Made', alpha=0.8
            )
            ax.scatter(
                missed['court_x'], missed['court_y'],
                c=self.vis_config.shot_missed_color,
                s=100, marker='x', label='Missed', alpha=0.8
            )
            ax.legend(loc='upper right')
        else:
            ax.scatter(
                shots_df['court_x'], shots_df['court_y'],
                c='blue', s=100, marker='o', alpha=0.8
            )
        
        ax.set_title(title, fontsize=14, fontweight='bold')
        ax.set_xlabel('Court Length (m)')
        ax.set_ylabel('Court Width (m)')
        ax.set_xlim(0, court_length)
        ax.set_ylim(court_width, 0)
        
        plt.tight_layout()
        
        if output_path:
            output_path = Path(output_path)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            plt.savefig(output_path, dpi=150, bbox_inches='tight')
            print(f"✓ Shot chart saved: {output_path}")
        
        return fig


class StatsVisualizer:
    """Generates statistics visualizations."""
    
    def __init__(self, config: Optional[VisualizationConfig] = None):
        """
        Initialize stats visualizer.
        
        Args:
            config: Visualization configuration
        """
        self.config = config or VisualizationConfig()
    
    def generate_stats_chart(
        self,
        stats_df: pd.DataFrame,
        output_path: Optional[str | Path] = None,
        title: str = "Player Statistics"
    ) -> plt.Figure:
        """
        Generate comprehensive statistics chart.

        Compatible with both basic and advanced statistics formats.

        Args:
            stats_df: DataFrame with player statistics
            output_path: Save path (optional)
            title: Main title

        Returns:
            Matplotlib figure
        """
        fig, axes = plt.subplots(2, 2, figsize=(14, 10))
        fig.suptitle(title, fontsize=16, fontweight='bold')

        colors = plt.cm.tab10(np.linspace(0, 1, len(stats_df)))

        # Detect column format (basic vs advanced)
        is_advanced = 'time_on_court_s' in stats_df.columns
        time_col = 'time_on_court_s' if is_advanced else 'tiempo_visible_s'
        three_col = '3pa' if is_advanced else 'tiros_3'
        layup_col = 'layup_a' if is_advanced else 'layups'
        poss_col = 'possession_time_s' if is_advanced else 'tiempo_posesion_s'

        # 1. Time on court
        ax1 = axes[0, 0]
        if time_col in stats_df.columns:
            ax1.bar(stats_df['track_id'], stats_df[time_col], color=colors)
            ax1.set_xlabel('Player (Track ID)')
            ax1.set_ylabel('Time (seconds)')
            ax1.set_title('Time on Court')
            ax1.tick_params(axis='x', rotation=45)

        # 2. Shot attempts with make/miss breakdown
        ax2 = axes[0, 1]
        x = np.arange(len(stats_df))
        width = 0.35

        if is_advanced and '3pa' in stats_df.columns:
            # Advanced: Show makes vs misses
            three_makes = stats_df.get('3pm', 0)
            three_misses = stats_df['3pa'] - three_makes
            layup_makes = stats_df.get('layup_m', 0)
            layup_misses = stats_df[layup_col] - layup_makes

            ax2.bar(x - width/2, three_makes, width,
                   label='3PT Makes', color='#27ae60')
            ax2.bar(x - width/2, three_misses, width, bottom=three_makes,
                   label='3PT Misses', color='#95a5a6', alpha=0.5)
            ax2.bar(x + width/2, layup_makes, width,
                   label='Layup Makes', color='#e74c3c')
            ax2.bar(x + width/2, layup_misses, width, bottom=layup_makes,
                   label='Layup Misses', color='#95a5a6', alpha=0.5)

            ax2.set_xlabel('Player (Track ID)')
            ax2.set_ylabel('Attempts')
            ax2.set_title('Shot Attempts (Makes vs Misses)')
            ax2.set_xticks(x)
            ax2.set_xticklabels(stats_df['track_id'], rotation=45)
            ax2.legend(fontsize=8)
        elif three_col in stats_df.columns and layup_col in stats_df.columns:
            # Basic: Just show attempts
            if stats_df[three_col].sum() > 0 or stats_df[layup_col].sum() > 0:
                ax2.bar(x - width/2, stats_df[three_col], width,
                       label='3-Pointers', color='#3498db')
                ax2.bar(x + width/2, stats_df[layup_col], width,
                       label='Layups/Dunks', color='#e74c3c')
                ax2.set_xlabel('Player (Track ID)')
                ax2.set_ylabel('Attempts')
                ax2.set_title('Shot Attempts by Player')
                ax2.set_xticks(x)
                ax2.set_xticklabels(stats_df['track_id'], rotation=45)
                ax2.legend()
            else:
                ax2.text(0.5, 0.5, 'No shot actions detected',
                        ha='center', va='center', transform=ax2.transAxes)
                ax2.set_title('Shot Attempts by Player')

        # 3. Points scored (if advanced) or Possession time (if basic)
        ax3 = axes[1, 0]
        if is_advanced and 'points' in stats_df.columns:
            ax3.bar(stats_df['track_id'], stats_df['points'], color=colors)
            ax3.set_xlabel('Player (Track ID)')
            ax3.set_ylabel('Points')
            ax3.set_title('Points Scored')
            ax3.tick_params(axis='x', rotation=45)
        elif poss_col in stats_df.columns:
            ax3.bar(stats_df['track_id'], stats_df[poss_col], color=colors)
            ax3.set_xlabel('Player (Track ID)')
            ax3.set_ylabel('Time (seconds)')
            ax3.set_title('Ball Possession Time')
            ax3.tick_params(axis='x', rotation=45)

        # 4. Summary table
        ax4 = axes[1, 1]
        ax4.axis('off')

        if is_advanced:
            # Advanced stats table
            table_columns = ['track_id', 'points', 'fg_pct', '3p_pct', 'per']
            available_cols = [c for c in table_columns if c in stats_df.columns]

            if len(available_cols) > 0:
                table_data = stats_df[available_cols].round(1).values.tolist()
                column_labels = {
                    'track_id': 'Player',
                    'points': 'Pts',
                    'fg_pct': 'FG%',
                    '3p_pct': '3P%',
                    'per': 'PER'
                }
                labels = [column_labels.get(c, c) for c in available_cols]

                table = ax4.table(
                    cellText=table_data,
                    colLabels=labels,
                    cellLoc='center',
                    loc='center',
                    colColours=['#f0f0f0'] * len(labels)
                )
                table.auto_set_font_size(False)
                table.set_fontsize(10)
                table.scale(1.2, 1.5)
                ax4.set_title('Advanced Statistics', fontsize=12, fontweight='bold', pad=20)
        else:
            # Basic stats table
            table_data = stats_df[[
                'track_id', time_col, poss_col,
                three_col, layup_col
            ]].values.tolist()
            column_labels = ['Player', 'Time (s)', 'Possession (s)', '3PT', 'Layups']

            table = ax4.table(
                cellText=table_data,
                colLabels=column_labels,
                cellLoc='center',
                loc='center',
                colColours=['#f0f0f0'] * 5
            )
            table.auto_set_font_size(False)
            table.set_fontsize(10)
            table.scale(1.2, 1.5)
            ax4.set_title('Statistics Summary', fontsize=12, fontweight='bold', pad=20)

        plt.tight_layout()

        if output_path:
            output_path = Path(output_path)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            plt.savefig(output_path, dpi=150, bbox_inches='tight', facecolor='white')
            print(f"✓ Stats chart saved: {output_path}")

        return fig
