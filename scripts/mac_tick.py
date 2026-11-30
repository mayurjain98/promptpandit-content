"""Runs every 5 minutes on the Mac (launchd job in.promptpandit.tick).

1. Publish trigger. GitHub's own scheduler for publish.yml is unreliable, so
   when a queued post is due (per origin/main) and not yet posted, ask GitHub
   to run the Publish workflow now. Each item is triggered at most once every
   25 minutes; publish.py itself never posts an item twice.
2. Comment-to-DM bot (scripts/comment_dm.py).

It reads the queue from origin/main with `git show`, so it never touches your
working folder (safe while you're running /weekly).

Install / remove:  scripts/mac_job.sh install | uninstall | status
Log:               ~/Library/Logs/promptpandit.log
"""
import json
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATE = ROOT / "data" / "local" / "trigger_state.json"
GH = str(Path.home() / "bin" / "gh")
RETRIGGER_AFTER = timedelta(minutes=25)


def sh(*cmd, check=True) -> str:
    return subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, check=check).stdout


def from_main(path: str, default):
    try:
        return json.loads(sh("git", "show", f"origin/main:{path}"))
    except (subprocess.CalledProcessError, json.JSONDecodeError):
        return default


def trigger_due_posts():
    sh("git", "fetch", "-q", "origin", "main")
    if sh("git", "ls-tree", "--name-only", "origin/main", "data/pause.flag").strip():
        print("paused (data/pause.flag)")
        return
    schedule = from_main("content/queue/schedule.json", {"items": []})
    done = {e["id"] for e in from_main("data/publish_log.json", []) if e.get("status") == "published"}
    now = datetime.now(timezone.utc)
    due = [i["id"] for i in schedule["items"]
           if i.get("status") == "queued" and i["id"] not in done
           and datetime.fromisoformat(i["publish_at_utc"]) <= now]
    if not due:
        return
    state = json.loads(STATE.read_text()) if STATE.exists() else {}
    last = max((datetime.fromisoformat(state[i]) for i in due if i in state), default=None)
    if last and now - last < RETRIGGER_AFTER:
        print(f"due {due}, triggered {int((now - last).total_seconds() // 60)} min ago; waiting")
        return
    sh(GH, "workflow", "run", "publish.yml", "-f", "dry_run=false")
    print(f"triggered Publish for {due}")
    for i in due:
        state[i] = now.isoformat()
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(state, indent=2) + "\n")


def main():
    print(f"--- {datetime.now():%Y-%m-%d %H:%M}")
    for step in (trigger_due_posts,
                 lambda: print(sh(sys.executable, "scripts/comment_dm.py", check=False).strip())):
        try:
            step()
        except Exception as e:   # one failing step shouldn't stop the other
            print(f"error: {e}")


if __name__ == "__main__":
    main()
