from app.schemas.api import TeamProfile, TeamStats, Weakness
from app.services.report_service import ReportService


def test_report_service_falls_back_without_openai_key():
    stats = TeamStats(
        team_id=1,
        team_name="Sample FC",
        matches_played=2,
        goals_scored=3,
        goals_conceded=2,
        xg=2.4,
        shot_count=20,
        shots_conceded=15,
        shots_conceded_in_box=7,
        pass_count=800,
        accurate_passes=680,
        pass_accuracy=0.85,
        final_third_entries=55,
        turnovers=21,
        possession_proxy=0.54,
        press_intensity=22,
    )
    profile = TeamProfile(
        team_name="Sample FC",
        style="balanced",
        attack_strength="Moderate chance creation",
        defense_weakness="Allows too many shots in dangerous areas",
        key_zones=["final third"],
        press_intensity="medium",
        transition_style="controlled rest attacks",
    )
    weaknesses = [
        Weakness(code="box_defending", title="Box defending weakness", evidence="Allows box shots.", severity="high")
    ]

    service = ReportService(client=None)
    service.settings.report_provider = "gemini"
    service.settings.gemini_api_key = None
    service.openai_client = None
    report = service.generate_markdown_report(profile, stats, weaknesses)

    assert "# Opposition Analysis: Sample FC" in report
    assert "## 5. Tactical Recommendations" in report


class FakeGeminiResponse:
    def raise_for_status(self):
        return None

    def json(self):
        return {
            "candidates": [
                {
                    "content": {
                        "parts": [
                            {
                                "text": "# Gemini Report\n\n## 5. Tactical Recommendations\nAttack the space behind the full-backs."
                            }
                        ]
                    }
                }
            ]
        }


class FakeGeminiClient:
    def __init__(self):
        self.last_request = None

    def post(self, url, **kwargs):
        self.last_request = {"url": url, **kwargs}
        return FakeGeminiResponse()


def test_report_service_uses_gemini_by_default():
    stats = TeamStats(
        team_id=1,
        team_name="Sample FC",
        matches_played=2,
        goals_scored=3,
        goals_conceded=2,
        xg=2.4,
        shot_count=20,
        shots_conceded=15,
        shots_conceded_in_box=7,
        pass_count=800,
        accurate_passes=680,
        pass_accuracy=0.85,
        final_third_entries=55,
        turnovers=21,
        possession_proxy=0.54,
        press_intensity=22,
    )
    profile = TeamProfile(
        team_name="Sample FC",
        style="balanced",
        attack_strength="Moderate chance creation",
        defense_weakness="Allows too many shots in dangerous areas",
        key_zones=["final third"],
        press_intensity="medium",
        transition_style="controlled rest attacks",
    )
    weaknesses = [
        Weakness(code="box_defending", title="Box defending weakness", evidence="Allows box shots.", severity="high")
    ]
    fake_client = FakeGeminiClient()
    service = ReportService(client=None, http_client=fake_client)
    service.settings.report_provider = "gemini"
    service.settings.gemini_api_key = "test-key"
    service.settings.gemini_model = "gemini-2.5-flash"

    report = service.generate_markdown_report(profile, stats, weaknesses)

    assert report.startswith("# Gemini Report")
    assert "gemini-2.5-flash:generateContent" in fake_client.last_request["url"]
    assert fake_client.last_request["headers"]["x-goog-api-key"] == "test-key"
