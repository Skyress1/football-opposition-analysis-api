from fastapi import APIRouter, HTTPException, Query

from app.schemas.api import AnalysisResponse, IngestRequest, IngestResponse, TeamProfile
from app.services.analysis_service import AnalysisService
from app.services.ingestion_service import IngestionService

router = APIRouter()


@router.post("/ingest-data", response_model=IngestResponse)
def ingest_data(payload: IngestRequest) -> IngestResponse:
    teams, matches, events = IngestionService().ingest(
        competition_id=payload.competition_id,
        season_id=payload.season_id,
        match_limit=payload.match_limit,
    )
    return IngestResponse(teams=teams, matches=matches, events=events)


@router.post("/analyze-team/{team_id}", response_model=AnalysisResponse)
def analyze_team(team_id: int) -> AnalysisResponse:
    try:
        return AnalysisService().analyze_team(team_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/team-profile/{team_id}", response_model=TeamProfile)
def team_profile(team_id: int) -> TeamProfile:
    try:
        return AnalysisService().get_team_profile(team_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/match-report")
def match_report(
    team_a: str = Query(..., min_length=1),
    team_b: str = Query(..., min_length=1),
) -> dict:
    try:
        return AnalysisService().build_match_report(team_a=team_a, team_b=team_b)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
