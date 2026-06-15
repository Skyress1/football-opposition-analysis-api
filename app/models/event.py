from dataclasses import dataclass, field


@dataclass
class Event:
    id: str
    match_id: int
    type_name: str
    raw: dict = field(default_factory=dict)
    team_id: int | None = None
    player_id: int | None = None
    minute: int | None = None
    second: int | None = None
    outcome_name: str | None = None
    x: float | None = None
    y: float | None = None
    end_x: float | None = None
    end_y: float | None = None
    shot_statsbomb_xg: float | None = None
