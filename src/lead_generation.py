from __future__ import annotations
import os, re, hashlib, datetime as dt, time, json, sys
from urllib.parse import urlparse, urlunparse, parse_qsl, urlencode
import requests
import gspread
from google.oauth2.service_account import Credentials

UA = "MARSPlanningPublicLeadResearch/1.0"
S = requests.Session()
S.headers.update({"User-Agent": UA, "Accept": "application/json"})

KEYWORDS = [
 "building planning", "building plan", "architectural design", "structural design",
 "construction consultancy", "RAJUK approval", "building design", "full building construction",
 "house plan", "looking for architect", "need structural engineer",
 "বিল্ডিং প্ল্যান করাতে চাই", "ভালো আর্কিটেক্ট", "রাজউক অনুমোদন",
 "বাড়ির ডিজাইন", "বাড়ি নির্মাণ করতে চাই", "স্ট্রাকচারাল ডিজাইন"
]
PLATFORM_QUERIES = {
 "Facebook": ["site:facebook.com"],
 "Quora": ["site:quora.com"],
 "LinkedIn": ["site:linkedin.com/posts OR site:linkedin.com/pulse"],
 "Public Forums": ["site:reddit.com OR site:forum.*"],
 "Google Search": [""]
}
BUY_INTENT = [
 "looking for","need","want to","who can","can anyone recommend","recommendation",
 "planning to build","i want to build","required","খুঁজছি","দরকার","করাতে চাই",
 "কে করে","কে করতে পারবেন","ভালো এজেন্সি","প্ল্যান করব","নির্মাণ করতে চাই"
]
HIGH_INTENT = [
 "need an architect","looking for an architect","need building plan","planning to build",
 "full building construction","rajuk approval","plan approval",
 "বিল্ডিং প্ল্যান করাতে চাই","বাড়ির প্ল্যান করাতে চাই","রাজউক অনুমোদন"
]
INFO_ONLY = ["what is","definition","tutorial","course","job circular","বিল্ডিং প্ল্যান কী","কোর্স","চাকরি"]

def clean(s): return re.sub(r"\s+"," ",str(s or "")).strip()

def normalize_url(url):
    p=urlparse(url)
    q=[(k,v) for k,v in parse_qsl(p.query,keep_blank_values=True)
       if not k.lower().startswith("utm_") and k.lower() not in {"fbclid","gclid"}]
    return urlunparse((p.scheme.lower(),p.netloc.lower(),p.path.rstrip("/") or "/", "",urlencode(q),""))

def platform(url):
    h=urlparse(url).netloc.lower()
    if "facebook.com" in h: return "Facebook"
    if "quora.com" in h: return "Quora"
    if "linkedin.com" in h: return "LinkedIn"
    if "reddit.com" in h: return "Public Forums"
    return "Google Search"

def make_queries():
    # Free-tier budget: exactly 2 SerpApi requests per run (3 runs/day ~= 180/month).
    # Query 1 targets indexed social/forum posts; query 2 broadens to public web pages.
    terms = [
        '"building plan" OR "building planning" OR "house plan" OR "architectural design"',
        '"structural design" OR "construction consultancy" OR "RAJUK approval" OR "need an architect"',
        '"বিল্ডিং প্ল্যান করাতে চাই" OR "বাড়ির ডিজাইন" OR "রাজউক অনুমোদন" OR "বাড়ি নির্মাণ করতে চাই"'
    ]
    # Rotate themes across the three daily scheduled slots using Bangladesh local hour.
    local_now = dt.datetime.now(dt.timezone(dt.timedelta(hours=6)))
    slot = 0 if local_now.hour < 12 else 1 if local_now.hour < 18 else 2
    term = terms[slot]
    social_sites = "(site:facebook.com OR site:quora.com OR site:linkedin.com/posts OR site:reddit.com)"
    return [
        f'{social_sites} ({term}) Bangladesh',
        f'({term}) Bangladesh building architect construction'
    ]

def score(title,snippet):
    t=clean(title+" "+snippet).lower()
    service=[k for k in KEYWORDS if k.lower() in t]
    intent=[k for k in BUY_INTENT if k.lower() in t]
    high=[k for k in HIGH_INTENT if k.lower() in t]
    info=[k for k in INFO_ONLY if k.lower() in t]
    n=min(35,len(service)*12)+min(35,len(intent)*12)+min(35,len(high)*18)
    if info and not intent: n-=35
    if "bangladesh" in t or any(x in t for x in ["dhaka","chattogram","sylhet","rajshahi","khulna"]): n+=8
    if any(x in t for x in ["quotation","budget","estimate","price","cost"]): n+=8
    n=max(0,min(100,n))
    return n,("HIGH" if n>=70 else "MEDIUM" if n>=40 else "LOW"),service,intent

def public_contacts(text):
    # Capture only contact data explicitly present in public snippets and labelled as contact info.
    t=clean(text)
    if not any(w in t.lower() for w in ["contact","call","whatsapp","email","যোগাযোগ","ফোন"]): return ""
    found=re.findall(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b",t,re.I)
    found += re.findall(r"(?:\+?880|0)1[3-9]\d{8}",t)
    return "; ".join(dict.fromkeys(found))

def search(query, api_key):
    r=S.get("https://serpapi.com/search.json",params={
        "engine":"google","q":query,"api_key":api_key,"gl":"bd","hl":"en","num":10
    },timeout=45)
    r.raise_for_status()
    data=r.json()
    if data.get("error"): raise RuntimeError(str(data["error"]))
    return data.get("organic_results",[])

def connect_sheet():
    raw=os.environ["GOOGLE_SERVICE_ACCOUNT_JSON"]
    info=json.loads(raw)
    creds=Credentials.from_service_account_info(info,scopes=[
      "https://www.googleapis.com/auth/spreadsheets",
      "https://www.googleapis.com/auth/drive"
    ])
    client=gspread.authorize(creds)
    sh=client.open_by_key(os.environ["GOOGLE_SHEET_ID"])
    return sh

def main():
    api_key=os.environ.get("SERPAPI_API_KEY","").strip()
    if not api_key: raise RuntimeError("Missing SERPAPI_API_KEY GitHub secret")
    sh=connect_sheet()
    ws=sh.worksheet("All Leads")
    existing=ws.col_values(1)
    known=set(existing[1:]) if existing else set()
    now=dt.datetime.now(dt.timezone(dt.timedelta(hours=6))).isoformat(timespec="seconds")
    new_rows=[]
    errors=[]
    for q in make_queries():
        try:
            for item in search(q,api_key):
                link=item.get("link","")
                if not link.startswith("http"): continue
                url=normalize_url(link)
                uid=hashlib.sha256(url.encode()).hexdigest()[:16].upper()
                if uid in known: continue
                title=clean(item.get("title"))
                snippet=clean(item.get("snippet"))
                points,level,services,intents=score(title,snippet)
                if points < 35: continue
                new_rows.append([
                  uid,now,item.get("date",""),"",platform(url),
                  "; ".join(services[:5]) or title[:160],"Bangladesh",points,level,
                  public_contacts(snippet),url,"New",now,"",
                  snippet[:900]
                ])
                known.add(uid)
            time.sleep(1)
        except Exception as e:
            errors.append(f"{q}: {e}")
    if new_rows:
        ws.append_rows(new_rows,value_input_option="USER_ENTERED")
    # Append one execution record to Daily Reports so the dashboard can chart
    # each of the three daily runs independently.
    daily = sh.worksheet("Daily Reports")
    daily.append_row([
      now,
      len(new_rows),
      sum(r[8]=="HIGH" for r in new_rows),
      sum(r[8]=="MEDIUM" for r in new_rows),
      sum(r[8]=="LOW" for r in new_rows),
      0, 0,
      "Automated cloud run; review lead rows before outreach."
    ], value_input_option="USER_ENTERED")
    print(json.dumps({
      "searches_run":len(make_queries()),"new_leads":len(new_rows),
      "high":sum(r[8]=="HIGH" for r in new_rows),
      "medium":sum(r[8]=="MEDIUM" for r in new_rows),
      "low":sum(r[8]=="LOW" for r in new_rows),
      "errors":errors[:5]
    },ensure_ascii=False,indent=2))
    if errors:
        print("Some search queries failed; see workflow logs.")
if __name__=="__main__":
    main()
