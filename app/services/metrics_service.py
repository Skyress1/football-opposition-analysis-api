from collections import Counter

from app.models import Event, Match
from app.repositories.football_repository import FootballRepository
from app.schemas.api import TeamProfile, TeamStats, Weakness


class MetricsService:
    def __init__(self, db: object | None = None):
        self.repo = FootballRepository()

    def build_team_stats(self, team_id: int) -> TeamStats:
        team = self.repo.get_team(team_id)
        if team is None:
            raise ValueError(f"Team {team_id} not found")

        matches = self.repo.list_team_matches(team_id)
        events = self.repo.list_match_events([match.id for match in matches])
        team_events = [event for event in events if event.team_id == team_id]
        opponent_events = [event for event in events if event.team_id and event.team_id != team_id]

        goals_scored, goals_conceded = self._score_totals(team_id, matches)
        passes = [event for event in team_events if event.type_name == "Pass"]
        accurate_passes = [event for event in passes if event.outcome_name is None]
        shots = [event for event in team_events if event.type_name == "Shot"]
        opponent_shots = [event for event in opponent_events if event.type_name == "Shot"]

        total_events = len([event for event in events if event.team_id])
        possession_proxy = len(team_events) / total_events if total_events else 0.0
        pass_count = len(passes)

        return TeamStats(
            team_id=team.id,
            team_name=team.name,
            matches_played=len(matches),
            goals_scored=goals_scored,
            goals_conceded=goals_conceded,
            xg=round(sum(event.shot_statsbomb_xg or 0 for event in shots), 3),
            shot_count=len(shots),
            shots_conceded=len(opponent_shots),
            shots_conceded_in_box=len([event for event in opponent_shots if self._in_box(event)]),
            pass_count=pass_count,
            accurate_passes=len(accurate_passes),
            pass_accuracy=round(len(accurate_passes) / pass_count, 3) if pass_count else 0.0,
            final_third_entries=len([event for event in team_events if self._final_third_entry(event)]),
            turnovers=len([event for event in team_events if self._is_turnover(event)]),
            possession_proxy=round(possession_proxy, 3),
            press_intensity=round(len([event for event in team_events if event.type_name in {"Pressure", "Duel"}]) / max(len(matches), 1), 2),
        )

    def build_team_profile(self, stats: TeamStats) -> TeamProfile:
        style = self._classify_style(stats)
        key_zones = self._key_zones(stats)
        attack_strength = "High shot volume and xG creation" if stats.shot_count >= 10 * max(stats.matches_played, 1) else "Moderate chance creation"
        defense_weakness = "Allows too many shots in dangerous areas" if stats.shots_conceded_in_box > stats.matches_played * 3 else "No major box protection issue in sample"
        press_label = "high" if stats.press_intensity >= 35 else "medium" if stats.press_intensity >= 18 else "low"
        transition_style = "fast vertical transitions" if style in {"counter-attacking", "direct play"} else "controlled rest attacks"

        return TeamProfile(
            team_name=stats.team_name,
            style=style,
            attack_strength=attack_strength,
            defense_weakness=defense_weakness,
            key_zones=key_zones,
            press_intensity=press_label,
            transition_style=transition_style,
        )

    def detect_weaknesses(self, stats: TeamStats) -> list[Weakness]:
        weaknesses: list[Weakness] = []
        matches = max(stats.matches_played, 1)
        rules = [
            (
                stats.goals_conceded / matches > 1.2,
                "defensive_weakness",
                "Defensive weakness",
                f"Concedes {stats.goals_conceded / matches:.2f} goals per match.",
                "high",
            ),
            (
                stats.turnovers / matches > 18,
                "pressure_weakness",
                "Pressure weakness",
                f"Loses possession {stats.turnovers / matches:.1f} times per match.",
                "medium",
            ),
            (
                stats.shots_conceded_in_box / matches > 4,
                "box_defending",
                "Box defending weakness",
                f"Allows {stats.shots_conceded_in_box / matches:.1f} shots in the box per match.",
                "high",
            ),
            (
                stats.possession_proxy < 0.46,
                "control_weakness",
                "Control weakness",
                f"Possession proxy is only {stats.possession_proxy:.1%}.",
                "medium",
            ),
            (
                stats.pass_accuracy < 0.78,
                "build_up_security",
                "Build-up security weakness",
                f"Pass accuracy is {stats.pass_accuracy:.1%}.",
                "medium",
            ),
            (
                stats.shot_count / matches < 8,
                "chance_creation",
                "Chance creation weakness",
                f"Produces {stats.shot_count / matches:.1f} shots per match.",
                "medium",
            ),
            (
                stats.final_third_entries / matches < 25,
                "territory",
                "Territory weakness",
                f"Only {stats.final_third_entries / matches:.1f} final-third entries per match.",
                "low",
            ),
        ]

        for triggered, code, title, evidence, severity in rules:
            if triggered:
                weaknesses.append(Weakness(code=code, title=title, evidence=evidence, severity=severity))

        if len(weaknesses) < 5:
            weaknesses.extend(self._fallback_weaknesses(stats, existing={item.code for item in weaknesses}))
        return weaknesses[:5]

    @staticmethod
    def _score_totals(team_id: int, matches: list[Match]) -> tuple[int, int]:
        scored = conceded = 0
        for match in matches:
            if match.home_team_id == team_id:
                scored += match.home_score
                conceded += match.away_score
            else:
                scored += match.away_score
                conceded += match.home_score
        return scored, conceded

    @staticmethod
    def _final_third_entry(event: Event) -> bool:
        return event.end_x is not None and event.end_x >= 80 and (event.x is None or event.x < 80)

    @staticmethod
    def _is_turnover(event: Event) -> bool:
        return event.type_name in {"Dispossessed", "Miscontrol"} or (
            event.type_name == "Pass" and event.outcome_name is not None
        )

    @staticmethod
    def _in_box(event: Event) -> bool:
        return event.x is not None and event.y is not None and event.x >= 102 and 18 <= event.y <= 62

    @staticmethod
    def _classify_style(stats: TeamStats) -> str:
        if stats.possession_proxy >= 0.56 and stats.pass_accuracy >= 0.83:
            return "possession-based"
        if stats.possession_proxy < 0.48 and stats.final_third_entries >= 25 * max(stats.matches_played, 1):
            return "counter-attacking"
        if stats.pass_accuracy < 0.76 and stats.final_third_entries >= 20 * max(stats.matches_played, 1):
            return "direct play"
        return "balanced"

    @staticmethod
    def _key_zones(stats: TeamStats) -> list[str]:
        zones = Counter()
        if stats.final_third_entries:
            zones["final third"] += stats.final_third_entries
        if stats.shots_conceded_in_box:
            zones["own penalty box"] += stats.shots_conceded_in_box
        if stats.turnovers:
            zones["central build-up lanes"] += stats.turnovers
        return [zone for zone, _ in zones.most_common(3)] or ["middle third"]

    @staticmethod
    def _fallback_weaknesses(stats: TeamStats, existing: set[str]) -> list[Weakness]:
        candidates = [
            Weakness(code="set_piece_preparation", title="Set-piece preparation risk", evidence="No dedicated set-piece model in V1; review dead-ball clips manually.", severity="low"),
            Weakness(code="sample_size", title="Sample size risk", evidence=f"Profile is based on {stats.matches_played} matches.", severity="low"),
            Weakness(code="transition_exposure", title="Transition exposure", evidence="Turnover and field tilt proxies suggest transition moments should be targeted.", severity="medium"),
            Weakness(code="wide_channel_access", title="Wide channel access", evidence="Final-third entry proxy indicates wide and half-space entries should be tested.", severity="low"),
            Weakness(code="tempo_disruption", title="Tempo disruption", evidence="Possession proxy can be disrupted with compact pressing triggers.", severity="low"),
        ]
        return [item for item in candidates if item.code not in existing]
