# 🚉 Rail Incident Analyst Agent

An agentic AI system that ingests transit incident reports, classifies them by severity and type, and generates corrective action recommendations — powered by the Anthropic Claude API.

Built as a proof-of-concept for applying large language model-based agents to real-time, safety-critical transit operations.

---

## Demo

```
🚉 Rail Incident Analyst Agent starting — 20 incidents to process

[1/20] Analyzing INC-001... 🟠High | Safety/Security
[2/20] Analyzing INC-002... 🟡Medium | Door/Mechanical
[3/20] Analyzing INC-003... 🟠High | Signal Failure
...

======================================================================
  RAIL INCIDENT ANALYSIS REPORT
  Generated: 2024-11-04 21:00 UTC
======================================================================

📊 SEVERITY BREAKDOWN
----------------------------------------
  🔴 Critical      2  ██
  🟠 High          7  ███████
  🟡 Medium        8  ████████
  🟢 Low           3  ███

🗂️  INCIDENTS BY CATEGORY
----------------------------------------
  • Signal Failure                   4
  • Door/Mechanical                  3
  • Safety/Security                  3
  • Infrastructure                   3
  • Passenger Safety                 2
  • Power Systems                    2
  • Track Integrity                  1
  • ATC/Comms                        1
  • Crowding                         1

⚠️  Flagged for Safety Review: 9
🚨 Critical Incidents: INC-005, INC-019
🔁 High Recurrence Risk: INC-003, INC-011, INC-016
```

---

## Architecture

```
incidents.csv
     │
     ▼
data_loader.py          ← pandas ingestion + validation
     │
     ▼
agent.py                ← agentic analysis loop (Anthropic API)
     │
     ├──► reporter.py   ← console + JSON + text report generation
     │
     └──► database.py   ← PostgreSQL persistence (psycopg2)
```

Each incident is independently analyzed by a Claude-powered agent that applies a structured system prompt to produce consistent, schema-validated JSON output. Failed API calls fall back gracefully with manual escalation flags.

---

## Tech Stack

| Component | Technology |
|---|---|
| Language | Python 3.11 |
| AI Agent | Anthropic Claude API (`claude-sonnet-4-6`) |
| Data Processing | pandas, json |
| Database | PostgreSQL 15 (psycopg2) |
| Containerization | Docker + Docker Compose |
| Testing | unittest + unittest.mock |

---

## Getting Started

### Prerequisites

- Python 3.11+
- Docker & Docker Compose
- An [Anthropic API key](https://console.anthropic.com/)

### Local run (no Docker)

```bash
# Clone the repo
git clone https://github.com/NaveedAhmed121/rail-incident-analyst.git
cd rail-incident-analyst

# Install dependencies
pip install -r requirements.txt

# Set your API key
export ANTHROPIC_API_KEY=your_key_here

# Run the agent (skips DB)
python src/main.py --no-db

# Limit to first 5 incidents for a quick test
python src/main.py --no-db --limit 5
```

### Docker run (with PostgreSQL)

```bash
# Copy and fill in your API key
cp .env.example .env
# Edit .env: ANTHROPIC_API_KEY=your_key_here

# Build and run everything
docker compose up --build

# View stored results in PostgreSQL
docker compose exec db psql -U rail -d raildb \
  -c "SELECT incident_id, severity, category FROM incident_analyses ORDER BY severity;"
```

---

## Output

After a run, two files are written to `data/output/`:

| File | Description |
|---|---|
| `report.json` | Full machine-readable analysis + aggregate stats |
| `report.txt` | Human-readable per-incident detail report |

Example `report.json` structure:

```json
{
  "generated_at": "2024-11-04T21:00:00Z",
  "analytics": {
    "total_analyzed": 20,
    "by_severity": { "Critical": 2, "High": 7, "Medium": 8, "Low": 3 },
    "flagged_for_safety_review": 9,
    "critical_incidents": ["INC-005", "INC-019"]
  },
  "incidents": [
    {
      "incident_id": "INC-005",
      "severity": "Critical",
      "category": "Door/Mechanical",
      "affected_system": "Emergency Braking System",
      "root_cause_hypothesis": "Unexpected activation of emergency brakes may indicate a sensor fault or track obstruction.",
      "immediate_action": "Remove train from service immediately. Deploy replacement train.",
      "corrective_action": "Full brake system inspection and sensor calibration before return to service.",
      "recurrence_risk": "High",
      "estimated_resolution_time": "4-6 hours",
      "flag_for_safety_review": true
    }
  ]
}
```

---

## Running Tests

```bash
python -m pytest tests/ -v
# or
python -m unittest discover tests/
```

Tests cover:
- CSV loading and validation
- Analytics computation
- Agent JSON parsing (success path)
- Agent fallback behaviour on malformed responses
- Markdown fence stripping

---

## Extending the Project

Some directions this could grow:

- **Real-time ingestion** — Replace CSV with a Kafka consumer reading from live transit telemetry
- **MCP server** — Expose the agent as an MCP tool so other AI systems can query it
- **Alerting** — Email/Slack notifications when Critical severity is detected
- **Dashboard** — A Streamlit or React frontend visualizing severity trends over time
- **Multi-modal** — Feed CCTV image frames alongside text reports for visual context

---

## Project Structure

```
rail-incident-analyst/
├── src/
│   ├── main.py          # CLI entry point
│   ├── agent.py         # Core AI agent loop
│   ├── data_loader.py   # pandas CSV ingestion
│   ├── reporter.py      # Report generation
│   └── database.py      # PostgreSQL persistence
├── data/
│   ├── incidents.csv    # Sample incident reports
│   └── output/          # Generated reports (gitignored)
├── tests/
│   └── test_agent.py    # Unit tests
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── README.md
```

---

## Author

**Naveed Ahmed** — [github.com/NaveedAhmed121](https://github.com/NaveedAhmed121)
