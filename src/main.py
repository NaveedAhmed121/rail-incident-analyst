"""
Rail Incident Analyst Agent — Main Entry Point
Usage:
    python src/main.py [--csv PATH] [--no-db] [--limit N]
"""

import argparse
import logging
import os
import sys

from agent import RailIncidentAgent
from data_loader import load_incidents
from reporter import (
    compute_analytics,
    print_console_report,
    save_json_report,
    save_text_report,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
    datefmt="%H:%M:%S"
)
logger = logging.getLogger(__name__)


def parse_args():
    parser = argparse.ArgumentParser(description="Rail Incident Analyst Agent")
    parser.add_argument(
        "--csv",
        default="data/incidents.csv",
        help="Path to incident reports CSV (default: data/incidents.csv)"
    )
    parser.add_argument(
        "--no-db",
        action="store_true",
        help="Skip PostgreSQL storage (useful for local runs without Docker)"
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Limit number of incidents to analyze (useful for testing)"
    )
    return parser.parse_args()


def main():
    args = parse_args()

    # Check for API key
    if not os.environ.get("ANTHROPIC_API_KEY"):
        logger.error("ANTHROPIC_API_KEY environment variable is not set.")
        sys.exit(1)

    # Load incidents
    try:
        incidents = load_incidents(args.csv)
    except (FileNotFoundError, ValueError) as e:
        logger.error(f"Failed to load incidents: {e}")
        sys.exit(1)

    if args.limit:
        incidents = incidents[:args.limit]
        logger.info(f"Limiting to {args.limit} incidents for this run.")

    # Run agent
    agent = RailIncidentAgent()
    analyses = agent.analyze_batch(incidents, delay=0.3)

    if not analyses:
        logger.error("No analyses produced. Check API key and input data.")
        sys.exit(1)

    # Compute analytics
    analytics = compute_analytics(analyses)

    # Console report
    print_console_report(analyses, analytics)

    # Save reports
    save_json_report(analyses, analytics, "data/output/report.json")
    save_text_report(analyses, analytics, "data/output/report.txt")

    # Database storage (optional)
    if not args.no_db:
        try:
            from database import get_connection, init_db, upsert_analyses
            conn = get_connection()
            init_db(conn)
            upsert_analyses(conn, analyses)
            conn.close()
            logger.info("Results stored in PostgreSQL.")
        except Exception as e:
            logger.warning(f"Database storage skipped: {e}")
            logger.info("Run with --no-db to suppress this warning, or ensure PostgreSQL is running via Docker.")

    logger.info("Done.")


if __name__ == "__main__":
    main()
