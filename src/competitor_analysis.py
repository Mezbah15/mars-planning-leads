from __future__ import annotations
import os, json, requests, datetime as dt, urllib.parse, hashlib

API_KEY = os.environ.get("SERPAPI_API_KEY", "").strip()
if not API_KEY:
    raise SystemExit("Missing SERPAPI_API_KEY")

# Initial Bangladesh building-planning / architecture / engineering competitor set.
# Add or edit companies as the user confirms the relevant direct competitors.
COMPETITORS = [
    {"name":"Green Architect","website":"https://greenarchitectbd.com/","category":"Building planning / architecture"},
    {"name":"BTI Bangladesh","website":"https://www.btibd.com/","category":"Adjacent competitor: real estate / property development"},
    {"name":"API Engineering","website":"https://apiengineeringltd.com/","category":"Architectural / structural design consultancy"},
    {"name":"Architekton (Pvt.) Ltd.","website":"https://www.architekton.com.bd/","category":"Architecture / structural / construction planning"},
    {"name":"Heritages Group","website":"https://heritagesgroup.com/","category":"Architecture / engineering / construction consultancy"},
    {"name":"Inventure Architects & Engineers","website":"https://inventurearch.com/","category":"Architecture / interior / engineering"},
    {"name":"Decent Architect and Engineering","website":"https://decentarchitect.com.bd/","category":"Building design / engineering consultancy"},
    {"name":"Mantissa Design & Consultant","website":"https://mantissadesign.com/","category":"Architecture / engineering consultancy"},
    {"name":"BUILDBD Engineering","website":"https://build-bd.com/","category":"Architecture / engineering / construction"},
    {"name":"Doric Design & Architect","website":"https://dda-bd.com/","category":"Structural / architectural engineering"},
    {"name":"SPACE Architects, Engineers & Planners","website":"","category":"Architecture / planning / engineering"},
    {"name":"VOLUMEZERO Limited","website":"","category":"Architecture / design"},
    {"name":"Barnomala Architects & Interior","website":"","category":"Architecture / interior / construction"}
]

session = requests.Session()
session.headers.update({"User-Agent":"MARSPlanningCompetitorIntel/1.0"})
now = dt.datetime.now(dt.timezone(dt.timedelta(hours=6)))
today = now.date().isoformat()
records = []

def search_recent(company):
    query = (
        f'"{company["name"]}" Bangladesh '
        '(architecture OR "building planning" OR "structural design" OR construction OR consultancy)'
    )
    response = session.get(
        "https://serpapi.com/search.json",
        params={
            "engine":"google","q":query,"api_key":API_KEY,
            "gl":"bd","google_domain":"google.com.bd","hl":"en",
            "num":10,"tbs":"qdr:m"
        },
        timeout=45
    )
    response.raise_for_status()
    data = response.json()
    if data.get("error"):
        raise RuntimeError(data["error"])
    return query, data.get("organic_results", [])

for company in COMPETITORS:
    meta_url = "https://www.facebook.com/ads/library/?" + urllib.parse.urlencode({
        "active_status":"active","ad_type":"ALL","country":"BD","q":company["name"]
    })
    google_ads_url = "https://adstransparency.google.com/"
    try:
        query, results = search_recent(company)
        recent = []
        for item in results:
            recent.append({
                "title":item.get("title",""),
                "url":item.get("link",""),
                "date":item.get("date",""),
                "snippet":item.get("snippet","")
            })
        status = "Recent public web mentions found" if recent else "No recent indexed mentions found"
        error = ""
    except Exception as exc:
        query, recent, status, error = "", [], "Search error", str(exc)

    records.append({
        "record_id":hashlib.sha256(company["name"].encode()).hexdigest()[:12].upper(),
        "checked_date_bdt":today,
        "company":company["name"],
        "category":company["category"],
        "website":company["website"],
        "recent_web_activity":status,
        "recent_result_count":len(recent),
        "recent_result_links":json.dumps(recent,ensure_ascii=False),
        "meta_ad_library_search":meta_url,
        "meta_active_ad_count":"MANUAL CHECK REQUIRED",
        "google_ads_transparency_search":google_ads_url,
        "google_active_ad_count":"MANUAL CHECK REQUIRED",
        "creative_notes":"",
        "offer_or_cta":"",
        "search_error":error
    })

report = {
    "generated_at_bdt":now.isoformat(timespec="seconds"),
    "scope":"Bangladesh",
    "recent_web_activity_window":"Past 30 days",
    "competitors":records,
    "ad_count_methodology":{
        "meta":"Open each Meta Ad Library search link, confirm Country=Bangladesh and Active ads, then count distinct Ad IDs. The public library shows active commercial ads, but its general API does not provide unrestricted programmatic commercial-ad reporting for Bangladesh.",
        "google":"Open Google Ads Transparency Center and search advertiser name or official domain. Count distinct visible ads where available.",
        "warning":"Ad counts are not inferred from search results. Counts must be checked in the official transparency interfaces; ad count is not spend, reach, impressions or conversions."
    }
}
with open("competitor_analysis.json","w",encoding="utf-8") as f:
    json.dump(report,f,ensure_ascii=False,indent=2)
print(json.dumps({
    "competitors_checked":len(records),
    "recent_window":"30 days",
    "report_file":"competitor_analysis.json",
    "ad_counts":"Manual verification links generated; no fabricated counts"
},ensure_ascii=False,indent=2))
