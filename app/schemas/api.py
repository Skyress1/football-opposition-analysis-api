from pydantic import BaseModel, Field


class IngestRequest(BaseModel):
    competition_id: int = Field(default=11)
    season_id: int = Field(default=90)
    match_limit: int = Field(default=3, ge=1, le=20)


class IngestResponse(BaseModel):
    teams: int
    matches: int
    events: int


class TeamStats(BaseModel):
    team_id: int
    team_name: str
    matches_played: int
    goals_scored: int
    goals_conceded: int
    xg: float
    shot_count: int
    shots_conceded: int
    shots_conceded_in_box: int
    pass_count: int
    accurate_passes: int
    pass_accuracy: float
    final_third_entries: int
    turnovers: int
    possession_proxy: float
    press_intensity: float


class TeamProfile(BaseModel):
    team_name: str
    style: str
    attack_strength: str
    defense_weakness: str
    key_zones: list[str]
    press_intensity: str
    transition_style: str


class Weakness(BaseModel):
    code: str
    title: str
    evidence: str
    severity: str


class AnalysisResponse(BaseModel):
    team_id: int
    team_profile: TeamProfile
    stats: TeamStats
    weaknesses: list[Weakness]
    markdown_report: str

