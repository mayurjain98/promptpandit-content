#!/bin/bash
# Install, remove or check the Mac background job that runs scripts/mac_tick.py
# every 5 minutes (publish trigger + comment-to-DM bot).
#   scripts/mac_job.sh install | uninstall | status
# It runs only while the Mac is on and awake; after sleep it runs on wake.
set -e
LABEL=in.promptpandit.tick
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
LOG="$HOME/Library/Logs/promptpandit.log"

case "$1" in
  install)
    mkdir -p "$HOME/Library/LaunchAgents"
    cat > "$PLIST" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>$LABEL</string>
  <key>ProgramArguments</key><array>
    <string>$ROOT/.venv/bin/python</string><string>-W</string><string>ignore</string>
    <string>$ROOT/scripts/mac_tick.py</string>
  </array>
  <key>WorkingDirectory</key><string>$ROOT</string>
  <key>EnvironmentVariables</key><dict>
    <key>PATH</key><string>$HOME/bin:/usr/local/bin:/usr/bin:/bin</string>
  </dict>
  <key>StartInterval</key><integer>300</integer>
  <key>RunAtLoad</key><true/>
  <key>StandardOutPath</key><string>$LOG</string>
  <key>StandardErrorPath</key><string>$LOG</string>
</dict></plist>
EOF
    launchctl unload "$PLIST" 2>/dev/null || true
    launchctl load "$PLIST"
    echo "Installed. Log: $LOG" ;;
  uninstall)
    launchctl unload "$PLIST" 2>/dev/null || true
    rm -f "$PLIST"
    echo "Removed." ;;
  status)
    launchctl list | grep "$LABEL" || echo "not installed"
    tail -n 15 "$LOG" 2>/dev/null || true ;;
  *) echo "usage: $0 install | uninstall | status"; exit 1 ;;
esac
