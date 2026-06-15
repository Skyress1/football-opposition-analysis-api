import json
import logging

import httpx
from openai import OpenAI

from app.core.config import get_settings
from app.schemas.api import TeamProfile, TeamStats, Weakness

logger = logging.getLogger(__name__)


class ReportService:
    gemini_base_url = "https://generativelanguage.googleapis.com/v1beta"

    def __init__(self, client: OpenAI | None = None, http_client: httpx.Client | None = None):
        self.settings = get_settings()
        self.openai_client = client
        self.http_client = http_client or httpx.Client(timeout=60)
        if self.openai_client is None and self.settings.openai_api_key:
            self.openai_client = OpenAI(api_key=self.settings.openai_api_key)

    def generate_markdown_report(
        self,
        profile: TeamProfile,
        stats: TeamStats,
        weaknesses: list[Weakness],
    ) -> str:
        payload = {
            "team_profile": profile.model_dump(),
            "weaknesses": [item.model_dump() for item in weaknesses],
            "basic_stats": stats.model_dump(),
        }
        prompt = self._build_prompt(payload)
        provider = self.settings.report_provider.lower().strip()

        if provider == "gemini":
            if not self.settings.gemini_api_key:
                logger.warning("GEMINI_API_KEY is missing; returning deterministic fallback report")
                return self._fallback_report(profile, stats, weaknesses)
            return self._generate_with_gemini(prompt)

        if provider == "openai":
            if self.openai_client is None:
                logger.warning("OPENAI_API_KEY is missing; returning deterministic fallback report")
                return self._fallback_report(profile, stats, weaknesses)
            return self._generate_with_openai(prompt)

        logger.warning("Unknown REPORT_PROVIDER=%s; returning deterministic fallback report", provider)
        return self._fallback_report(profile, stats, weaknesses)

    def _generate_with_gemini(self, prompt: str) -> str:
        url = f"{self.gemini_base_url}/models/{self.settings.gemini_model}:generateContent"
        response = self.http_client.post(
            url,
            headers={
                "x-goog-api-key": self.settings.gemini_api_key or "",
                "Content-Type": "application/json",
            },
            json={
                "systemInstruction": {
                    "parts": [
                        {
                            "text": "You are a professional football scout and opposition analyst. Write concise, practical markdown."
                        }
                    ]
                },
                "contents": [{"role": "user", "parts": [{"text": prompt}]}],
                "generationConfig": {"temperature": 0.35},
            },
        )
        response.raise_for_status()
        return self._extract_gemini_text(response.json())

    def _generate_with_openai(self, prompt: str) -> str:
        response = self.openai_client.responses.create(
            model=self.settings.openai_model,
            input=[
                {
                    "role": "system",
                    "content": "You are a professional football scout and opposition analyst. Write concise, practical markdown.",
                },
                {"role": "user", "content": prompt},
            ],
        )
        return response.output_text

    @staticmethod
    def _extract_gemini_text(payload: dict) -> str:
        parts = payload.get("candidates", [{}])[0].get("content", {}).get("parts", [])
        text = "\n".join(part.get("text", "") for part in parts if part.get("text"))
        if not text:
            raise ValueError("Gemini response did not contain report text")
        return text

    def _build_prompt(self, payload: dict) -> str:
        return (
            f"Generate a professional opposition analysis report in {self.settings.report_language}.\n"
            "Use these exact sections:\n"
            "1. Team Overview\n"
            "2. Attacking Profile\n"
            "3. Defensive Profile\n"
            "4. Key Weaknesses\n"
            "5. Tactical Recommendations\n"
            "6. Match Preparation Notes\n\n"
            "Prioritize Tactical Recommendations. Be specific, evidence-led, and suitable for a head coach.\n\n"
            f"INPUT JSON:\n{json.dumps(payload, ensure_ascii=False, indent=2)}"
        )

    @staticmethod
    def _fallback_report(profile: TeamProfile, stats: TeamStats, weaknesses: list[Weakness]) -> str:
        weakness_lines = "\n".join(f"- **{item.title}** ({item.severity}): {item.evidence}" for item in weaknesses)
        return f"""# Opposition Analysis: {profile.team_name}

## 1. Team Overview
{profile.team_name} profiles as a **{profile.style}** side. Their possession proxy is {stats.possession_proxy:.1%}, with {stats.goals_scored} goals scored and {stats.goals_conceded} conceded across {stats.matches_played} matches.

## 2. Attacking Profile
They produced {stats.shot_count} shots and {stats.xg:.2f} xG. Their main attacking note is: {profile.attack_strength}. Final-third entries stand at {stats.final_third_entries}.

## 3. Defensive Profile
They conceded {stats.shots_conceded} shots, including {stats.shots_conceded_in_box} in the box. Defensive summary: {profile.defense_weakness}.

## 4. Key Weaknesses
{weakness_lines}

## 5. Tactical Recommendations
Press their build-up after backwards passes and poor first touches, because turnovers are a visible pressure point. Attack the box early after wide entries, and use second runners to arrive behind the first defensive line. If they defend deeper, circulate quickly side-to-side to pull their block apart before playing into the final third.

## 6. Match Preparation Notes
Prepare clips around turnovers, shots conceded in the box, and final-third entries. Rehearse pressing triggers, rest-defense positioning, and wide-channel combinations during the final tactical session.
"""
