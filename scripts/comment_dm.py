"""Comment-to-DM bot: reply to keyword comments with the free reward.

When someone comments a keyword (INTRO, SSC, BANK, UPSC, CAT, PLACEMENT, ...
see content/rewards/rewards.json) on one of our posts from the last 7 days:
  1. send them ONE private reply (DM) with the reward link
  2. reply publicly to the comment ("DM check karo ✅"), which also helps reach
Every handled comment is logged by its id in data/local/dm_log.json
(git-ignored; no usernames stored), so nobody gets two DMs.

Instagram rules this respects:
  * a private reply is allowed once per comment, within 7 days of it
  * our own comments are ignored
  * at most MAX_PER_RUN DMs per run, to stay well inside rate limits

Needs: IG_ACCESS_TOKEN, IG_USER_ID (.env), and "Allow access to messages"
switched on in the Instagram app (Settings > Messages and story replies >
Message controls > Connected tools).

Usage:  .venv/bin/python scripts/comment_dm.py [--dry-run]
"""
import argparse
import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests
import yaml
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")
CONFIG = yaml.safe_load((ROOT / "config.yaml").read_text())
REWARDS = json.loads((ROOT / "content" / "rewards" / "rewards.json").read_text())["rewards"]
LOG = ROOT / "data" / "local" / "dm_log.json"
API = f"https://graph.facebook.com/{os.getenv('IG_API_VERSION', 'v24.0')}"
TOKEN = os.getenv("IG_ACCESS_TOKEN", "")
IG_ID = os.getenv("IG_USER_ID", "")
HANDLE = CONFIG["account"]["handle"].lstrip("@").lower()
BASE = CONFIG["rewards"]["base_url"].rstrip("/")
WINDOW = timedelta(days=7)
MAX_PER_RUN = 25
MAX_TRIES = 3          # give up on a comment after 3 failed DM attempts

KEYWORDS = {r["keyword"].upper(): r for r in REWARDS}


def api(method, path, **kw):
    kw.setdefault("params", {})["access_token"] = TOKEN
    r = requests.request(method, f"{API}/{path}", timeout=30, **kw)
    d = r.json() if r.content else {}
    if "error" in d:
        raise RuntimeError(f"{d['error'].get('message')} (code {d['error'].get('code')})")
    return d


def paged(path, **params):
    """All pages of a list endpoint."""
    d = api("GET", path, params=params)
    while True:
        yield from d.get("data", [])
        nxt = d.get("paging", {}).get("next")
        if not nxt:
            return
        d = requests.get(nxt, timeout=30).json()


def match_keyword(text: str):
    """First known keyword in the comment, as a whole word, any case ('intro', '#SSC', 'Bank!')."""
    for word in re.findall(r"[A-Za-z]+", text or ""):
        if word.upper() in KEYWORDS:
            return word.upper()
    return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true", help="show what would be sent, send nothing")
    a = ap.parse_args()
    if not (TOKEN and IG_ID):
        print("IG_ACCESS_TOKEN / IG_USER_ID missing")
        return 1

    log = json.loads(LOG.read_text()) if LOG.exists() else {}
    now = datetime.now(timezone.utc)
    sent = 0
    blocked = False   # set when DMs are switched off for the whole account
    for m in api("GET", f"{IG_ID}/media", params={"fields": "id,timestamp", "limit": 30})["data"]:
        if blocked:
            break
        if now - datetime.strptime(m["timestamp"], "%Y-%m-%dT%H:%M:%S%z") > WINDOW:
            continue
        for c in paged(f"{m['id']}/comments", fields="id,text,username,timestamp", limit=50):
            if (c.get("username") or "").lower() == HANDLE:
                continue
            entry = log.get(c["id"], {})
            if entry.get("dm") == "sent" or entry.get("tries", 0) >= MAX_TRIES:
                continue
            kw = match_keyword(c.get("text"))
            if not kw:
                continue
            if now - datetime.strptime(c["timestamp"], "%Y-%m-%dT%H:%M:%S%z") > WINDOW:
                continue   # too old for a private reply
            if sent >= MAX_PER_RUN:
                print(f"reached {MAX_PER_RUN} DMs this run; the rest go next run")
                break
            r = KEYWORDS[kw]
            msg = r["dm"].replace("{url}", f"{BASE}/{r['slug']}.html")
            print(f"{c['id']} on {m['id']}: '{kw}'{'  [DRY RUN]' if a.dry_run else ''}")
            if a.dry_run:
                continue
            entry |= {"media_id": m["id"], "keyword": kw, "tries": entry.get("tries", 0) + 1,
                      "at": now.isoformat()}
            try:
                api("POST", f"{IG_ID}/messages",
                    json={"recipient": {"comment_id": c["id"]}, "message": {"text": msg}})
                entry["dm"] = "sent"
                sent += 1
                print("  DM sent")
            except Exception as e:
                entry["dm"] = "error"
                entry["error"] = str(e)[:300]
                print(f"  DM failed: {e}")
                if "disabled access" in str(e):
                    # Account-wide setting ("Allow access to messages" is off), not a
                    # problem with this comment: don't use up its tries, and stop this
                    # run. Once the setting is on, the next run sends it.
                    entry["tries"] -= 1
                    log[c["id"]] = entry
                    print("  Turn on Allow access to messages in the Instagram app.")
                    blocked = True
                    break
            if entry["dm"] == "sent" and not entry.get("replied"):
                try:
                    api("POST", f"{c['id']}/replies", params={"message": r["public_reply"]})
                    entry["replied"] = True
                    print("  public reply posted")
                except Exception as e:
                    print(f"  public reply failed: {e}")
            log[c["id"]] = entry

    if not a.dry_run:
        LOG.parent.mkdir(parents=True, exist_ok=True)
        LOG.write_text(json.dumps(log, indent=2) + "\n")
    print(f"done: {sent} DMs sent")
    return 0


if __name__ == "__main__":
    sys.exit(main())
