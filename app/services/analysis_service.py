from app.repositories.football_repository import FootballRepository
from app.schemas.api import AnalysisResponse, TeamProfile
from app.services.metrics_service import MetricsService
from app.services.report_service import ReportService


class AnalysisService:
    def __init__(self, report_service: ReportService | None = None):
        self.repo = FootballRepository()
        self.metrics_service = MetricsService()
        self.report_service = report_service or ReportService()

    def analyze_team(self, team_id: int) -> AnalysisResponse:
        stats = self.metrics_service.build_team_stats(team_id)
        profile = self.metrics_service.build_team_profile(stats)
        weaknesses = self.metrics_service.detect_weaknesses(stats)
        markdown_report = self.report_service.generate_markdown_report(profile, stats, weaknesses)
        return AnalysisResponse(
            team_id=team_id,
            team_profile=profile,
            stats=stats,
            weaknesses=weaknesses,
            markdown_report=markdown_report,
        )

    def get_team_profile(self, team_id: int) -> TeamProfile:
        stats = self.metrics_service.build_team_stats(team_id)
        return self.metrics_service.build_team_profile(stats)

    def build_match_report(self, team_a: str, team_b: str) -> dict:
        first = self.repo.get_team_by_name(team_a)
        second = self.repo.get_team_by_name(team_b)
        if first is None or second is None:
            missing = team_a if first is None else team_b
            raise ValueError(f"Team not found: {missing}")

        first_analysis = self.analyze_team(first.id)
        second_analysis = self.analyze_team(second.id)
        return {
            "team_a": first_analysis.model_dump(),
            "team_b": second_analysis.model_dump(),
            "markdown_report": (
                f"# Match Report: {first.name} vs {second.name}\n\n"
                f"## {first.name}\n\n{first_analysis.markdown_report}\n\n"
                f"## {second.name}\n\n{second_analysis.markdown_report}"
            ),
        }
