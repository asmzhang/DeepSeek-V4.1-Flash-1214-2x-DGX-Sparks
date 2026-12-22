#!/usr/bin/env bash
# sparkDash model-launcher stop wrapper for dsv41-glp152: systemd runs ExecStop (./stop.sh).
set -euo pipefail
echo "[sparkdash] systemctl stop dsv41-glp152.service (sudo -n)"
exec sudo -n /usr/bin/systemctl stop dsv41-glp152.service
