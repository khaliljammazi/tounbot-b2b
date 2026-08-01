"""Scheduled safe refresh: audit the JSON, then load only valid data."""
import json
import sys
from data_quality import audit
from data_loader import load_data


report = audit()
print(json.dumps(report, ensure_ascii=False, indent=2))
if not report["passed"]:
    print("[REFRESH] Audit failed; existing MySQL data was preserved.")
    sys.exit(1)
if not load_data():
    sys.exit(2)
print("[REFRESH] Data refreshed successfully.")
