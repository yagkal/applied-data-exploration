"""Turn raw match JSONs into one tidy CSV with only *my* rows.

Output: data/processed/matches.csv (one row per game, sorted by time).
Other players' names / ids are not written, so the CSV is safe to commit.
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed" / "matches.csv"

QUEUES = {
    400: "Normal Draft", 420: "Ranked Solo/Duo", 430: "Normal Blind",
    440: "Ranked Flex", 450: "ARAM", 490: "Quickplay", 700: "Clash",
    900: "URF", 1020: "One for All", 1700: "Arena", 1900: "URF",
}


def row_for(match: dict, puuid: str) -> dict | None:
    info = match["info"]
    me = next((p for p in info["participants"] if p["puuid"] == puuid), None)
    if me is None:
        return None
    team = [p for p in info["participants"] if p["teamId"] == me["teamId"]]
    enemy = [p for p in info["participants"] if p["teamId"] != me["teamId"]]
    team_kills = sum(p["kills"] for p in team)
    duration_s = info["gameDuration"]
    # Before patch 11.20 gameDuration was in ms
    if "gameEndTimestamp" not in info:
        duration_s = duration_s / 1000
    minutes = max(duration_s / 60, 1e-9)
    cs = me.get("totalMinionsKilled", 0) + me.get("neutralMinionsKilled", 0)
    ch = me.get("challenges", {})
    return {
        "match_id": match["metadata"]["matchId"],
        "start_utc": pd.to_datetime(info["gameStartTimestamp"], unit="ms", utc=True),
        "duration_min": round(minutes, 2),
        "queue_id": info["queueId"],
        "queue": QUEUES.get(info["queueId"], str(info["queueId"])),
        "game_mode": info.get("gameMode"),
        "patch": ".".join(info.get("gameVersion", "").split(".")[:2]),
        "champion": me["championName"],
        "position": me.get("teamPosition") or me.get("individualPosition"),
        "win": bool(me["win"]),
        "remake": bool(me.get("gameEndedInEarlySurrender", False)),
        "surrender": bool(me.get("gameEndedInSurrender", False)),
        "kills": me["kills"], "deaths": me["deaths"], "assists": me["assists"],
        "kda": (me["kills"] + me["assists"]) / max(me["deaths"], 1),
        "kill_participation": (me["kills"] + me["assists"]) / team_kills if team_kills else 0.0,
        "cs": cs, "cs_per_min": cs / minutes,
        "gold": me["goldEarned"], "gold_per_min": me["goldEarned"] / minutes,
        "damage_to_champs": me["totalDamageDealtToChampions"],
        "damage_per_min": me["totalDamageDealtToChampions"] / minutes,
        "damage_taken": me["totalDamageTaken"],
        "vision_score": me.get("visionScore", 0),
        "vision_per_min": me.get("visionScore", 0) / minutes,
        "champ_level": me["champLevel"],
        "first_blood": bool(me.get("firstBloodKill") or me.get("firstBloodAssist")),
        "team_kills": team_kills,
        "enemy_kills": sum(p["kills"] for p in enemy),
        "team_damage_share": ch.get("teamDamagePercentage"),
    }


def main():
    puuid = json.loads((RAW / "account.json").read_text())["puuid"]
    rows = []
    for f in sorted((RAW / "matches").glob("*.json")):
        r = row_for(json.loads(f.read_text()), puuid)
        if r:
            rows.append(r)
    df = pd.DataFrame(rows).sort_values("start_utc").reset_index(drop=True)

    # Local (Istanbul) time features used by the hypotheses
    local = df["start_utc"].dt.tz_convert("Europe/Istanbul")
    df["start_local"] = local.dt.tz_localize(None)
    df["date"] = local.dt.date
    df["hour"] = local.dt.hour
    df["weekday"] = local.dt.day_name()
    # "Gaming day" shifts the boundary to 06:00 so a 2 AM game belongs to the previous evening
    df["gaming_day"] = (local - pd.Timedelta(hours=6)).dt.date

    # Session & streak features (tilt hypothesis). Remakes are excluded from streaks.
    gap = df["start_utc"].diff().dt.total_seconds().div(60)
    df["minutes_since_prev"] = gap
    df["new_session"] = gap.isna() | (gap > 60)  # >60 min break = new session
    df["session_id"] = df["new_session"].cumsum()
    df["game_in_session"] = df.groupby("session_id").cumcount() + 1

    streak, prev_loss_streak, prev_win_streak = 0, [], []
    for win, remake in zip(df["win"], df["remake"]):
        prev_loss_streak.append(max(-streak, 0))
        prev_win_streak.append(max(streak, 0))
        if remake:
            continue
        if win:
            streak = streak + 1 if streak > 0 else 1
        else:
            streak = streak - 1 if streak < 0 else -1
    df["loss_streak_before"] = prev_loss_streak
    df["win_streak_before"] = prev_win_streak

    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False)
    print(f"{len(df)} games -> {OUT.relative_to(ROOT)}")
    print(df.groupby("queue")["win"].agg(["count", "mean"]).sort_values("count", ascending=False))
    print("First game:", df["start_local"].min(), " Last game:", df["start_local"].max())


if __name__ == "__main__":
    main()
