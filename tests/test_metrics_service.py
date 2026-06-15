from app.models import Event, Match, Team
from app.schemas.api import TeamStats
from app.services.metrics_service import MetricsService


class FakeRepo:
    def __init__(self, matches, events):
        self.matches = matches
        self.events = events

    def get_team(self, team_id):
        return Team(id=team_id, name="Test FC")

    def list_team_matches(self, team_id):
        return self.matches

    def list_match_events(self, match_ids):
        return self.events


def test_build_team_stats_calculates_core_metrics():
    service = MetricsService(db=None)
    service.repo = FakeRepo(
        matches=[
            Match(id=1, competition_id=1, season_id=1, home_team_id=10, away_team_id=20, home_score=2, away_score=1),
        ],
        events=[
            Event(id="1", match_id=1, team_id=10, type_name="Pass", outcome_name=None, end_x=85, raw={}),
            Event(id="2", match_id=1, team_id=10, type_name="Pass", outcome_name="Incomplete", x=30, end_x=40, raw={}),
            Event(id="3", match_id=1, team_id=10, type_name="Shot", shot_statsbomb_xg=0.2, x=110, y=40, raw={}),
            Event(id="4", match_id=1, team_id=10, type_name="Dispossessed", raw={}),
            Event(id="5", match_id=1, team_id=20, type_name="Shot", x=110, y=40, raw={}),
        ],
    )

    stats = service.build_team_stats(10)

    assert stats.goals_scored == 2
    assert stats.goals_conceded == 1
    assert stats.xg == 0.2
    assert stats.shot_count == 1
    assert stats.shots_conceded_in_box == 1
    assert stats.pass_count == 2
    assert stats.accurate_passes == 1
    assert stats.pass_accuracy == 0.5
    assert stats.final_third_entries == 1
    assert stats.turnovers == 2


def test_detect_weaknesses_returns_at_least_five_items():
    service = MetricsService(db=None)
    stats = TeamStats(
        team_id=10,
        team_name="Test FC",
        matches_played=1,
        goals_scored=0,
        goals_conceded=3,
        xg=0.1,
        shot_count=4,
        shots_conceded=12,
        shots_conceded_in_box=6,
        pass_count=100,
        accurate_passes=70,
        pass_accuracy=0.7,
        final_third_entries=10,
        turnovers=25,
        possession_proxy=0.4,
        press_intensity=12,
    )

    weaknesses = service.detect_weaknesses(stats)

    assert len(weaknesses) == 5
    assert {weakness.code for weakness in weaknesses} >= {
        "defensive_weakness",
        "pressure_weakness",
        "box_defending",
        "control_weakness",
        "build_up_security",
    }

