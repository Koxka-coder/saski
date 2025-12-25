"""Export utilities for analysis results."""

from pathlib import Path
import zipfile
import pandas as pd
from datetime import datetime


def export_analysis(analysis_id: str) -> Path:
    """
    Export analysis results to a ZIP file.

    Args:
        analysis_id: Analysis ID to export

    Returns:
        Path to exported ZIP file
    """
    from .database import get_analysis_by_id

    analysis = get_analysis_by_id(analysis_id)
    if not analysis:
        raise ValueError(f"Analysis {analysis_id} not found")

    # Create export directory
    export_dir = Path(__file__).parent.parent.parent / "exports"
    export_dir.mkdir(parents=True, exist_ok=True)

    # Create ZIP file
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    zip_path = export_dir / f"{analysis['name']}_{timestamp}.zip"

    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
        # Add CSV files
        results_path = Path(analysis.get('results_path', ''))
        if results_path.exists():
            for csv_file in results_path.glob("*.csv"):
                zipf.write(csv_file, arcname=f"csv/{csv_file.name}")

        # Add PNG charts
        if results_path.exists():
            for png_file in results_path.glob("*.png"):
                zipf.write(png_file, arcname=f"charts/{png_file.name}")

        # Add metadata JSON
        import json
        metadata_str = json.dumps(analysis, indent=2, ensure_ascii=False)
        zipf.writestr("metadata.json", metadata_str)

    return zip_path
