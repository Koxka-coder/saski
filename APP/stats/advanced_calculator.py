"""
Advanced basketball statistics calculator.

This module implements 3 levels of advanced statistics:
- Level 1: Basic Advanced (shooting efficiency, defense)
- Level 2: Spatial (movement, shot zones - requires homography)
- Level 3: NBA-style analytics (PER, TS%, etc.)

Author: SASKI Analytics
Version: 2.0
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
import numpy as np
import pandas as pd
from pathlib import Path


# ============================================================================
# DATA CLASSES
# ============================================================================

@dataclass
class ShootingStats:
    """Shooting statistics with make/miss tracking."""

    jump_shot_attempts: int = 0
    jump_shot_makes: int = 0
    jump_shot_misses: int = 0

    layup_attempts: int = 0
    layup_makes: int = 0
    layup_misses: int = 0

    @property
    def jump_shot_pct(self) -> float:
        """3-point shooting percentage."""
        if self.jump_shot_attempts == 0:
            return 0.0
        return (self.jump_shot_makes / self.jump_shot_attempts) * 100

    @property
    def layup_pct(self) -> float:
        """Layup/dunk shooting percentage."""
        if self.layup_attempts == 0:
            return 0.0
        return (self.layup_makes / self.layup_attempts) * 100

    @property
    def total_fga(self) -> int:
        """Total field goal attempts."""
        return self.jump_shot_attempts + self.layup_attempts

    @property
    def total_fgm(self) -> int:
        """Total field goals made."""
        return self.jump_shot_makes + self.layup_makes

    @property
    def fg_pct(self) -> float:
        """Overall field goal percentage."""
        if self.total_fga == 0:
            return 0.0
        return (self.total_fgm / self.total_fga) * 100

    @property
    def estimated_points(self) -> int:
        """Estimated points scored (without free throws)."""
        return (self.jump_shot_makes * 3) + (self.layup_makes * 2)

    def to_dict(self) -> dict:
        """Convert to dictionary for export."""
        return {
            '3pa': self.jump_shot_attempts,
            '3pm': self.jump_shot_makes,
            '3p_pct': round(self.jump_shot_pct, 1),
            'layup_a': self.layup_attempts,
            'layup_m': self.layup_makes,
            'layup_pct': round(self.layup_pct, 1),
            'fga': self.total_fga,
            'fgm': self.total_fgm,
            'fg_pct': round(self.fg_pct, 1),
            'points': self.estimated_points
        }


@dataclass
class DefensiveStats:
    """Defensive statistics."""

    blocks: int = 0
    steals: int = 0
    defensive_possessions: int = 0

    @property
    def defensive_actions(self) -> int:
        """Total defensive actions."""
        return self.blocks + self.steals

    def to_dict(self) -> dict:
        """Convert to dictionary for export."""
        return {
            'blocks': self.blocks,
            'steals': self.steals,
            'defensive_actions': self.defensive_actions
        }


@dataclass
class BallHandlingStats:
    """Ball handling statistics."""

    possession_time_s: float = 0.0
    possession_count: int = 0
    turnovers: int = 0

    @property
    def avg_possession_duration(self) -> float:
        """Average possession duration in seconds."""
        if self.possession_count == 0:
            return 0.0
        return self.possession_time_s / self.possession_count

    @property
    def turnover_rate(self) -> float:
        """Turnovers per 100 possessions."""
        if self.possession_count == 0:
            return 0.0
        return (self.turnovers / self.possession_count) * 100

    def to_dict(self) -> dict:
        """Convert to dictionary for export."""
        return {
            'possession_time_s': round(self.possession_time_s, 2),
            'possession_count': self.possession_count,
            'avg_possession_duration': round(self.avg_possession_duration, 2),
            'turnovers': self.turnovers,
            'turnover_rate': round(self.turnover_rate, 1)
        }


@dataclass
class AdvancedPlayerStats:
    """Complete advanced statistics for a player."""

    track_id: str
    time_on_court_s: float

    shooting: ShootingStats = field(default_factory=ShootingStats)
    defense: DefensiveStats = field(default_factory=DefensiveStats)
    ball_handling: BallHandlingStats = field(default_factory=BallHandlingStats)

    # Advanced metrics (Level 3)
    player_efficiency_rating: Optional[float] = None
    true_shooting_pct: Optional[float] = None
    usage_rate: Optional[float] = None

    def to_dict(self) -> dict:
        """Convert all stats to flat dictionary."""
        result = {
            'track_id': self.track_id,
            'time_on_court_s': round(self.time_on_court_s, 2),
        }

        # Add nested stats
        result.update(self.shooting.to_dict())
        result.update(self.defense.to_dict())
        result.update(self.ball_handling.to_dict())

        # Add advanced metrics
        if self.player_efficiency_rating is not None:
            result['per'] = round(self.player_efficiency_rating, 1)
        if self.true_shooting_pct is not None:
            result['ts_pct'] = round(self.true_shooting_pct, 1)
        if self.usage_rate is not None:
            result['usage_rate'] = round(self.usage_rate, 1)

        return result


# ============================================================================
# LEVEL 1: SHOOTING EFFICIENCY
# ============================================================================

def detect_makes_and_misses(
    raw_df: pd.DataFrame,
    shot_actions_df: pd.DataFrame,
    temporal_window: int = 30  # frames (~1 second at 30fps)
) -> pd.DataFrame:
    """
    Determine if a shot was made or missed.

    Logic:
    - For each shot (player-jump-shot or player-layup-dunk)
    - Look for 'ball-in-basket' in next N frames
    - If found → make
    - If not found → miss

    Args:
        raw_df: Raw detections with ball-in-basket
        shot_actions_df: Shot actions (jump-shot, layup) with columns:
                        [track_id, class_name, first_frame, last_frame]
        temporal_window: Frames to look ahead for basket detection

    Returns:
        DataFrame with columns [track_id, shot_type, made, frame_idx]
    """
    # Get all basket detections
    basket_detections = raw_df[
        raw_df['class_name'] == 'ball-in-basket'
    ]['frame_idx'].values

    print(f"\n🎯 Detecting shot results:")
    print(f"   Total shots to analyze: {len(shot_actions_df)}")
    print(f"   Ball-in-basket detections: {len(basket_detections)}")

    results = []

    for _, shot in shot_actions_df.iterrows():
        # Use middle of shot action as reference
        shot_frame = (shot['first_frame'] + shot['last_frame']) // 2
        shot_type = shot['class_name']
        track_id = shot['track_id']

        # Look for basket in temporal window after shot
        made = any(
            shot_frame < basket_frame <= shot_frame + temporal_window
            for basket_frame in basket_detections
        )

        results.append({
            'track_id': track_id,
            'shot_type': shot_type,
            'made': made,
            'frame_idx': shot_frame
        })

    results_df = pd.DataFrame(results)

    # Print summary
    if len(results_df) > 0:
        makes = results_df['made'].sum()
        attempts = len(results_df)
        print(f"   Shots made: {makes}/{attempts} ({100*makes/attempts:.1f}%)")

    return results_df


def calculate_shooting_stats(
    shot_results_df: pd.DataFrame,
    track_id: str
) -> ShootingStats:
    """Calculate shooting statistics for a player."""

    player_shots = shot_results_df[shot_results_df['track_id'] == track_id]

    stats = ShootingStats()

    # Jump shots (3-pointers)
    jump_shots = player_shots[player_shots['shot_type'] == 'player-jump-shot']
    stats.jump_shot_attempts = len(jump_shots)
    stats.jump_shot_makes = int(jump_shots['made'].sum())
    stats.jump_shot_misses = stats.jump_shot_attempts - stats.jump_shot_makes

    # Layups/dunks
    layups = player_shots[player_shots['shot_type'] == 'player-layup-dunk']
    stats.layup_attempts = len(layups)
    stats.layup_makes = int(layups['made'].sum())
    stats.layup_misses = stats.layup_attempts - stats.layup_makes

    return stats


# ============================================================================
# LEVEL 1: DEFENSE
# ============================================================================

def calculate_defensive_stats(
    unique_actions_df: pd.DataFrame,
    track_id: str
) -> DefensiveStats:
    """Calculate defensive statistics for a player."""

    player_actions = unique_actions_df[unique_actions_df['track_id'] == track_id]

    stats = DefensiveStats()

    # Blocks
    stats.blocks = len(player_actions[
        player_actions['class_name'] == 'player-shot-block'
    ])

    # Steals (TODO: requires possession change detection)
    # For now, set to 0
    stats.steals = 0

    return stats


# ============================================================================
# LEVEL 1: BALL HANDLING
# ============================================================================

def calculate_ball_handling_stats(
    unique_actions_df: pd.DataFrame,
    track_id: str,
    video_fps: float
) -> BallHandlingStats:
    """Calculate ball handling statistics for a player."""

    player_actions = unique_actions_df[unique_actions_df['track_id'] == track_id]

    stats = BallHandlingStats()

    # Possessions
    possessions = player_actions[
        player_actions['class_name'] == 'player-in-possession'
    ]

    stats.possession_count = len(possessions)

    if len(possessions) > 0:
        duration_frames = (
            possessions['last_frame'] - possessions['first_frame'] + 1
        ).sum()
        stats.possession_time_s = duration_frames / video_fps

    # Turnovers (TODO: requires complex logic)
    stats.turnovers = 0

    return stats


# ============================================================================
# LEVEL 3: ADVANCED METRICS
# ============================================================================

def calculate_player_efficiency_rating(
    shooting: ShootingStats,
    defense: DefensiveStats,
    time_on_court_s: float
) -> float:
    """
    Simplified Player Efficiency Rating (PER).

    Adapted formula for available data.
    Real PER uses rebounds, assists, etc. which we don't have yet.

    Formula:
    PER = (Points + Blocks - Missed Shots) / Minutes

    Returns:
        PER value (higher is better, NBA average ~15)
    """
    if time_on_court_s == 0:
        return 0.0

    minutes = time_on_court_s / 60

    # Positive contributions
    points = shooting.estimated_points
    blocks = defense.blocks

    # Negative contributions
    missed_shots = shooting.jump_shot_misses + shooting.layup_misses

    # Simplified PER
    per = (points + blocks - (missed_shots * 0.5)) / minutes

    return max(0.0, per)


def calculate_true_shooting_pct(shooting: ShootingStats) -> float:
    """
    True Shooting Percentage.

    TS% = Points / (2 × TSA)
    TSA = FGA + (0.44 × FTA)

    Without free throws data, we use just FGA.

    Returns:
        TS% value (percentage)
    """
    if shooting.total_fga == 0:
        return 0.0

    points = shooting.estimated_points
    tsa = 2 * shooting.total_fga  # True Shooting Attempts

    return (points / tsa) * 100


def calculate_usage_rate(
    ball_handling: BallHandlingStats,
    team_possessions: int
) -> float:
    """
    Usage Rate: percentage of team possessions used by player.

    USG% = (Player Possessions / Team Possessions) × 100

    Returns:
        Usage rate percentage
    """
    if team_possessions == 0:
        return 0.0

    return (ball_handling.possession_count / team_possessions) * 100


# ============================================================================
# MAIN CALCULATOR
# ============================================================================

def calculate_advanced_player_stats(
    tracked_df: pd.DataFrame,
    raw_df: pd.DataFrame,
    video_fps: float,
    temporal_window: int = 30
) -> List[AdvancedPlayerStats]:
    """
    Calculate complete advanced statistics for all players.

    This is the main entry point for advanced stats calculation.

    Args:
        tracked_df: Tracked detections DataFrame
        raw_df: Raw detections DataFrame (for actions and ball-in-basket)
        video_fps: Video frames per second
        temporal_window: Frames to look for basket after shot

    Returns:
        List of AdvancedPlayerStats objects
    """
    from .calculator import associate_actions_with_tracks, deduplicate_consecutive_actions

    print("\n" + "="*60)
    print("📊 CALCULATING ADVANCED STATISTICS")
    print("="*60)

    # Step 1: Associate actions with tracks
    print("\n1️⃣ Associating actions with tracks...")
    actions = associate_actions_with_tracks(raw_df, tracked_df)

    # Step 2: Deduplicate consecutive actions
    print("\n2️⃣ Grouping consecutive actions...")
    unique_actions = deduplicate_consecutive_actions(actions)

    # Step 3: Detect shot results (makes/misses)
    shot_actions = unique_actions[
        unique_actions['class_name'].isin(['player-jump-shot', 'player-layup-dunk'])
    ]

    shot_results = detect_makes_and_misses(raw_df, shot_actions, temporal_window)

    # Step 4: Calculate stats per player
    print("\n3️⃣ Calculating per-player statistics...")

    all_stats = []
    track_ids = tracked_df['track_id'].unique()

    # Calculate team possessions for usage rate
    team_possessions = len(unique_actions[
        unique_actions['class_name'] == 'player-in-possession'
    ])

    for track_id in track_ids:
        # Time on court
        player_frames = tracked_df[tracked_df['track_id'] == track_id]
        time_on_court = (
            player_frames['timestamp_s'].max() -
            player_frames['timestamp_s'].min()
        )

        # Level 1: Shooting
        shooting = calculate_shooting_stats(shot_results, track_id)

        # Level 1: Defense
        defense = calculate_defensive_stats(unique_actions, track_id)

        # Level 1: Ball Handling
        ball_handling = calculate_ball_handling_stats(
            unique_actions, track_id, video_fps
        )

        # Level 3: Advanced metrics
        per = calculate_player_efficiency_rating(shooting, defense, time_on_court)
        ts_pct = calculate_true_shooting_pct(shooting)
        usage = calculate_usage_rate(ball_handling, team_possessions)

        stats = AdvancedPlayerStats(
            track_id=track_id,
            time_on_court_s=time_on_court,
            shooting=shooting,
            defense=defense,
            ball_handling=ball_handling,
            player_efficiency_rating=per,
            true_shooting_pct=ts_pct,
            usage_rate=usage
        )

        all_stats.append(stats)

    print(f"\n✓ Calculated stats for {len(all_stats)} players")
    print("="*60)

    return all_stats


def export_advanced_stats_to_csv(
    stats: List[AdvancedPlayerStats],
    output_path: Path
):
    """Export advanced stats to CSV file."""

    # Convert to list of dicts
    data = [s.to_dict() for s in stats]

    # Create DataFrame
    df = pd.DataFrame(data)

    # Reorder columns for readability
    column_order = [
        'track_id', 'time_on_court_s',
        'fga', 'fgm', 'fg_pct',
        '3pa', '3pm', '3p_pct',
        'layup_a', 'layup_m', 'layup_pct',
        'points',
        'blocks', 'steals', 'defensive_actions',
        'possession_count', 'possession_time_s', 'avg_possession_duration',
        'per', 'ts_pct', 'usage_rate'
    ]

    # Select only columns that exist
    available_cols = [c for c in column_order if c in df.columns]
    df = df[available_cols]

    # Save
    output_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_path, index=False)

    print(f"\n✓ Advanced stats exported: {output_path}")

    return df


def print_advanced_stats_summary(stats: List[AdvancedPlayerStats]):
    """Print formatted summary of advanced statistics."""

    print("\n" + "="*80)
    print("📊 ADVANCED PLAYER STATISTICS SUMMARY")
    print("="*80)

    for player_stats in sorted(stats, key=lambda x: x.shooting.estimated_points, reverse=True):
        s = player_stats.shooting
        d = player_stats.defense

        print(f"\n{player_stats.track_id} - {player_stats.time_on_court_s/60:.1f} min on court")
        print(f"  SHOOTING:")
        print(f"    FG: {s.total_fgm}/{s.total_fga} ({s.fg_pct:.1f}%)")
        print(f"    3PT: {s.jump_shot_makes}/{s.jump_shot_attempts} ({s.jump_shot_pct:.1f}%)")
        print(f"    2PT: {s.layup_makes}/{s.layup_attempts} ({s.layup_pct:.1f}%)")
        print(f"    Points: {s.estimated_points} pts")

        if d.defensive_actions > 0:
            print(f"  DEFENSE:")
            print(f"    Blocks: {d.blocks}")
            print(f"    Steals: {d.steals}")

        if player_stats.player_efficiency_rating:
            print(f"  ADVANCED:")
            print(f"    PER: {player_stats.player_efficiency_rating:.1f}")
            print(f"    TS%: {player_stats.true_shooting_pct:.1f}%")
            print(f"    Usage: {player_stats.usage_rate:.1f}%")

    print("\n" + "="*80)

    # Team totals
    total_points = sum(s.shooting.estimated_points for s in stats)
    total_fga = sum(s.shooting.total_fga for s in stats)
    total_fgm = sum(s.shooting.total_fgm for s in stats)
    team_fg_pct = (total_fgm / total_fga * 100) if total_fga > 0 else 0

    print(f"\nTEAM TOTALS:")
    print(f"  Points: {total_points}")
    print(f"  FG: {total_fgm}/{total_fga} ({team_fg_pct:.1f}%)")
    print("="*80 + "\n")
