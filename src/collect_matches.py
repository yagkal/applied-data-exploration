"""Download the full match history of a Riot ID via match-v5.

Usage:
    python src/collect_matches.py --riot-id "1nvest#1415" --platform tr1

Each match is saved as data/raw/matches/<matchId>.json. The script is
resumable: already downloaded matches are skipped, so you can re-run it
with a fresh key after the 24h dev key expires.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from riot_api import PLATFORM_TO_REGION, RiotClient, load_api_key

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--riot-id", required=True, help='e.g. "1nvest#1415"')
    p.add_argument("--platform", default="tr1", choices=sorted(PLATFORM_TO_REGION))
    p.add_argument("--max-matches", type=int, default=5000)
    p.add_argument("--queue", type=int, default=None,
                   help="optional queue filter, e.g. 420 = Ranked Solo/Duo")
    args = p.parse_args()

    game_name, tag_line = args.riot_id.rsplit("#", 1)
    client = RiotClient(load_api_key(), PLATFORM_TO_REGION[args.platform])

    puuid = client.puuid_by_riot_id(game_name, tag_line)
    RAW.mkdir(parents=True, exist_ok=True)
    (RAW / "account.json").write_text(json.dumps(
        {"riot_id": args.riot_id, "platform": args.platform, "puuid": puuid}, indent=2))
    print(f"PUUID found for {args.riot_id}")

    # 1) Collect all match ids (newest first, 100 per page)
    ids_file = RAW / "match_ids.json"
    ids: list[str] = []
    start = 0
    while start < args.max_matches:
        page = client.match_ids(puuid, start=start, count=100, queue=args.queue)
        if not page:
            break
        ids.extend(page)
        print(f"  ids: {len(ids)} (last {page[-1]})")
        start += 100
    ids = list(dict.fromkeys(ids))
    ids_file.write_text(json.dumps(ids, indent=2))
    print(f"{len(ids)} match ids found")

    # 2) Download each match (skip already-downloaded ones)
    out_dir = RAW / "matches"
    out_dir.mkdir(exist_ok=True)
    todo = [m for m in ids if not (out_dir / f"{m}.json").exists()]
    est_min = len(todo) * RiotClient.MIN_INTERVAL / 60
    print(f"{len(todo)} matches to download (~{est_min:.0f} min with a dev key)")
    for i, mid in enumerate(todo, 1):
        data = client.match(mid)
        if data is None:
            print(f"  {mid}: not found, skipped")
            continue
        (out_dir / f"{mid}.json").write_text(json.dumps(data))
        if i % 25 == 0 or i == len(todo):
            print(f"  downloaded {i}/{len(todo)}")
    print("Done. Now run: python src/build_dataset.py")


if __name__ == "__main__":
    main()
