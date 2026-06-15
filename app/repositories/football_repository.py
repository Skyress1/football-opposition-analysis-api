import csv
import json
from dataclasses import asdict
from datetime import date
from pathlib import Path
from typing import Any

from app.core.config import get_settings
from app.models import Event, Match, Team


class FootballRepository:
    team_fields = ["id", "name"]
    match_fields = [
        "id",
        "competition_id",
        "season_id",
        "match_date",
        "home_team_id",
        "away_team_id",
        "home_score",
        "away_score",
        "stadium",
    ]
    event_fields = [
        "id",
        "match_id",
        "team_id",
        "player_id",
        "minute",
        "second",
        "type_name",
        "outcome_name",
        "x",
        "y",
        "end_x",
        "end_y",
        "shot_statsbomb_xg",
        "raw",
    ]

    def __init__(self, data_dir: str | Path | None = None):
        self.data_dir = Path(data_dir or get_settings().csv_data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.teams_path = self.data_dir / "teams.csv"
        self.matches_path = self.data_dir / "matches.csv"
        self.events_path = self.data_dir / "events.csv"
        self._ensure_files()

    def upsert_team(self, team_id: int, name: str) -> Team:
        teams = {team.id: team for team in self._read_teams()}
        team = Team(id=team_id, name=name)
        teams[team_id] = team
        self._write_rows(self.teams_path, self.team_fields, [asdict(item) for item in teams.values()])
        return team

    def upsert_match(
        self,
        match_id: int,
        competition_id: int,
        season_id: int,
        match_date: date | None,
        home_team_id: int,
        away_team_id: int,
        home_score: int,
        away_score: int,
        stadium: str | None,
    ) -> Match:
        matches = {match.id: match for match in self._read_matches()}
        match = Match(
            id=match_id,
            competition_id=competition_id,
            season_id=season_id,
            match_date=match_date,
            home_team_id=home_team_id,
            away_team_id=away_team_id,
            home_score=home_score,
            away_score=away_score,
            stadium=stadium,
        )
        matches[match_id] = match
        rows = [self._match_to_row(item) for item in matches.values()]
        self._write_rows(self.matches_path, self.match_fields, rows)
        return match

    def upsert_event(self, event: Event) -> None:
        self.upsert_events([event])

    def upsert_events(self, new_events: list[Event]) -> None:
        events = {existing.id: existing for existing in self._read_events()}
        for event in new_events:
            events[event.id] = event
        rows = [self._event_to_row(item) for item in events.values()]
        self._write_rows(self.events_path, self.event_fields, rows)

    def list_team_matches(self, team_id: int) -> list[Match]:
        return [
            match
            for match in self._read_matches()
            if match.home_team_id == team_id or match.away_team_id == team_id
        ]

    def list_match_events(self, match_ids: list[int]) -> list[Event]:
        match_id_set = set(match_ids)
        return [event for event in self._read_events() if event.match_id in match_id_set]

    def get_team(self, team_id: int) -> Team | None:
        return next((team for team in self._read_teams() if team.id == team_id), None)

    def get_team_by_name(self, name: str) -> Team | None:
        normalized = name.lower()
        return next((team for team in self._read_teams() if team.name.lower() == normalized), None)

    def counts(self) -> tuple[int, int, int]:
        return len(self._read_teams()), len(self._read_matches()), len(self._read_events())

    def _ensure_files(self) -> None:
        for path, fields in (
            (self.teams_path, self.team_fields),
            (self.matches_path, self.match_fields),
            (self.events_path, self.event_fields),
        ):
            if not path.exists():
                self._write_rows(path, fields, [])

    def _read_teams(self) -> list[Team]:
        return [Team(id=self._to_int(row["id"]), name=row["name"]) for row in self._read_rows(self.teams_path)]

    def _read_matches(self) -> list[Match]:
        return [
            Match(
                id=self._to_int(row["id"]),
                competition_id=self._to_int(row["competition_id"]),
                season_id=self._to_int(row["season_id"]),
                match_date=self._to_date(row.get("match_date")),
                home_team_id=self._to_int(row["home_team_id"]),
                away_team_id=self._to_int(row["away_team_id"]),
                home_score=self._to_int(row["home_score"]),
                away_score=self._to_int(row["away_score"]),
                stadium=row.get("stadium") or None,
            )
            for row in self._read_rows(self.matches_path)
        ]

    def _read_events(self) -> list[Event]:
        return [
            Event(
                id=row["id"],
                match_id=self._to_int(row["match_id"]),
                team_id=self._to_optional_int(row.get("team_id")),
                player_id=self._to_optional_int(row.get("player_id")),
                minute=self._to_optional_int(row.get("minute")),
                second=self._to_optional_int(row.get("second")),
                type_name=row["type_name"],
                outcome_name=row.get("outcome_name") or None,
                x=self._to_optional_float(row.get("x")),
                y=self._to_optional_float(row.get("y")),
                end_x=self._to_optional_float(row.get("end_x")),
                end_y=self._to_optional_float(row.get("end_y")),
                shot_statsbomb_xg=self._to_optional_float(row.get("shot_statsbomb_xg")),
                raw=json.loads(row["raw"]) if row.get("raw") else {},
            )
            for row in self._read_rows(self.events_path)
        ]

    @staticmethod
    def _match_to_row(match: Match) -> dict[str, Any]:
        row = asdict(match)
        row["match_date"] = match.match_date.isoformat() if match.match_date else ""
        return row

    @staticmethod
    def _event_to_row(event: Event) -> dict[str, Any]:
        row = asdict(event)
        row["raw"] = json.dumps(event.raw, ensure_ascii=False)
        return row

    @staticmethod
    def _read_rows(path: Path) -> list[dict[str, str]]:
        with path.open("r", encoding="utf-8", newline="") as handle:
            return list(csv.DictReader(handle))

    @staticmethod
    def _write_rows(path: Path, fields: list[str], rows: list[dict[str, Any]]) -> None:
        with path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)

    @staticmethod
    def _to_int(value: str | int) -> int:
        return int(value)

    @staticmethod
    def _to_optional_int(value: str | int | None) -> int | None:
        return int(value) if value not in (None, "") else None

    @staticmethod
    def _to_optional_float(value: str | float | None) -> float | None:
        return float(value) if value not in (None, "") else None

    @staticmethod
    def _to_date(value: str | None) -> date | None:
        return date.fromisoformat(value) if value else None
