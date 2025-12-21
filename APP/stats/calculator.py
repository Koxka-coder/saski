"""
Statistics calculation module for basketball analytics.

This module handles:
- Player statistics calculation
- Action association with tracks
- Metrics aggregation
"""

import numpy as np
import pandas as pd
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass


def calculate_iou(
    box1: Tuple[float, float, float, float],
    box2: Tuple[float, float, float, float]
) -> float:
    """
    Calculate Intersection over Union between two bounding boxes.
    
    Args:
        box1: First box as (x1, y1, x2, y2)
        box2: Second box as (x1, y1, x2, y2)
    
    Returns:
        IoU value between 0 and 1
    """
    x1 = max(box1[0], box2[0])
    y1 = max(box1[1], box2[1])
    x2 = min(box1[2], box2[2])
    y2 = min(box1[3], box2[3])
    
    intersection = max(0, x2 - x1) * max(0, y2 - y1)
    area1 = (box1[2] - box1[0]) * (box1[3] - box1[1])
    area2 = (box2[2] - box2[0]) * (box2[3] - box2[1])
    union = area1 + area2 - intersection
    
    return intersection / union if union > 0 else 0


def associate_actions_with_tracks(
    raw_df: pd.DataFrame,
    tracked_df: pd.DataFrame,
    iou_threshold: float = 0.3
) -> pd.DataFrame:
    """
    Associate action detections from RF-DETR with player tracks from SAM2.
    
    Args:
        raw_df: Raw detections DataFrame with class_name column
        tracked_df: Tracked detections DataFrame with track_id column
        iou_threshold: Minimum IoU for association
    
    Returns:
        DataFrame with associations (frame_idx, track_id, class_name, confidence, iou)
    """
    action_classes = [
        'player-jump-shot', 
        'player-layup-dunk', 
        'player-in-possession', 
        'player-shot-block'
    ]
    
    actions_df = raw_df[raw_df['class_name'].isin(action_classes)].copy()
    
    print(f"📊 Action detections found:")
    for cls in action_classes:
        count = len(actions_df[actions_df['class_name'] == cls])
        if count > 0:
            print(f"   {cls}: {count}")
    
    associations = []
    
    for _, action in actions_df.iterrows():
        frame_idx = action['frame_idx']
        action_box = (action['x1'], action['y1'], action['x2'], action['y2'])
        
        frame_tracks = tracked_df[tracked_df['frame_idx'] == frame_idx]
        
        best_iou = 0
        best_track_id = None
        
        for _, track in frame_tracks.iterrows():
            track_box = (track['x1'], track['y1'], track['x2'], track['y2'])
            iou = calculate_iou(action_box, track_box)
            
            if iou > best_iou and iou >= iou_threshold:
                best_iou = iou
                best_track_id = track['track_id']
        
        if best_track_id is not None:
            associations.append({
                'frame_idx': frame_idx,
                'track_id': best_track_id,
                'class_name': action['class_name'],
                'confidence': action['confidence'],
                'iou': best_iou
            })
    
    return pd.DataFrame(associations)


def deduplicate_consecutive_actions(
    actions_df: pd.DataFrame,
    max_frame_gap: int = 10
) -> pd.DataFrame:
    """
    Group consecutive detections of the same action by the same player.
    
    If a player has 'player-jump-shot' in frames 10, 11, 12, 13, that counts
    as 1 shot, not 4 separate detections.
    
    Args:
        actions_df: DataFrame with columns [frame_idx, track_id, class_name, ...]
        max_frame_gap: Maximum frames between detections to consider same action
    
    Returns:
        DataFrame with unique actions (one row per real action)
    """
    if len(actions_df) == 0:
        return actions_df
    
    df = actions_df.sort_values(
        ['track_id', 'class_name', 'frame_idx']
    ).reset_index(drop=True)
    
    unique_actions = []
    current_action = None
    
    for _, row in df.iterrows():
        if current_action is None:
            current_action = {
                'track_id': row['track_id'],
                'class_name': row['class_name'],
                'first_frame': row['frame_idx'],
                'last_frame': row['frame_idx'],
                'detection_count': 1,
                'max_confidence': row['confidence']
            }
        elif (row['track_id'] == current_action['track_id'] and
              row['class_name'] == current_action['class_name'] and
              row['frame_idx'] - current_action['last_frame'] <= max_frame_gap):
            # Same action continues
            current_action['last_frame'] = row['frame_idx']
            current_action['detection_count'] += 1
            current_action['max_confidence'] = max(
                current_action['max_confidence'], 
                row['confidence']
            )
        else:
            # New action - save current and start new
            unique_actions.append(current_action)
            current_action = {
                'track_id': row['track_id'],
                'class_name': row['class_name'],
                'first_frame': row['frame_idx'],
                'last_frame': row['frame_idx'],
                'detection_count': 1,
                'max_confidence': row['confidence']
            }
    
    # Add last action
    if current_action is not None:
        unique_actions.append(current_action)
    
    return pd.DataFrame(unique_actions)


@dataclass
class PlayerStats:
    """Statistics for a single player."""
    
    track_id: str
    tiempo_visible_s: float
    tiempo_posesion_s: float
    tiros_3: int
    layups: int
    first_frame: int
    last_frame: int
    total_frames: int


def calculate_player_stats(
    tracked_df: pd.DataFrame,
    raw_df: pd.DataFrame,
    video_fps: float,
    iou_threshold: float = 0.3,
    max_frame_gap: int = 10
) -> pd.DataFrame:
    """
    Calculate comprehensive player statistics.
    
    Args:
        tracked_df: Tracked detections DataFrame
        raw_df: Raw detections DataFrame (for action classes)
        video_fps: Video frames per second
        iou_threshold: IoU threshold for action association
        max_frame_gap: Max gap for action deduplication
    
    Returns:
        DataFrame with player statistics
    """
    # 1. Time metrics from tracked detections
    time_metrics = tracked_df.groupby('track_id').agg({
        'frame_idx': ['min', 'max', 'count'],
        'timestamp_s': ['min', 'max']
    }).reset_index()
    
    time_metrics.columns = [
        'track_id', 'first_frame', 'last_frame', 'total_frames',
        'first_timestamp', 'last_timestamp'
    ]
    time_metrics['tiempo_visible_s'] = (
        time_metrics['last_timestamp'] - time_metrics['first_timestamp']
    ).round(2)
    
    # 2. Associate actions with tracks
    actions_with_tracks = associate_actions_with_tracks(
        raw_df, tracked_df, iou_threshold
    )
    
    # Initialize action columns
    stats_df = time_metrics.copy()
    stats_df['tiros_3'] = 0
    stats_df['layups'] = 0
    stats_df['tiempo_posesion_s'] = 0.0
    
    if len(actions_with_tracks) > 0:
        # Deduplicate consecutive actions
        unique_actions = deduplicate_consecutive_actions(
            actions_with_tracks, max_frame_gap
        )
        
        print(f"\n📊 Unique actions after grouping:")
        for cls in unique_actions['class_name'].unique():
            count = len(unique_actions[unique_actions['class_name'] == cls])
            print(f"   {cls}: {count}")
        
        # Count actions per track
        for track_id in stats_df['track_id'].unique():
            track_actions = unique_actions[unique_actions['track_id'] == track_id]
            
            # Jump shots (3-pointers)
            shots = len(track_actions[
                track_actions['class_name'] == 'player-jump-shot'
            ])
            stats_df.loc[stats_df['track_id'] == track_id, 'tiros_3'] = shots
            
            # Layups/dunks
            layups = len(track_actions[
                track_actions['class_name'] == 'player-layup-dunk'
            ])
            stats_df.loc[stats_df['track_id'] == track_id, 'layups'] = layups
            
            # Possession time
            possessions = track_actions[
                track_actions['class_name'] == 'player-in-possession'
            ]
            if len(possessions) > 0:
                duration_frames = (
                    possessions['last_frame'] - possessions['first_frame'] + 1
                ).sum()
                duration_s = duration_frames / video_fps
                stats_df.loc[
                    stats_df['track_id'] == track_id, 'tiempo_posesion_s'
                ] = round(duration_s, 2)
    
    # Select final columns
    final_columns = [
        'track_id', 'tiempo_visible_s', 'tiempo_posesion_s', 
        'tiros_3', 'layups'
    ]
    stats_df = stats_df[final_columns].sort_values('track_id').reset_index(drop=True)
    
    # Convert to int
    stats_df['tiros_3'] = stats_df['tiros_3'].astype(int)
    stats_df['layups'] = stats_df['layups'].astype(int)
    
    return stats_df


def save_stats(stats_df: pd.DataFrame, output_path: str | Path):
    """Save statistics to CSV file."""
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    stats_df.to_csv(output_path, index=False)
    
    print(f"✓ Statistics saved: {output_path}")
    print(f"   Players: {len(stats_df)}")
    print(f"   Total 3-pointers: {stats_df['tiros_3'].sum()}")
    print(f"   Total layups: {stats_df['layups'].sum()}")


def print_stats_summary(stats_df: pd.DataFrame):
    """Print a formatted summary of player statistics."""
    print("\n" + "="*60)
    print("📊 PLAYER STATISTICS SUMMARY")
    print("="*60)
    print(stats_df.to_string(index=False))
    print("\n" + "-"*60)
    print(f"Total players: {len(stats_df)}")
    print(f"Total 3-point attempts: {stats_df['tiros_3'].sum()}")
    print(f"Total layup/dunk attempts: {stats_df['layups'].sum()}")
    print(f"Total possession time: {stats_df['tiempo_posesion_s'].sum():.2f}s")
    print("="*60)
