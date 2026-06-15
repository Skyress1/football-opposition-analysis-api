import logging
from datetime import date
from typing import Any

from app.core.config import get_settings
from app.models import Event
from app.repositories.football_repository import FootballRepository
from app.services.statsbomb_client import StatsBombClient

logger = logging.getLogger(__name__)


class IngestionService:
    def __init__(self, client: StatsBombClient | None = None):
        settings = get_settings()
        self.repo = FootballRepository()
        self.client = client or StatsBombClient(settings.statsbomb_local_root)

    def ingest(self, competition_id: int, season_id: int, match_limit: int) -> tuple[int, int, int]:
        logger.info("Starting StatsBomb ingest competition=%s season=%s", competition_id, season_id)
        matches = self.client.load_matches(competition_id, season_id)[:match_limit]

        for match_data in matches:
            self._ingest_match(competition_id, season_id, match_data)

        counts = self.repo.counts()
        logger.info("StatsBomb ingest complete teams=%s matches=%s events=%s", *counts)
        return counts

    def _ingest_match(self, competition_id: int, season_id: int, match_data: dict[str, Any]) -> None:
        home_team = match_data["home_team"]
        away_team = match_data["away_team"]
        self.repo.upsert_team(home_team["home_team_id"], home_team["home_team_name"])
        self.repo.upsert_team(away_team["away_team_id"], away_team["away_team_name"])

        match_id = match_data["match_id"]
        self.repo.upsert_match(
            match_id=match_id,
            competition_id=competition_id,
            season_id=season_id,
            match_date=self._parse_date(match_data.get("match_date")),
            home_team_id=home_team["home_team_id"],
            away_team_id=away_team["away_team_id"],
            home_score=match_data.get("home_score", 0),
            away_score=match_data.get("away_score", 0),
            stadium=(match_data.get("stadium") or {}).get("name"),
        )

        for lineup_team in self.client.load_lineups(match_id):
            team = lineup_team.get("team", {})
            if team.get("id") and team.get("name"):
                self.repo.upsert_team(team["id"], team["name"])

        events = [self._map_event(match_id, raw_event) for raw_event in self.client.load_events(match_id)]
        self.repo.upsert_events(events)

    @staticmethod
    def _map_event(match_id: int, raw: dict[str, Any]) -> Event:
        event_type = raw.get("type", {})
        team = raw.get("team") or {}
        player = raw.get("player") or {}
        location = raw.get("location") or [None, None]
        event_payload = raw.get(event_type.get("name", "").lower().replace(" ", "_"), {})
        pass_payload = raw.get("pass") or {}
        shot_payload = raw.get("shot") or {}
        carry_payload = raw.get("carry") or {}

        end_location = pass_payload.get("end_location") or carry_payload.get("end_location") or [None, None]
        outcome = (
            (pass_payload.get("outcome") or {}).get("name")
            or (shot_payload.get("outcome") or {}).get("name")
            or (event_payload.get("outcome") or {}).get("name")
        )

        return Event(
            id=raw["id"],
            match_id=match_id,
            team_id=team.get("id"),
            player_id=player.get("id"),
            minute=raw.get("minute"),
            second=raw.get("second"),
            type_name=event_type.get("name", "Unknown"),
            outcome_name=outcome,
            x=location[0] if len(location) > 0 else None,
            y=location[1] if len(location) > 1 else None,
            end_x=end_location[0] if len(end_location) > 0 else None,
            end_y=end_location[1] if len(end_location) > 1 else None,
            shot_statsbomb_xg=shot_payload.get("statsbomb_xg"),
            raw=raw,
        )

    @staticmethod
    def _parse_date(value: str | None) -> date | None:
        if not value:
            return None
        return date.fromisoformat(value)
