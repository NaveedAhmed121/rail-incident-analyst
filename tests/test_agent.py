"""
Unit tests for the Rail Incident Analyst Agent.
Tests data loading, analytics computation, and agent fallback behaviour.
"""

import json
import os
import sys
import unittest
from unittest.mock import MagicMock, patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from agent import RailIncidentAgent
from data_loader import load_incidents
from reporter import compute_analytics


SAMPLE_INCIDENT = {
    "incident_id": "INC-001",
    "timestamp": "2024-11-01 08:23:00",
    "line": "Line 1",
    "location": "Bloor-Yonge Station",
    "reported_by": "Station Staff",
    "description": "Passenger reported smoke smell near the southbound platform."
}

SAMPLE_ANALYSIS = {
    "incident_id": "INC-001",
    "severity": "High",
    "category": "Safety/Security",
    "affected_system": "Ventilation",
    "root_cause_hypothesis": "Possible electrical issue or foreign material on track.",
    "immediate_action": "Evacuate platform and inspect ventilation system.",
    "corrective_action": "Full ventilation audit within 48 hours.",
    "recurrence_risk": "Medium",
    "estimated_resolution_time": "2 hours",
    "flag_for_safety_review": True
}


class TestDataLoader(unittest.TestCase):

    def test_load_valid_csv(self):
        csv_path = os.path.join(os.path.dirname(__file__), "..", "data", "incidents.csv")
        if os.path.exists(csv_path):
            incidents = load_incidents(csv_path)
            self.assertIsInstance(incidents, list)
            self.assertGreater(len(incidents), 0)
            self.assertIn("incident_id", incidents[0])

    def test_load_missing_file(self):
        from data_loader import load_incidents
        with self.assertRaises(FileNotFoundError):
            load_incidents("nonexistent.csv")


class TestReporter(unittest.TestCase):

    def test_compute_analytics_basic(self):
        analyses = [
            {**SAMPLE_ANALYSIS, "incident_id": "INC-001", "severity": "High", "recurrence_risk": "Medium"},
            {**SAMPLE_ANALYSIS, "incident_id": "INC-002", "severity": "Low", "recurrence_risk": "Low", "flag_for_safety_review": False},
            {**SAMPLE_ANALYSIS, "incident_id": "INC-003", "severity": "Critical", "recurrence_risk": "High"},
        ]
        analytics = compute_analytics(analyses)
        self.assertEqual(analytics["total_analyzed"], 3)
        self.assertEqual(analytics["flagged_for_safety_review"], 2)
        self.assertIn("INC-003", analytics["critical_incidents"])
        self.assertIn("INC-003", analytics["high_recurrence_risk"])

    def test_compute_analytics_empty(self):
        analytics = compute_analytics([])
        self.assertEqual(analytics["total_analyzed"], 0)
        self.assertEqual(analytics["flagged_for_safety_review"], 0)


class TestAgent(unittest.TestCase):

    @patch("agent.anthropic.Anthropic")
    def test_analyze_incident_success(self, mock_anthropic_class):
        """Test that a valid API response is correctly parsed."""
        mock_client = MagicMock()
        mock_anthropic_class.return_value = mock_client

        mock_response = MagicMock()
        mock_response.content = [MagicMock(text=json.dumps(SAMPLE_ANALYSIS))]
        mock_client.messages.create.return_value = mock_response

        agent = RailIncidentAgent(api_key="test-key")
        result = agent.analyze_incident(SAMPLE_INCIDENT)

        self.assertIsNotNone(result)
        self.assertEqual(result["incident_id"], "INC-001")
        self.assertEqual(result["severity"], "High")
        self.assertTrue(result["flag_for_safety_review"])

    @patch("agent.anthropic.Anthropic")
    def test_analyze_incident_json_error_returns_fallback(self, mock_anthropic_class):
        """Test that malformed JSON triggers fallback result."""
        mock_client = MagicMock()
        mock_anthropic_class.return_value = mock_client

        mock_response = MagicMock()
        mock_response.content = [MagicMock(text="This is not valid JSON at all.")]
        mock_client.messages.create.return_value = mock_response

        agent = RailIncidentAgent(api_key="test-key")
        result = agent.analyze_incident(SAMPLE_INCIDENT, retry=0)

        self.assertIsNotNone(result)
        self.assertEqual(result["severity"], "Unknown")
        self.assertTrue(result["flag_for_safety_review"])
        self.assertIn("_error", result)

    @patch("agent.anthropic.Anthropic")
    def test_analyze_incident_strips_markdown_fences(self, mock_anthropic_class):
        """Test that ```json fences are stripped before parsing."""
        mock_client = MagicMock()
        mock_anthropic_class.return_value = mock_client

        fenced_response = f"```json\n{json.dumps(SAMPLE_ANALYSIS)}\n```"
        mock_response = MagicMock()
        mock_response.content = [MagicMock(text=fenced_response)]
        mock_client.messages.create.return_value = mock_response

        agent = RailIncidentAgent(api_key="test-key")
        result = agent.analyze_incident(SAMPLE_INCIDENT)

        self.assertEqual(result["severity"], "High")


if __name__ == "__main__":
    unittest.main()
