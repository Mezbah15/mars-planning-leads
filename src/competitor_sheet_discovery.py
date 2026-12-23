from __future__ import annotations
import os, json, requests, hashlib, datetime
from urllib.parse import urlparse

API_KEY = os.environ.get("SERPAPI_API_KEY", "").strip()
if not API_KEY:
    raise SystemExit("Missing SERPAPI_API_KEY")

# Search broadly for publicly indexed company/firm spreadsheets in Bangladesh.
# This discovers candidate links only; it does not scrape personal/customer records.
QUERIES = [
    'site:docs.google.com/spreadsheets Bangladesh (architecture OR architect OR "building planning" OR "building design" OR "structural design" OR "engineering consultancy")',
    'site:docs.google.com/spreadsheets Bangladesh ("construction company" OR "engineering firm" OR "architectural firm" OR "RAJUK" OR "building consultancy")',
]

session = requests.Session()
session.headers.update({"User-Agent": "MARSPlanningCompetitorSheetDiscovery/1.0"})
seen = set()
results = []
now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=6))).isoformat(timespec="seconds")

for query in QUERIES:
    response = session.get(
        "https://serpapi.com/search.json",
        params={
            "engine": "google",
            "q": query,
            "api_key": API_KEY,
            "gl": "bd",
            "google_domain": "google.com.bd",
            "hl": "en",
            "num": 10,
        },
        timeout=45,
    )
    response.raise_for_status()
    payload = response.json()
    if payload.get("error"):
        results.append({"query": query, "error": payload["error"]})
        continue

    for item in payload.get("organic_results", []):
        url = item.get("link", "")
        if "docs.google.com/spreadsheets" not in url:
            continue
        if url in seen:
            continue
        seen.add(url)
        title = item.get("title", "")
        snippet = item.get("snippet", "")
        results.append({
            "record_id": hashlib.sha256(url.encode()).hexdigest()[:16].upper(),
            "discovery_date_bdt": now,
            "title": title,
            "url": url,
            "snippet": snippet,
            "query": query,
            "access_status": "Not verified — check sharing permission manually",
            "data_policy": "Company-level public information only; do not collect personal/customer records without authorization",
        })

report = {
    "scope": "Bangladesh",
    "purpose": "Publicly indexed competitor/company spreadsheet discovery",
    "candidate_count": sum(1 for r in results if "url" in r),
    "results": results,
    "limitations": [
        "Search results are not a complete list of all firms or all public spreadsheets.",
        "A Google-indexed URL does not prove the sheet is currently public or accessible.",
        "Do not extract customer/person-level data from competitor sheets without authorization."
    ]
}
with open("competitor_sheet_candidates.json", "w", encoding="utf-8") as output:
    json.dump(report, output, ensure_ascii=False, indent=2)
print(json.dumps({
    "scope": report["scope"],
    "candidate_count": report["candidate_count"],
    "report_file": "competitor_sheet_candidates.json"
}, ensure_ascii=False, indent=2))
