"""
Data loading and preprocessing for incident reports.
Uses pandas for CSV ingestion and basic validation.
"""

import pandas as pd
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

REQUIRED_COLUMNS = {"incident_id", "timestamp", "line", "location", "reported_by", "description"}


def load_incidents(csv_path: str) -> list[dict]:
    """
    Load and validate incident reports from a CSV file.
    Returns a list of incident dicts ready for agent processing.
    """
    path = Path(csv_path)
    if not path.exists():
        raise FileNotFoundError(f"Incident file not found: {csv_path}")

    df = pd.read_csv(path)

    # Validate required columns
    missing = REQUIRED_COLUMNS - set(df.columns)
    if missing:
        raise ValueError(f"CSV is missing required columns: {missing}")

    # Basic cleaning
    df["timestamp"] = pd.to_datetime(df["timestamp"])
    df = df.dropna(subset=["incident_id", "description"])
    df = df.drop_duplicates(subset=["incident_id"])
    df = df.sort_values("timestamp")

    logger.info(f"Loaded {len(df)} incidents from {path.name}")
    return df.to_dict(orient="records")


def get_summary_stats(df: pd.DataFrame) -> dict:
    """Compute basic summary statistics on the raw incident data."""
    return {
        "total_incidents": len(df),
        "date_range": {
            "from": str(df["timestamp"].min()),
            "to": str(df["timestamp"].max())
        },
        "incidents_by_line": df["line"].value_counts().to_dict(),
        "incidents_by_reporter": df["reported_by"].value_counts().to_dict()
    }
