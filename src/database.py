"""
PostgreSQL storage module.
Persists incident analyses to a database for historical tracking and querying.
"""

import json
import logging
import os
from datetime import datetime
from typing import Optional

import psycopg2
from psycopg2.extras import execute_values

logger = logging.getLogger(__name__)


def get_connection(dsn: Optional[str] = None):
    """Create a PostgreSQL connection using DSN or environment variables."""
    dsn = dsn or os.environ.get("DATABASE_URL", "postgresql://rail:rail@db:5432/raildb")
    return psycopg2.connect(dsn)


def init_db(conn):
    """Create the incidents table if it doesn't exist."""
    with conn.cursor() as cur:
        cur.execute("""
            CREATE TABLE IF NOT EXISTS incident_analyses (
                id SERIAL PRIMARY KEY,
                incident_id VARCHAR(20) UNIQUE NOT NULL,
                severity VARCHAR(20),
                category VARCHAR(60),
                affected_system TEXT,
                root_cause_hypothesis TEXT,
                immediate_action TEXT,
                corrective_action TEXT,
                recurrence_risk VARCHAR(10),
                estimated_resolution_time VARCHAR(60),
                flag_for_safety_review BOOLEAN DEFAULT FALSE,
                raw_analysis JSONB,
                analyzed_at TIMESTAMP DEFAULT NOW()
            );
        """)
        cur.execute("""
            CREATE INDEX IF NOT EXISTS idx_severity ON incident_analyses(severity);
            CREATE INDEX IF NOT EXISTS idx_category ON incident_analyses(category);
            CREATE INDEX IF NOT EXISTS idx_safety_flag ON incident_analyses(flag_for_safety_review);
        """)  # noqa: E501 (splitting would need multi-statement handling)
    conn.commit()
    logger.info("Database initialized.")


def upsert_analyses(conn, analyses: list[dict]):
    """Insert or update analysis records (upsert on incident_id)."""
    if not analyses:
        return

    rows = [
        (
            a["incident_id"],
            a.get("severity"),
            a.get("category"),
            a.get("affected_system"),
            a.get("root_cause_hypothesis"),
            a.get("immediate_action"),
            a.get("corrective_action"),
            a.get("recurrence_risk"),
            a.get("estimated_resolution_time"),
            a.get("flag_for_safety_review", False),
            json.dumps(a),
            datetime.utcnow()
        )
        for a in analyses
    ]

    with conn.cursor() as cur:
        execute_values(cur, """
            INSERT INTO incident_analyses (
                incident_id, severity, category, affected_system,
                root_cause_hypothesis, immediate_action, corrective_action,
                recurrence_risk, estimated_resolution_time, flag_for_safety_review,
                raw_analysis, analyzed_at
            ) VALUES %s
            ON CONFLICT (incident_id) DO UPDATE SET
                severity = EXCLUDED.severity,
                category = EXCLUDED.category,
                affected_system = EXCLUDED.affected_system,
                root_cause_hypothesis = EXCLUDED.root_cause_hypothesis,
                immediate_action = EXCLUDED.immediate_action,
                corrective_action = EXCLUDED.corrective_action,
                recurrence_risk = EXCLUDED.recurrence_risk,
                estimated_resolution_time = EXCLUDED.estimated_resolution_time,
                flag_for_safety_review = EXCLUDED.flag_for_safety_review,
                raw_analysis = EXCLUDED.raw_analysis,
                analyzed_at = EXCLUDED.analyzed_at
        """, rows)
    conn.commit()
    logger.info(f"Upserted {len(rows)} records to database.")


def query_by_severity(conn, severity: str) -> list[dict]:
    """Fetch all incidents matching a given severity level."""
    with conn.cursor() as cur:
        cur.execute(
            "SELECT incident_id, category, affected_system, corrective_action "
            "FROM incident_analyses WHERE severity = %s ORDER BY analyzed_at DESC",
            (severity,)
        )
        cols = [desc[0] for desc in cur.description]
        return [dict(zip(cols, row)) for row in cur.fetchall()]


def query_safety_flags(conn) -> list[dict]:
    """Fetch all incidents flagged for safety review."""
    with conn.cursor() as cur:
        cur.execute(
            "SELECT incident_id, severity, category, immediate_action "
            "FROM incident_analyses WHERE flag_for_safety_review = TRUE ORDER BY severity"
        )
        cols = [desc[0] for desc in cur.description]
        return [dict(zip(cols, row)) for row in cur.fetchall()]
