"""
Database and data persistence utilities.

Uses JSON files for simplicity. Can be upgraded to SQLite/PostgreSQL later.
"""

import json
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Optional
import pandas as pd

# Database directory
DB_DIR = Path(__file__).parent.parent.parent / "data" / "analyses"
DB_DIR.mkdir(parents=True, exist_ok=True)

# Metadata file
METADATA_FILE = DB_DIR / "metadata.json"


def load_metadata() -> Dict:
    """Load analyses metadata."""
    if METADATA_FILE.exists():
        with open(METADATA_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {"analyses": [], "calibrations": {}}


def save_metadata(metadata: Dict):
    """Save analyses metadata."""
    with open(METADATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(metadata, f, indent=2, ensure_ascii=False)


def get_recent_analyses(limit: int = 10) -> List[Dict]:
    """Get recent analyses sorted by date."""
    metadata = load_metadata()
    analyses = metadata.get("analyses", [])

    # Sort by date descending
    analyses.sort(key=lambda x: x.get('date', ''), reverse=True)

    return analyses[:limit]


def get_analysis_by_id(analysis_id: str) -> Optional[Dict]:
    """Get analysis by ID."""
    metadata = load_metadata()
    for analysis in metadata.get("analyses", []):
        if analysis['id'] == analysis_id:
            return analysis
    return None


def create_analysis(
    name: str,
    video_path: str,
    date: str,
    venue: str,
    category: str = "Primer Equipo",
    competition: str = "Liga ACB"
) -> str:
    """Create new analysis entry."""
    import uuid

    metadata = load_metadata()

    analysis_id = str(uuid.uuid4())[:8]

    analysis = {
        "id": analysis_id,
        "name": name,
        "date": date,
        "venue": venue,
        "category": category,
        "competition": competition,
        "video_path": video_path,
        "status": "pending",
        "created_at": datetime.now().isoformat(),
        "duration": "00:00:00",
        "players": 0,
        "shots": 0,
        "results_path": None
    }

    metadata["analyses"].append(analysis)
    save_metadata(metadata)

    return analysis_id


def update_analysis(analysis_id: str, updates: Dict):
    """Update analysis metadata."""
    metadata = load_metadata()

    for analysis in metadata["analyses"]:
        if analysis['id'] == analysis_id:
            analysis.update(updates)
            break

    save_metadata(metadata)


def delete_analysis(analysis_id: str):
    """Delete analysis."""
    metadata = load_metadata()

    metadata["analyses"] = [
        a for a in metadata["analyses"]
        if a['id'] != analysis_id
    ]

    save_metadata(metadata)

    # Delete associated files
    analysis_dir = DB_DIR / analysis_id
    if analysis_dir.exists():
        import shutil
        shutil.rmtree(analysis_dir)


def get_analysis_count() -> int:
    """Get total number of analyses."""
    metadata = load_metadata()
    return len(metadata.get("analyses", []))


def get_total_video_size() -> float:
    """Get total size of all videos in GB."""
    metadata = load_metadata()
    total_bytes = 0

    for analysis in metadata.get("analyses", []):
        video_path = Path(analysis.get('video_path', ''))
        if video_path.exists():
            total_bytes += video_path.stat().st_size

    return total_bytes / (1024 ** 3)  # Convert to GB


def get_total_processing_time() -> float:
    """Get total processing time in hours."""
    metadata = load_metadata()
    total_seconds = 0

    for analysis in metadata.get("analyses", []):
        processing_time = analysis.get('processing_time_seconds', 0)
        total_seconds += processing_time

    return total_seconds / 3600  # Convert to hours


def get_analyses_this_week() -> int:
    """Get number of analyses created this week."""
    from datetime import datetime, timedelta

    metadata = load_metadata()
    week_ago = datetime.now() - timedelta(days=7)

    count = 0
    for analysis in metadata.get("analyses", []):
        created_at = datetime.fromisoformat(analysis['created_at'])
        if created_at >= week_ago:
            count += 1

    return count


def save_calibration(venue: str, calibration_data: Dict):
    """Save calibration for a venue."""
    metadata = load_metadata()

    if "calibrations" not in metadata:
        metadata["calibrations"] = {}

    metadata["calibrations"][venue] = {
        **calibration_data,
        "updated_at": datetime.now().isoformat()
    }

    save_metadata(metadata)


def get_calibration(venue: str) -> Optional[Dict]:
    """Get calibration for a venue."""
    metadata = load_metadata()
    return metadata.get("calibrations", {}).get(venue)


def list_venues() -> List[str]:
    """List all venues with calibrations."""
    metadata = load_metadata()
    return list(metadata.get("calibrations", {}).keys())
