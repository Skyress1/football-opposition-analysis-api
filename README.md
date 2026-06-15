# Football Analysis MVP

FastAPI backend for football opposition analysis. The project ingests StatsBomb Open Data, stores a lightweight local CSV dataset, calculates team metrics, detects tactical weaknesses, and generates scout-style markdown reports with Gemini, OpenAI, or a deterministic local fallback.

The goal is not to be a generic statistics dashboard. It is a small assistant-coach API that turns event data into practical opponent profiles, weaknesses, and match-preparation notes.

## Features

- Ingests matches, lineups, and events from StatsBomb Open Data.
- Supports remote StatsBomb raw GitHub URLs or a local `statsbomb/open-data` clone.
- Persists teams, matches, and events as CSV files for simple local development.
- Computes team profile metrics such as xG, shot volume, pass accuracy, final-third entries, turnovers, possession proxy, and press intensity.
- Detects up to five evidence-backed opponent weaknesses.
- Generates markdown reports with Gemini by default.
- Supports OpenAI as an optional report provider.
- Falls back to deterministic markdown when provider credentials are missing, so local development keeps working.

## Tech Stack

- Python 3.11+
- FastAPI
- Pydantic / Pydantic Settings
- Pandas
- HTTPX
- OpenAI SDK
- Pytest

## Project Structure

```text
app/
  api/                 FastAPI route definitions
  core/                configuration and logging
  models/              dataclass-style domain models
  repositories/        CSV persistence layer
  schemas/             request and response schemas
  services/            ingestion, metrics, analysis, reports, StatsBomb client
data/csv/              local CSV storage
tests/                 unit tests for metrics and report behavior
pyproject.toml         package metadata and dependencies
```

## Quick Start

1. Create and activate a virtual environment.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

2. Create your local environment file.

```powershell
Copy-Item .env.example .env
```

3. Install the project with development dependencies.

```powershell
pip install -e ".[dev]"
```

4. Run the API.

```powershell
uvicorn app.main:app --reload
```

5. Open the interactive API docs.

```text
http://127.0.0.1:8000/docs
```

## Environment Variables

Values are loaded from `.env`.

| Variable | Default | Description |
| --- | --- | --- |
| `CSV_DATA_DIR` | `data/csv` | Directory where `teams.csv`, `matches.csv`, and `events.csv` are stored. |
| `REPORT_PROVIDER` | `gemini` | Report provider. Supported values: `gemini`, `openai`. Unknown values use fallback output. |
| `GEMINI_API_KEY` | empty | API key for Gemini report generation. |
| `GEMINI_MODEL` | `gemini-2.5-flash` | Gemini model name used by the report service. |
| `OPENAI_API_KEY` | empty | API key for OpenAI report generation. |
| `OPENAI_MODEL` | `gpt-4.1-mini` | OpenAI model name used by the report service. |
| `STATSBOMB_LOCAL_ROOT` | empty | Optional path to a local clone of `statsbomb/open-data`. |
| `REPORT_LANGUAGE` | `en` | Output language requested in the generated report prompt. |

## Data Ingestion

By default, ingestion reads from StatsBomb Open Data through raw GitHub URLs:

```text
https://raw.githubusercontent.com/statsbomb/open-data/master/data
```

You can also use a local StatsBomb clone:

```env
STATSBOMB_LOCAL_ROOT=C:\path\to\open-data
```

The local path should point to the repository root. The client reads files such as:

```text
data/matches/{competition_id}/{season_id}.json
data/events/{match_id}.json
data/lineups/{match_id}.json
```

Example ingestion request:

```json
{
  "competition_id": 11,
  "season_id": 90,
  "match_limit": 3
}
```

The default values target a small StatsBomb sample that is useful for local smoke tests.

## API Endpoints

### Health Check

```http
GET /health
```

Returns:

```json
{
  "status": "ok"
}
```

### Ingest Data

```http
POST /ingest-data
```

Request body:

```json
{
  "competition_id": 11,
  "season_id": 90,
  "match_limit": 3
}
```

Returns the current CSV row counts:

```json
{
  "teams": 4,
  "matches": 3,
  "events": 12345
}
```

### Analyze Team

```http
POST /analyze-team/{team_id}
```

Builds a team profile, calculated stats, weakness list, and markdown opposition report for the selected team.

Example response:

```json
{
  "team_id": 217,
  "team_profile": {
    "team_name": "Barcelona",
    "style": "possession-based",
    "attack_strength": "High shot volume and xG creation",
    "defense_weakness": "No major box protection issue in sample",
    "key_zones": [
      "final third",
      "central build-up lanes",
      "own penalty box"
    ],
    "press_intensity": "medium",
    "transition_style": "controlled rest attacks"
  },
  "stats": {
    "team_id": 217,
    "team_name": "Barcelona",
    "matches_played": 3,
    "goals_scored": 6,
    "goals_conceded": 3,
    "xg": 5.42,
    "shot_count": 41,
    "shots_conceded": 22,
    "shots_conceded_in_box": 7,
    "pass_count": 1870,
    "accurate_passes": 1624,
    "pass_accuracy": 0.868,
    "final_third_entries": 94,
    "turnovers": 38,
    "possession_proxy": 0.61,
    "press_intensity": 24.67
  },
  "weaknesses": [
    {
      "code": "transition_exposure",
      "title": "Transition exposure",
      "evidence": "Turnover and field tilt proxies suggest transition moments should be targeted.",
      "severity": "medium"
    },
    {
      "code": "sample_size",
      "title": "Sample size risk",
      "evidence": "Profile is based on 3 matches.",
      "severity": "low"
    }
  ],
  "markdown_report": "# Opposition Analysis: Barcelona\n\n## 1. Team Overview\nBarcelona profiles as a **possession-based** side..."
}
```

### Team Profile

```http
GET /team-profile/{team_id}
```

Returns only the derived team profile.

Example response:

```json
{
  "team_name": "Barcelona",
  "style": "possession-based",
  "attack_strength": "High shot volume and xG creation",
  "defense_weakness": "No major box protection issue in sample",
  "key_zones": [
    "final third",
    "central build-up lanes",
    "own penalty box"
  ],
  "press_intensity": "medium",
  "transition_style": "controlled rest attacks"
}
```

### Match Report

```http
GET /match-report?team_a=Barcelona&team_b=Celta%20Vigo
```

Builds reports for both teams and combines them into a single markdown match report.

Example response shape:

```json
{
  "team_a": {
    "team_id": 217,
    "team_profile": {},
    "stats": {},
    "weaknesses": [],
    "markdown_report": "# Opposition Analysis: Barcelona..."
  },
  "team_b": {
    "team_id": 209,
    "team_profile": {},
    "stats": {},
    "weaknesses": [],
    "markdown_report": "# Opposition Analysis: Celta Vigo..."
  },
  "markdown_report": "# Match Report: Barcelona vs Celta Vigo\n\n## Barcelona\n\n# Opposition Analysis: Barcelona..."
}
```

## Example Markdown Report

When no provider key is configured, the fallback report still returns a coach-facing markdown output:

```markdown
# Opposition Analysis: Barcelona

## 1. Team Overview
Barcelona profiles as a **possession-based** side. Their possession proxy is 61.0%, with 6 goals scored and 3 conceded across 3 matches.

## 2. Attacking Profile
They produced 41 shots and 5.42 xG. Their main attacking note is: High shot volume and xG creation. Final-third entries stand at 94.

## 3. Defensive Profile
They conceded 22 shots, including 7 in the box. Defensive summary: No major box protection issue in sample.

## 4. Key Weaknesses
- **Transition exposure** (medium): Turnover and field tilt proxies suggest transition moments should be targeted.
- **Sample size risk** (low): Profile is based on 3 matches.

## 5. Tactical Recommendations
Press their build-up after backwards passes and poor first touches, because turnovers are a visible pressure point. Attack the box early after wide entries, and use second runners to arrive behind the first defensive line.

## 6. Match Preparation Notes
Prepare clips around turnovers, shots conceded in the box, and final-third entries. Rehearse pressing triggers, rest-defense positioning, and wide-channel combinations during the final tactical session.
```

## Report Providers

Gemini is the default provider:

```env
REPORT_PROVIDER=gemini
GEMINI_API_KEY=your_key
GEMINI_MODEL=gemini-2.5-flash
```

OpenAI can be used instead:

```env
REPORT_PROVIDER=openai
OPENAI_API_KEY=your_key
OPENAI_MODEL=gpt-4.1-mini
```

If the configured provider has no API key, the app returns a deterministic markdown report. This keeps the API usable in local development and test environments.

## Testing

Run the test suite:

```powershell
pytest
```

Or through the active Python environment:

```powershell
python -m pytest
```

The current tests cover core metric calculation, weakness detection, Gemini request wiring, and fallback report generation.

## Notes

- This is an MVP, so CSV storage is intentionally simple and transparent.
- `app/db.py` is a compatibility no-op; V1 does not use a database.
- StatsBomb Open Data availability depends on valid competition and season IDs.
- Team lookup in `/match-report` currently expects exact team names from `teams.csv`.
