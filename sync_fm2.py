import json
import time
from datetime import datetime, timezone
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

BASE_URL = "https://neonsportz.com/api/leagues/FM2"
HEADERS = {
    "User-Agent": "FreshLeagueFM2Sync/1.0 (+https://neonsportz.com/leagues/FM2)",
    "Accept": "application/json",
}

ENDPOINTS = {
    "league": f"{BASE_URL}/",
    "teams": f"{BASE_URL}/teams/",
    "standings": f"{BASE_URL}/standings/",
    "rankings": f"{BASE_URL}/rankings/",
    "games": f"{BASE_URL}/games/",
    "gotw": f"{BASE_URL}/games/gotw/",
    "passing": f"{BASE_URL}/stats/passing/",
    "rushing": f"{BASE_URL}/stats/rushing/",
    "receiving": f"{BASE_URL}/stats/receiving/",
    "defense": f"{BASE_URL}/stats/defense/",
    "kicking": f"{BASE_URL}/stats/kicking/",
    "punting": f"{BASE_URL}/stats/punting/",
    "news": f"{BASE_URL}/news/",
    "potw": f"{BASE_URL}/potw/",
    "transactions": f"{BASE_URL}/transactions/",
}


def fetch_json(url: str, max_retries: int = 3):
    for attempt in range(max_retries):
        try:
            req = Request(url, headers=HEADERS)
            with urlopen(req, timeout=20) as resp:
                raw = resp.read().decode("utf-8")
                return json.loads(raw)
        except HTTPError as err:
            if err.code == 429:
                retry_after = err.headers.get("Retry-After")
                wait_seconds = int(retry_after) if retry_after and retry_after.isdigit() else 10 * (attempt + 1)
                print(f"[429 Rate Limit] Waiting {wait_seconds}s for {url}...")
                time.sleep(min(wait_seconds, 60))
                continue
            print(f"[HTTP {err.code}] Failed to fetch {url}: {err.reason}")
            return None
        except (URLError, TimeoutError, json.JSONDecodeError) as err:
            print(f"[Error] Failed to fetch {url}: {err}")
            time.sleep(2)
    return None


def as_list(payload, keys=("items", "results", "data", "games", "teams", "standings", "players", "stats", "news", "transactions")):
    if isinstance(payload, list):
        return payload
    if isinstance(payload, dict):
        for k in keys:
            if isinstance(payload.get(k), list):
                return payload[k]
    return []


def main():
    raw_snapshot = {}
    for key, url in ENDPOINTS.items():
        data = fetch_json(url)
        if data is not None:
            raw_snapshot[key] = data
        time.sleep(0.4)

    with open("fm2_raw.json", "w", encoding="utf-8") as f:
        json.dump(raw_snapshot, f, indent=2)

    league_obj = raw_snapshot.get("league") if isinstance(raw_snapshot.get("league"), dict) else {}

    normalized = {
        "leagueAbbrev": "FM2",
        "leagueName": league_obj.get("name") or league_obj.get("displayName") or "The Fresh League",
        "currentWeek": league_obj.get("currentWeek") or league_obj.get("week") or league_obj.get("gameOfWeek") or "Live",
        "syncedAt": datetime.now(timezone.utc).isoformat(),
        "teams": as_list(raw_snapshot.get("teams")),
        "standings": as_list(raw_snapshot.get("standings")),
        "rankings": as_list(raw_snapshot.get("rankings")),
        "games": as_list(raw_snapshot.get("games")),
        "gotw": raw_snapshot.get("gotw"),
        "stats": {
            "passing": as_list(raw_snapshot.get("passing")),
            "rushing": as_list(raw_snapshot.get("rushing")),
            "receiving": as_list(raw_snapshot.get("receiving")),
            "defense": as_list(raw_snapshot.get("defense")),
            "kicking": as_list(raw_snapshot.get("kicking")),
            "punting": as_list(raw_snapshot.get("punting")),
        },
        "news": as_list(raw_snapshot.get("news")),
        "potw": as_list(raw_snapshot.get("potw")),
        "transactions": as_list(raw_snapshot.get("transactions")),
    }

    with open("fm2_data.json", "w", encoding="utf-8") as f:
        json.dump(normalized, f, indent=2)

    print("Synced fm2_raw.json and fm2_data.json successfully.")


if __name__ == "__main__":
    main()
