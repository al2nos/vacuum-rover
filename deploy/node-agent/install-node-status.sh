#!/usr/bin/env bash
# install-node-status.sh <wg-ip> — ставит node-status на узел (запускать с sudo).
# Пример: sudo bash install-node-status.sh 10.77.0.13
set -euo pipefail
WG="${1:-}"
[ -n "$WG" ] || { echo "usage: $0 <wg-ip>"; exit 1; }
DIR="$(cd "$(dirname "$0")" && pwd)"

install -d -m 755 /opt/node-status
install -m 755 "$DIR/node_status.py" /opt/node-status/agent.py
install -m 644 "$DIR/node-status@.service" /etc/systemd/system/node-status@.service

systemctl daemon-reload
systemctl enable --now "node-status@${WG}.service"
sleep 1
systemctl --no-pager --full status "node-status@${WG}.service" | head -5
curl -s -m 3 "http://${WG}:9101/status" || true
echo
