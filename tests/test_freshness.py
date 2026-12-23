import importlib.util
from pathlib import Path
import datetime as dt
p = Path(__file__).parents[1] / "src" / "lead_generation.py"
spec = importlib.util.spec_from_file_location("lead_generation", p)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
now = dt.datetime(2026, 12, 24, 9, 0)
assert m.parse_published_date("2 days ago", now) == dt.date(2026,12,22)
assert m.parse_published_date("Dec 1, 2026", now) == dt.date(2026,12,1)
assert m.parse_published_date("2026-11-20", now) == dt.date(2026,11,20)
assert m.is_fresh_result({"date":"2 days ago"}, now)[0]
assert not m.is_fresh_result({"date":"45 days ago"}, now)[0]
assert not m.is_fresh_result({"title":"No date"}, now)[0]
print("PASS: relative, absolute, old and missing publication dates handled.")
