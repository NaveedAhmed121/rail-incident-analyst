"""
Report generation module.
Produces console summaries, JSON output, and a human-readable text report
from the agent's analysis results.
"""

import json
import logging
from collections import Counter
from datetime import datetime
from pathlib import Path

import pandas as pd

logger = logging.getLogger(__name__)

SEVERITY_ORDER = ["Critical", "High", "Medium", "Low", "Unknown"]
SEVERITY_EMOJI = {
    "Critical": "🔴",
    "High":     "🟠",
    "Medium":   "🟡",
    "Low":      "🟢",
    "Unknown":  "⚪"
}


def build_results_dataframe(analyses: list[dict], raw_incidents: list[dict]) -> pd.DataFrame:
    """Merge raw incident data with agent analyses into a single DataFrame."""
    raw_df = pd.DataFrame(raw_incidents)
    analysis_df = pd.DataFrame(analyses)
    merged = raw_df.merge(analysis_df, on="incident_id", how="left")
    return merged


def compute_analytics(analyses: list[dict]) -> dict:
    """Compute aggregate statistics across all analyzed incidents."""
    severities = Counter(a.get("severity", "Unknown") for a in analyses)
    categories = Counter(a.get("category", "Other") for a in analyses)
    recurrence = Counter(a.get("recurrence_risk", "Unknown") for a in analyses)
    safety_flags = sum(1 for a in analyses if a.get("flag_for_safety_review", False))

    return {
        "total_analyzed": len(analyses),
        "by_severity": dict(severities),
        "by_category": dict(categories),
        "by_recurrence_risk": dict(recurrence),
        "flagged_for_safety_review": safety_flags,
        "critical_incidents": [
            a["incident_id"] for a in analyses if a.get("severity") == "Critical"
        ],
        "high_recurrence_risk": [
            a["incident_id"] for a in analyses if a.get("recurrence_risk") == "High"
        ]
    }


def save_json_report(analyses: list[dict], analytics: dict, output_path: str):
    """Save full analysis results and summary to a JSON file."""
    report = {
        "generated_at": datetime.utcnow().isoformat() + "Z",
        "analytics": analytics,
        "incidents": analyses
    }
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w") as f:
        json.dump(report, f, indent=2, default=str)
    logger.info(f"JSON report saved to {output_path}")


def print_console_report(analyses: list[dict], analytics: dict):
    """Print a formatted summary report to the console."""
    print("\n" + "=" * 70)
    print("  RAIL INCIDENT ANALYSIS REPORT")
    print(f"  Generated: {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}")
    print("=" * 70)

    # Severity breakdown
    print("\n📊 SEVERITY BREAKDOWN")
    print("-" * 40)
    for sev in SEVERITY_ORDER:
        count = analytics["by_severity"].get(sev, 0)
        emoji = SEVERITY_EMOJI.get(sev, "⚪")
        bar = "█" * count
        print(f"  {emoji} {sev:<10} {count:>3}  {bar}")

    # Category breakdown
    print("\n🗂️  INCIDENTS BY CATEGORY")
    print("-" * 40)
    for cat, count in sorted(analytics["by_category"].items(), key=lambda x: -x[1]):
        print(f"  {'•'} {cat:<30} {count}")

    # Safety flags
    print(f"\n⚠️  Flagged for Safety Review: {analytics['flagged_for_safety_review']}")
    if analytics["critical_incidents"]:
        print(f"🚨 Critical Incidents: {', '.join(analytics['critical_incidents'])}")
    if analytics["high_recurrence_risk"]:
        print(f"🔁 High Recurrence Risk: {', '.join(analytics['high_recurrence_risk'])}")

    # Incident detail table
    print("\n\n📋 INCIDENT DETAIL SUMMARY")
    print("-" * 70)
    print(f"  {'ID':<12} {'SEV':<10} {'CATEGORY':<25} {'RECURRENCE':<10}")
    print("-" * 70)

    sorted_analyses = sorted(
        analyses,
        key=lambda a: SEVERITY_ORDER.index(a.get("severity", "Unknown"))
    )

    for a in sorted_analyses:
        emoji = SEVERITY_EMOJI.get(a.get("severity", "Unknown"), "⚪")
        print(
            f"  {a['incident_id']:<12} "
            f"{emoji}{a.get('severity', 'Unknown'):<9} "
            f"{a.get('category', 'Other'):<25} "
            f"{a.get('recurrence_risk', '?')}"
        )

    print("\n" + "=" * 70)
    print("  Full report saved to: data/output/report.json")
    print("=" * 70 + "\n")


def save_text_report(analyses: list[dict], analytics: dict, output_path: str):
    """Save a human-readable per-incident report as a .txt file."""
    lines = []
    lines.append("RAIL INCIDENT ANALYST — DETAILED REPORT")
    lines.append(f"Generated: {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}")
    lines.append("=" * 70)

    sorted_analyses = sorted(
        analyses,
        key=lambda a: SEVERITY_ORDER.index(a.get("severity", "Unknown"))
    )

    for a in sorted_analyses:
        lines.append(f"\n[ {a['incident_id']} ] — {a.get('severity', '?').upper()}")
        lines.append(f"  Category         : {a.get('category', '?')}")
        lines.append(f"  Affected System  : {a.get('affected_system', '?')}")
        lines.append(f"  Root Cause       : {a.get('root_cause_hypothesis', '?')}")
        lines.append(f"  Immediate Action : {a.get('immediate_action', '?')}")
        lines.append(f"  Corrective Action: {a.get('corrective_action', '?')}")
        lines.append(f"  Recurrence Risk  : {a.get('recurrence_risk', '?')}")
        lines.append(f"  Est. Resolution  : {a.get('estimated_resolution_time', '?')}")
        lines.append(f"  Safety Review    : {'YES ⚠️' if a.get('flag_for_safety_review') else 'No'}")
        lines.append("-" * 70)

    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w") as f:
        f.write("\n".join(lines))
    logger.info(f"Text report saved to {output_path}")
