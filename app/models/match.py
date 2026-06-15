from datetime import date
from dataclasses import dataclass


@dataclass
class Match:
    id: int
    competition_id: int
    season_id: int
    home_team_id: int
    away_team_id: int
    match_date: date | None = None
    home_score: int = 0
    away_score: int = 0
    stadium: str | None = None
