"""
Rail Incident Analyst Agent
Classifies transit incidents and generates corrective action recommendations
using the Anthropic API with an agentic analysis loop.
"""

import os
import json
import time
import logging
from typing import Optional
import anthropic

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are a rail transit safety analyst AI agent with deep expertise in urban rail systems.
Your job is to analyze incident reports from a transit authority and produce structured, actionable assessments.

For each incident, you must return ONLY a valid JSON object with exactly this structure:
{
  "incident_id": "<string>",
  "severity": "<Critical|High|Medium|Low>",
  "category": "<Signal Failure|Door/Mechanical|Safety/Security|Infrastructure|Passenger Safety|Power Systems|Track Integrity|Crowding|ATC/Comms|Other>",
  "affected_system": "<string describing the primary system affected>",
  "root_cause_hypothesis": "<string, 1-2 sentences>",
  "immediate_action": "<string, what should happen RIGHT NOW>",
  "corrective_action": "<string, longer-term fix or prevention measure>",
  "recurrence_risk": "<High|Medium|Low>",
  "estimated_resolution_time": "<string e.g. '30 minutes', '2 hours', 'Next maintenance window'>",
  "flag_for_safety_review": <true|false>
}

Severity definitions:
- Critical: Immediate risk to passenger/staff safety, major service disruption
- High: Significant service impact or safety concern requiring urgent attention
- Medium: Moderate impact, requires attention within hours
- Low: Minor issue, can be addressed during normal operations

Return ONLY the JSON object. No preamble, no explanation, no markdown fences."""


class RailIncidentAgent:
    """Agentic AI analyst that processes rail incident reports."""

    def __init__(self, api_key: Optional[str] = None, model: str = "claude-sonnet-4-6"):
        self.client = anthropic.Anthropic(api_key=api_key or os.environ.get("ANTHROPIC_API_KEY"))
        self.model = model
        self.analysis_count = 0
        self.error_count = 0

    def analyze_incident(self, incident: dict, retry: int = 2) -> Optional[dict]:
        """
        Send a single incident to the Claude API for analysis.
        Returns structured analysis dict or None on failure.
        """
        prompt = f"""Analyze this rail transit incident report and return a JSON assessment:

Incident ID: {incident['incident_id']}
Timestamp: {incident['timestamp']}
Line: {incident['line']}
Location: {incident['location']}
Reported By: {incident['reported_by']}
Description: {incident['description']}"""

        for attempt in range(retry + 1):
            try:
                response = self.client.messages.create(
                    model=self.model,
                    max_tokens=600,
                    system=SYSTEM_PROMPT,
                    messages=[{"role": "user", "content": prompt}]
                )

                raw_text = response.content[0].text.strip()

                # Strip markdown fences if model adds them despite instructions
                if raw_text.startswith("```"):
                    raw_text = raw_text.split("```")[1]
                    if raw_text.startswith("json"):
                        raw_text = raw_text[4:]
                    raw_text = raw_text.strip()

                result = json.loads(raw_text)
                result["incident_id"] = incident["incident_id"]  # enforce correct ID
                self.analysis_count += 1
                logger.info(f"✓ Analyzed {incident['incident_id']} → {result['severity']} | {result['category']}")
                return result

            except json.JSONDecodeError as e:
                logger.warning(f"JSON parse error on {incident['incident_id']} (attempt {attempt+1}): {e}")
                if attempt == retry:
                    self.error_count += 1
                    return self._fallback_result(incident, str(e))
                time.sleep(1)

            except anthropic.APIError as e:
                logger.error(f"API error on {incident['incident_id']}: {e}")
                if attempt == retry:
                    self.error_count += 1
                    return self._fallback_result(incident, str(e))
                time.sleep(2)

    def analyze_batch(self, incidents: list[dict], delay: float = 0.5) -> list[dict]:
        """
        Process a list of incidents sequentially with a small delay
        to respect API rate limits.
        """
        results = []
        total = len(incidents)

        print(f"\n🚉 Rail Incident Analyst Agent starting — {total} incidents to process\n")
        print("-" * 60)

        for i, incident in enumerate(incidents, 1):
            print(f"[{i}/{total}] Analyzing {incident['incident_id']}...", end=" ", flush=True)
            result = self.analyze_incident(incident)
            if result:
                results.append(result)
                print(f"{result['severity']} | {result['category']}")
            else:
                print("FAILED")

            if i < total:
                time.sleep(delay)

        print("-" * 60)
        print(f"\n✅ Complete: {self.analysis_count} analyzed, {self.error_count} errors\n")
        return results

    def _fallback_result(self, incident: dict, error: str) -> dict:
        """Return a placeholder result when analysis fails."""
        return {
            "incident_id": incident["incident_id"],
            "severity": "Unknown",
            "category": "Other",
            "affected_system": "Unknown",
            "root_cause_hypothesis": "Analysis failed — manual review required.",
            "immediate_action": "Escalate to operations supervisor.",
            "corrective_action": "Manual investigation required.",
            "recurrence_risk": "Unknown",
            "estimated_resolution_time": "Unknown",
            "flag_for_safety_review": True,
            "_error": error
        }
