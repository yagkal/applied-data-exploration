"""Minimal Riot Games API client with rate-limit handling.

The key is read from the RIOT_API_KEY environment variable or from a local
.env file (gitignored). It is never written anywhere else.
"""
from __future__ import annotations

import os
import time
from pathlib import Path

import requests

# Platform (server) -> regional routing value used by account-v1 and match-v5
PLATFORM_TO_REGION = {
    "tr1": "europe", "euw1": "europe", "eun1": "europe", "ru": "europe",
    "na1": "americas", "br1": "americas", "la1": "americas", "la2": "americas",
    "kr": "asia", "jp1": "asia",
    "oc1": "sea", "ph2": "sea", "sg2": "sea", "th2": "sea", "tw2": "sea", "vn2": "sea",
}


def load_api_key() -> str:
    key = os.environ.get("RIOT_API_KEY")
    env_file = Path(__file__).resolve().parent.parent / ".env"
    if not key and env_file.exists():
        for line in env_file.read_text().splitlines():
            if line.strip().startswith("RIOT_API_KEY="):
                key = line.split("=", 1)[1].strip().strip('"').strip("'")
    if not key or "xxxx" in key:
        raise SystemExit(
            "RIOT_API_KEY not found. Copy .env.example to .env and paste your "
            "development key from https://developer.riotgames.com"
        )
    return key


class RiotClient:
    # Development key limits: 20 requests / 1 s and 100 requests / 120 s.
    # We stay a bit under the long window: ~1.25 s between requests.
    MIN_INTERVAL = 1.25

    def __init__(self, api_key: str, region: str):
        self.region = region
        self.session = requests.Session()
        self.session.headers["X-Riot-Token"] = api_key
        self._last = 0.0

    def get(self, path: str, params: dict | None = None):
        url = f"https://{self.region}.api.riotgames.com{path}"
        for attempt in range(6):
            wait = self.MIN_INTERVAL - (time.monotonic() - self._last)
            if wait > 0:
                time.sleep(wait)
            self._last = time.monotonic()
            r = self.session.get(url, params=params, timeout=30)
            if r.status_code == 200:
                return r.json()
            if r.status_code == 429:
                retry = int(r.headers.get("Retry-After", "10"))
                print(f"  rate limited, sleeping {retry}s")
                time.sleep(retry)
                continue
            if r.status_code in (500, 502, 503, 504):
                time.sleep(2 ** attempt)
                continue
            if r.status_code in (401, 403):
                raise SystemExit(
                    f"HTTP {r.status_code}: the API key is invalid or expired. "
                    "Dev keys expire every 24h; regenerate it and update .env."
                )
            if r.status_code == 404:
                return None
            r.raise_for_status()
        raise RuntimeError(f"Giving up on {url}")

    def puuid_by_riot_id(self, game_name: str, tag_line: str) -> str:
        data = self.get(
            f"/riot/account/v1/accounts/by-riot-id/"
            f"{requests.utils.quote(game_name)}/{requests.utils.quote(tag_line)}"
        )
        if data is None:
            raise SystemExit(f"Riot ID {game_name}#{tag_line} not found")
        return data["puuid"]

    def match_ids(self, puuid: str, start: int = 0, count: int = 100,
                  queue: int | None = None, start_time: int | None = None,
                  end_time: int | None = None) -> list[str]:
        params = {"start": start, "count": count}
        if queue is not None:
            params["queue"] = queue
        if start_time is not None:
            params["startTime"] = start_time
        if end_time is not None:
            params["endTime"] = end_time
        return self.get(f"/lol/match/v5/matches/by-puuid/{puuid}/ids", params) or []

    def match(self, match_id: str):
        return self.get(f"/lol/match/v5/matches/{match_id}")
