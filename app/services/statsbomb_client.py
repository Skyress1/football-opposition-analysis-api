import json
from pathlib import Path
from typing import Any

import httpx


class StatsBombClient:
    base_url = "https://raw.githubusercontent.com/statsbomb/open-data/master/data"

    def __init__(self, local_root: str | None = None):
        self.local_root = Path(local_root) if local_root else None

    def load_matches(self, competition_id: int, season_id: int) -> list[dict[str, Any]]:
        return self._load_json(f"matches/{competition_id}/{season_id}.json")

    def load_events(self, match_id: int) -> list[dict[str, Any]]:
        return self._load_json(f"events/{match_id}.json")

    def load_lineups(self, match_id: int) -> list[dict[str, Any]]:
        return self._load_json(f"lineups/{match_id}.json")

    def _load_json(self, relative_path: str) -> list[dict[str, Any]]:
        if self.local_root:
            path = self.local_root / "data" / relative_path
            with path.open("r", encoding="utf-8") as handle:
                return json.load(handle)

        url = f"{self.base_url}/{relative_path}"
        response = httpx.get(url, timeout=30)
        response.raise_for_status()
        return response.json()

