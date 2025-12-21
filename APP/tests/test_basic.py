"""
Basic tests for Saski Analytics pipeline.
"""

import sys
from pathlib import Path

# Add project root to path (parent of APP)
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))


def test_imports():
    """Test that all modules can be imported."""
    print("Testing imports...")
    
    try:
        from APP.config import PipelineConfig, get_config
        print("  ✓ config")
        
        from APP.utils import VideoInfo, get_frame_generator
        print("  ✓ utils")
        
        from APP.detection import Detector, Detection
        print("  ✓ detection")
        
        from APP.tracking import TrackerManager, SAM2Tracker
        print("  ✓ tracking")
        
        from APP.homography import HomographyCalibrator, CourtTransformer
        print("  ✓ homography")
        
        from APP.stats import calculate_player_stats
        print("  ✓ stats")
        
        from APP.visualization import VideoAnnotator, HeatmapGenerator
        print("  ✓ visualization")
        
        from APP.pipeline import BasketballPipeline, create_pipeline
        print("  ✓ pipeline")
        
        print("\n✅ All imports successful!")
        return True
        
    except ImportError as e:
        print(f"\n❌ Import error: {e}")
        return False


def test_config():
    """Test configuration initialization."""
    print("\nTesting configuration...")
    
    from APP.config import PipelineConfig, get_config
    
    config = get_config()
    
    assert config.detection.processing_fps == 10
    assert config.detection.confidence_threshold == 0.3
    assert config.tracking.skip_frames == 5
    assert config.homography.court_length_m == 28.0
    
    print("  ✓ Default values correct")
    
    # Test path creation
    config.paths.create_directories()
    assert config.paths.videos_source.exists()
    assert config.paths.results_dir.exists()
    
    print("  ✓ Directories created")
    print("\n✅ Configuration tests passed!")
    return True


def test_video_info():
    """Test video utilities (requires a test video)."""
    print("\nTesting video utilities...")
    
    from APP.utils.video import VideoInfo
    from APP.config import get_config
    
    config = get_config()
    videos = list(config.paths.videos_source.glob("*.mp4"))
    
    if not videos:
        print("  ⚠️ No test videos found, skipping video tests")
        return True
    
    video_path = videos[0]
    print(f"  Testing with: {video_path.name}")
    
    info = VideoInfo.from_path(video_path)
    
    assert info.width > 0
    assert info.height > 0
    assert info.fps > 0
    assert info.total_frames > 0
    
    print(f"  ✓ Video info: {info.width}x{info.height} @ {info.fps}fps")
    print("\n✅ Video utility tests passed!")
    return True


def test_court_drawing():
    """Test court drawing function."""
    print("\nTesting court drawing...")
    
    from APP.homography import draw_basketball_court
    import numpy as np
    
    court = draw_basketball_court(28, 15, 50)
    
    assert court.shape == (750, 1400, 3)  # 15*50 x 28*50 x 3
    assert court.dtype == np.uint8
    
    print("  ✓ Court image generated correctly")
    print("\n✅ Court drawing tests passed!")
    return True


def main():
    """Run all tests."""
    print("="*60)
    print("🧪 SASKI ANALYTICS - BASIC TESTS")
    print("="*60)
    
    tests = [
        test_imports,
        test_config,
        test_video_info,
        test_court_drawing,
    ]
    
    passed = 0
    failed = 0
    
    for test in tests:
        try:
            if test():
                passed += 1
            else:
                failed += 1
        except Exception as e:
            print(f"\n❌ Test failed with exception: {e}")
            failed += 1
    
    print("\n" + "="*60)
    print(f"Results: {passed} passed, {failed} failed")
    print("="*60)
    
    return failed == 0


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
