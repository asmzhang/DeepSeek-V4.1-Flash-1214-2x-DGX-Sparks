#!/usr/bin/env bash
# sparkDash model-launcher wrapper for dsv41-glp152 (production DS).
# Start/stop go through systemd so boot behaviour, Restart= and ExecStop stay intact.
# While the unit is active this process stays alive; that is how sparkDash Models
# reports "running". When the unit stops, the wrapper exits and Models shows stopped.
set -uo pipefail
echo "[sparkdash] systemctl start dsv41-glp152.service (sudo -n)"
if ! sudo -n /usr/bin/systemctl start dsv41-glp152.service; then
  echo "[sparkdash] systemctl start failed" >&2
  exit 1
fi
echo "[sparkdash] unit start requested; API 8888 may take ~3 minutes to become healthy (watch the LLM 8888 tile)"
echo "[sparkdash] watching until the unit is no longer active"
while systemctl is-active --quiet dsv41-glp152.service; do sleep 3; done
echo "[sparkdash] unit is no longer active"
