#!/usr/bin/env bash
# Serve the app publicly over the ngrok static domain so Google sign-in works from
# ANY device (phone, other laptop, on or off your Wi-Fi). Domain + Client ID are
# hard-coded below. Requires ngrok installed and its authtoken configured once
# (`ngrok config add-authtoken <token>`).
#
#   ./serve_public.sh
#
# Then open:  https://iron-jailer-residency.ngrok-free.dev
set -e

PORT=8000
DOMAIN="iron-jailer-residency.ngrok-free.dev"
export GOOGLE_CLIENT_ID="910458235447-36ljljup4fscd0q3m02o6aqou5ake9ph.apps.googleusercontent.com"

cd "$(dirname "$0")"

# Free the port if a previous run is still holding it.
if lsof -ti "tcp:$PORT" >/dev/null 2>&1; then
  echo "Port $PORT busy — stopping the old server..."
  lsof -ti "tcp:$PORT" | xargs kill 2>/dev/null || true
  sleep 1
fi

echo "Starting app on http://localhost:$PORT ..."
python3 -m src.server "$PORT" &
SERVER_PID=$!
trap 'echo; echo "Stopping..."; kill $SERVER_PID 2>/dev/null' EXIT INT TERM
sleep 1

echo "Opening public tunnel:  https://$DOMAIN"
echo "(Ctrl+C stops both the app and the tunnel.)"
echo
# Newer ngrok uses --url; older uses --domain. Pick whichever this install supports.
if ngrok http --help 2>&1 | grep -q -- '--url'; then
  ngrok http --url="https://$DOMAIN" "$PORT"
else
  ngrok http --domain="$DOMAIN" "$PORT"
fi
