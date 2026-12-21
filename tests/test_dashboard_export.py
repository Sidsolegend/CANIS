"""
test_dashboard_export.py - the study CSVs must match what was logged.

Runs the dashboard in a SUBPROCESS (it binds its singletons at import) with its event log in a temp folder.

Asserts:
  * every field the dashboard logs has a column in /export/events.csv;
  * a detection's own "ts" (the camera node's clock) never replaces the log's timestamp, which would corrupt session times.
"""

import os
import subprocess
import sys

_REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

_SCRIPT = r'''
import csv, io, os, sys, time
sys.path.insert(0, os.path.join(os.environ["CANIS_REPO"], "dashboard"))
import app as dashboard

c = dashboard.app.test_client()

def post(path, body):
    r = c.post(path, json=body)
    assert r.status_code == 200, (path, r.get_data(as_text=True))

post("/config", {"fw": "test", "observe_only": 0, "exposure_level": 0})
post("/ingest", {"state": "CALM", "arousal": 5, "uptime_sec": 50})
post("/ingest", {"state": "AROUSAL", "arousal": 25, "uptime_sec": 1, "reward_count": 1, "jam_count": 1, "exposure_level": 1})
post("/exposure/arm", {"level": 1})
post("/exposure/confirm", {"level": 1})
post("/bark", {"event": "bark", "duration_s": 0.6, "peak_db": -3.0})
post("/bark", {"event": "quiet", "barks": 2})
post("/bark", {"event": "mic_lost"})
post("/detect", {"zone": "kitchen", "dog_present": True, "bearing_deg": 5.0, "distance_m": 1.5,
                 "confidence": 0.9, "node_id": "cam", "ts": 1.0})

rows = list(csv.DictReader(io.StringIO(c.get("/export/events.csv").get_data(as_text=True))))
logged = dashboard._load_events()
missing = {k for e in logged for k in e} - set(rows[0])
assert not missing, "logged but not exported: %s" % sorted(missing)
bark = next(r for r in rows if r["type"] == "bark")
assert (bark["duration_s"], bark["peak_db"]) == ("0.6", "-3.0")

seen = next(e for e in logged if e["type"] == "zone_seen")
assert abs(seen["ts"] - time.time()) < 60, seen
assert seen["capture_ts"] == 1.0
session = next(csv.DictReader(io.StringIO(c.get("/export/sessions.csv").get_data(as_text=True))))
assert float(session["duration_s"]) < 60, session["duration_s"]
print("EXPORT OK")
'''


def test_csv_exports_match_the_log(tmp_path):
    env = dict(os.environ, CANIS_REPO=_REPO, CANIS_MOBILE_ENABLED="0", CANIS_TOKEN="", CANIS_LOG_DIR=str(tmp_path))
    p = subprocess.run([sys.executable, "-c", _SCRIPT], env=env, capture_output=True, text=True, timeout=60)
    assert p.returncode == 0, "\n--- stdout ---\n%s\n--- stderr ---\n%s" % (p.stdout, p.stderr)
    assert "EXPORT OK" in p.stdout
