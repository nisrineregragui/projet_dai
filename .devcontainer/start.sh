set -eu
cd "$(dirname "$0")/../Projet"
umask 077
nohup .venv/bin/python start.py --no-browser > /tmp/maintai.log 2>&1 </dev/null &
pid=$!
for attempt in {1..60}; do
  kill -0 "$pid" || { tail -20 /tmp/maintai.log; exit 1; }
  if curl -fsS http://127.0.0.1:8090/health 2>/dev/null; then exit 0; fi
  sleep 1
done
exit 1
