"""
Example: Using Advanced Statistics

This script demonstrates how to use the advanced statistics calculator.
"""

import sys
from pathlib import Path

# Add APP to path
app_dir = Path(__file__).parent.parent / "APP"
sys.path.insert(0, str(app_dir))

from APP.pipeline import create_pipeline
from APP.stats.advanced_calculator import (
    calculate_advanced_player_stats,
    export_advanced_stats_to_csv,
    print_advanced_stats_summary
)
import pandas as pd


def main():
    """
    Example workflow for calculating advanced statistics.
    """

    print("="*60)
    print("SASKI Analytics - Advanced Statistics Example")
    print("="*60)

    # Option 1: From existing analysis results
    # =========================================

    video_stem = "game_example"  # Change to your video name

    # Load existing CSVs
    tracked_path = Path(f"detections/{video_stem}_tracked.csv")
    raw_path = Path(f"detections/{video_stem}_raw.csv")

    if not tracked_path.exists() or not raw_path.exists():
        print("\n❌ Detection files not found!")
        print(f"   Looking for:")
        print(f"   - {tracked_path}")
        print(f"   - {raw_path}")
        print("\n💡 Run the pipeline first:")
        print(f"   python -m APP.main analyze videos/source/{video_stem}.mp4")
        return

    print(f"\n✅ Loading detection data...")
    tracked_df = pd.read_csv(tracked_path)
    raw_df = pd.read_csv(raw_path)

    # Get video FPS (or use default)
    from APP.utils.video import VideoInfo
    video_path = Path(f"videos/source/{video_stem}.mp4")

    if video_path.exists():
        video_info = VideoInfo.from_path(video_path)
        video_fps = video_info.fps
    else:
        video_fps = 30.0  # Default
        print(f"⚠️  Video not found, using default FPS: {video_fps}")

    print(f"   FPS: {video_fps}")
    print(f"   Tracked detections: {len(tracked_df)}")
    print(f"   Raw detections: {len(raw_df)}")

    # Calculate advanced stats
    # ========================

    print("\n" + "="*60)
    print("CALCULATING ADVANCED STATISTICS")
    print("="*60)

    advanced_stats = calculate_advanced_player_stats(
        tracked_df=tracked_df,
        raw_df=raw_df,
        video_fps=video_fps,
        temporal_window=30  # 1 second at 30fps
    )

    # Print summary
    print_advanced_stats_summary(advanced_stats)

    # Export to CSV
    output_path = Path(f"results/{video_stem}_advanced_stats.csv")
    df = export_advanced_stats_to_csv(advanced_stats, output_path)

    print("\n" + "="*60)
    print("RESULTS COMPARISON")
    print("="*60)

    # Compare basic vs advanced
    basic_path = Path(f"results/{video_stem}_stats.csv")

    if basic_path.exists():
        basic_df = pd.read_csv(basic_path)

        print("\nBASIC STATS (old):")
        print(basic_df.to_string(index=False))

        print("\nADVANCED STATS (new):")
        print(df.to_string(index=False))

        print("\n📊 NEW METRICS ADDED:")
        new_columns = set(df.columns) - set(basic_df.columns)
        print(f"   {', '.join(sorted(new_columns))}")

    # Highlight best performers
    print("\n" + "="*60)
    print("🏆 TOP PERFORMERS")
    print("="*60)

    if len(advanced_stats) > 0:
        # Best scorer
        best_scorer = max(advanced_stats, key=lambda x: x.shooting.estimated_points)
        print(f"\n🎯 Best Scorer: {best_scorer.track_id}")
        print(f"   Points: {best_scorer.shooting.estimated_points}")
        print(f"   FG%: {best_scorer.shooting.fg_pct:.1f}%")

        # Best 3-point shooter
        three_shooters = [s for s in advanced_stats if s.shooting.jump_shot_attempts >= 3]
        if three_shooters:
            best_3pt = max(three_shooters, key=lambda x: x.shooting.jump_shot_pct)
            print(f"\n🎯 Best 3PT Shooter: {best_3pt.track_id}")
            print(f"   3PT: {best_3pt.shooting.jump_shot_makes}/{best_3pt.shooting.jump_shot_attempts}")
            print(f"   3P%: {best_3pt.shooting.jump_shot_pct:.1f}%")

        # Most efficient (highest PER)
        if best_scorer.player_efficiency_rating:
            best_per = max(advanced_stats, key=lambda x: x.player_efficiency_rating or 0)
            print(f"\n⚡ Most Efficient (PER): {best_per.track_id}")
            print(f"   PER: {best_per.player_efficiency_rating:.1f}")
            print(f"   TS%: {best_per.true_shooting_pct:.1f}%")

        # Best defender
        defenders = [s for s in advanced_stats if s.defense.defensive_actions > 0]
        if defenders:
            best_defender = max(defenders, key=lambda x: x.defense.defensive_actions)
            print(f"\n🛡️ Best Defender: {best_defender.track_id}")
            print(f"   Blocks: {best_defender.defense.blocks}")
            print(f"   Steals: {best_defender.defense.steals}")

    print("\n" + "="*60)
    print("✅ DONE!")
    print("="*60)
    print(f"\nAdvanced stats saved to: {output_path}")
    print("\n💡 Next steps:")
    print("   - Compare with official game stats")
    print("   - Generate shot charts by zone (Level 2)")
    print("   - Calculate movement stats (Level 2)")


if __name__ == "__main__":
    main()
