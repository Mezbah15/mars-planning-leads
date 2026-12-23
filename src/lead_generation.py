from __future__ import annotations
import os, re, hashlib, datetime as dt, time, json, sys
from urllib.parse import urlparse, urlunparse, parse_qsl, urlencode
import requests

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
 "LinkedIn": ["site:linkedin.com/posts"],
 "Public Forums": ["site:forum.*"]
}

DHAKA_TERMS = [
    "dhaka", "ঢাকা", "uttara", "উত্তরা", "gulshan", "গুলশান",
    "banani", "বনানী", "dhanmondi", "ধানমন্ডি", "mirpur", "মিরপুর",
    "bashundhara", "বসুন্ধরা", "mohammadpur", "মোহাম্মদপুর",
    "badda", "বাড্ডা", "aftabnagar", "আফতাবনগর", "purbachal", "পূর্বাচল",
    "jatrabari", "যাত্রাবাড়ী", "savar", "সাভার", "keraniganj", "কেরানীগঞ্জ"
]
BANGLADESH_TERMS = DHAKA_TERMS + [
    "bangladesh", "বাংলাদেশ", "chattogram", "চট্টগ্রাম", "sylhet", "সিলেট",
    "rajshahi", "রাজশাহী", "khulna", "খুলনা", "gazipur", "গাজীপুর",
    "narayanganj", "নারায়ণগঞ্জ", "cumilla", "কুমিল্লা", "rangpur", "রংপুর",
    "barishal", "বরিশাল", "mymensingh", "ময়মনসিংহ"
]
FOREIGN_TERMS = [
    "india", "indian", "pakistan", "pakistani", "usa", "united states",
    "uk", "united kingdom", "canada", "australia", "uae", "dubai",
    "saudi arabia", "singapore", "malaysia", "nepal", "sri lanka"
]

BUY_INTENT = [
    # English: direct requests, recommendations, planning and help-seeking
    "looking for an architect", "need an architect", "need a structural engineer",
    "can anyone recommend", "please recommend", "any recommendation for",
    "who can design", "who can prepare", "where can i find",
    "planning to build", "i want to build", "we want to build",
    "i need a building plan", "need a house plan", "looking for a contractor",
    "need construction consultancy", "need rajuk approval", "help me find",
    "looking for a construction company", "need a construction company",
    "which agency", "which company can", "any good architect",
    # Bangla / Banglish: direct buyer signals
    "বিল্ডিং প্ল্যান করাতে চাই", "বাড়ির প্ল্যান করাতে চাই",
    "বাড়ি নির্মাণ করতে চাই", "বাড়ি করতে চাই", "ডিজাইন করাতে চাই",
    "আর্কিটেক্ট খুঁজছি", "আর্কিটেক্ট দরকার", "ইঞ্জিনিয়ার খুঁজছি",
    "স্ট্রাকচারাল ডিজাইন করাতে চাই", "রাজউক অনুমোদন করাতে চাই",
    "কেউ কি ভালো", "কেউ কি জানেন", "কেউ কি সাজেস্ট",
    "ভালো আর্কিটেক্ট কে", "ভালো এজেন্সি কোনটা", "কোন এজেন্সি ভালো",
    "কে করে দিতে পারবেন", "কে সাহায্য করতে পারবেন",
    "কে হেল্প করতে পারবেন", "কেউ হেল্প করতে পারবেন",
    "কোথায় পাব", "কাউকে খুঁজছি", "সার্ভিস নিতে চাই",
    "পরামর্শ চাই", "সাজেশন চাই", "রেকমেন্ড করবেন",
    "কনস্ট্রাকশন কোম্পানি খুঁজছি", "ভালো কনস্ট্রাকশন কোম্পানি",
    # Common Banglish
    "valo architect ke", "bhalo agency konta", "ke help korte parbe",
    "building plan korate chai", "architect khujchi", "engineer dorkar",
    "ke kore dite parbe", "kothay pabo"
]
PROVIDER_SIGNALS = [
    "we provide", "we offer", "our services", "our projects",
    "our portfolio", "our recent projects", "contact us for",
    "get a free consultation", "leading architectural firm",
    "building design company", "our team", "our completed projects",
    "services include", "hire our team",
    "আমরা করে থাকি", "আমাদের সার্ভিস", "আমাদের প্রতিষ্ঠান",
    "আমাদের প্রজেক্ট", "আমাদের কাজ", "যোগাযোগ করুন",
    "সেবা প্রদান করি", "আমাদের টিম", "নির্মাণ প্রতিষ্ঠান"
]
INFO_ONLY = [
    "what is", "definition", "tutorial", "course", "job circular",
    "বিল্ডিং প্ল্যান কী", "কোর্স", "চাকরি", "কিভাবে আর্কিটেক্ট হব"
]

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
    if "reddit.com" in h: return "Excluded"
    if "forum." in h: return "Public Forums"
    return "Google Search"



def make_queries():
    """
    Two searches per scheduled run, Bangladesh-only with Dhaka emphasis.
    Reddit is deliberately excluded from all search domains.
    """
    sites = "(site:facebook.com OR site:quora.com OR site:linkedin.com/posts OR site:linkedin.com/pulse)"
    exclusions = "-reddit -jobs -hiring -vacancy -careers -portfolio -our-projects"
    dhaka = '("Dhaka" OR "ঢাকা" OR "Uttara" OR "উত্তরা" OR "Gulshan" OR "Mirpur" OR "Dhanmondi" OR "Bashundhara" OR "Purbachal")'
    bangla = (
        f'{sites} '
        '("বিল্ডিং প্ল্যান করাতে চাই" OR "বাড়ি নির্মাণ করতে চাই" '
        'OR "ভালো আর্কিটেক্ট কে" OR "ভালো এজেন্সি কোনটা" '
        'OR "কেউ কি সাজেস্ট" OR "রাজউক অনুমোদন করাতে চাই" '
        'OR "কোথায় পাব" OR "কাউকে খুঁজছি") '
        f'{dhaka} Bangladesh {exclusions}'
    )
    english = (
        f'{sites} '
        '("looking for an architect" OR "need a building plan" '
        'OR "can anyone recommend an architect" '
        'OR "planning to build a house" '
        'OR "need a structural engineer" '
        'OR "which agency is good" OR "where can I find an architect") '
        f'{dhaka} Bangladesh {exclusions}'
    )
    return [bangla, english]



def is_bangladesh_relevant(title, snippet, url):
    """
    Accept only Bangladesh/Dhaka-context results.
    Explicit foreign-country context is rejected. Dhaka is preferred,
    but other named Bangladesh cities remain eligible as secondary leads.
    """
    text = clean(f"{title} {snippet} {url}").lower()
    if any(term in text for term in FOREIGN_TERMS):
        return False
    return any(term in text for term in BANGLADESH_TERMS)

def score(title, snippet):
    """
    Strict buyer-only scoring.
    Service keywords alone never qualify a result.
    Provider/competitor pages are rejected unless the page also contains
    a clear independent buyer request.
    """
    t = clean(title + " " + snippet).lower()
    service = [k for k in KEYWORDS if k.lower() in t]
    intent = [k for k in BUY_INTENT if k.lower() in t]
    provider = [k for k in PROVIDER_SIGNALS if k.lower() in t]
    info = [k for k in INFO_ONLY if k.lower() in t]

    # No explicit buyer intent: do not save it, even if it mentions services.
    if not intent:
        return 0, "LOW", service, intent

    # Exclude competitors/providers unless a genuine buyer request is also visible.
    # In this strict version, any provider language strongly reduces the score.
    n = 48
    n += min(24, len(service) * 8)
    n += min(16, max(0, len(intent) - 1) * 8)

    if any(x in t for x in [
        "budget", "quotation", "estimate", "price", "cost",
        "বাজেট", "খরচ", "টাকা", "কত লাগবে"
    ]):
        n += 8
    if any(x in t for x in DHAKA_TERMS):
        n += 15  # Dhaka-first prioritization
    elif any(x in t for x in BANGLADESH_TERMS):
        n += 6   # Other Bangladesh locations remain secondary

    if provider:
        n -= 45
    if info and not any(x in t for x in [
        "i need", "looking for", "recommend", "করাতে চাই", "খুঁজছি",
        "দরকার", "কে পারবেন", "কোথায় পাব"
    ]):
        n -= 30

    n = max(0, min(100, n))
    level = "HIGH" if n >= 75 else "MEDIUM" if n >= 55 else "LOW"
    return n, level, service, intent

def public_contacts(text):
    # Capture only contact data explicitly present in public snippets and labelled as contact info.
    t=clean(text)
    if not any(w in t.lower() for w in ["contact","call","whatsapp","email","যোগাযোগ","ফোন"]): return ""
    found=re.findall(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b",t,re.I)
    found += re.findall(r"(?:\+?880|0)1[3-9]\d{8}",t)
    return "; ".join(dict.fromkeys(found))

def search(query, api_key):
    r=S.get("https://serpapi.com/search.json",params={
        "engine":"google","q":query,"api_key":api_key,
        "gl":"bd","google_domain":"google.com.bd","hl":"en","num":10
    },timeout=45)
    r.raise_for_status()
    data=r.json()
    if data.get("error"): raise RuntimeError(str(data["error"]))
    return data.get("organic_results",[])


def sync_to_google_sheets(rows, run_summary):
    """Send leads to the token-protected Google Apps Script Web App."""
    endpoint = os.environ.get("GOOGLE_APPS_SCRIPT_URL", "").strip()
    token = os.environ.get("MARS_SHEETS_SYNC_TOKEN", "").strip()
    if not endpoint or not token:
        raise RuntimeError(
            "Missing GOOGLE_APPS_SCRIPT_URL or MARS_SHEETS_SYNC_TOKEN GitHub Actions secret."
        )
    payload = {"token": token, "leads": rows, "run_summary": run_summary}
    response = S.post(endpoint, json=payload, timeout=60, allow_redirects=True)
    response.raise_for_status()
    try:
        result = response.json()
    except ValueError as exc:
        raise RuntimeError(
            "Apps Script did not return JSON. Check Web App deployment access and /exec URL."
        ) from exc
    if not result.get("ok"):
        raise RuntimeError("Google Sheets sync failed: " + str(result.get("error", "unknown error")))
    return result


def main():
    api_key = os.environ.get("SERPAPI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("Missing SERPAPI_API_KEY GitHub Actions secret")

    now = dt.datetime.now(dt.timezone(dt.timedelta(hours=6))).isoformat(timespec="seconds")
    new_rows = []
    seen_this_run = set()
    errors = []

    queries = make_queries()
    for query in queries:
        try:
            for item in search(query, api_key):
                link = item.get("link", "")
                if not link.startswith("http"):
                    continue
                url = normalize_url(link)
                if "reddit.com" in urlparse(url).netloc.lower():
                    continue
                title = clean(item.get("title"))
                snippet = clean(item.get("snippet"))
                if not is_bangladesh_relevant(title, snippet, url):
                    continue
                lead_id = hashlib.sha256(url.encode()).hexdigest()[:16].upper()
                if lead_id in seen_this_run:
                    continue

                points, level, services, intents = score(title, snippet)
                if points < 45 or not intents:
                    continue

                evidence = "Buyer intent: " + "; ".join(intents[:4])
                new_rows.append([
                    lead_id, now, item.get("date", ""), "", platform(url),
                    "; ".join(services[:5]) or title[:160], "Bangladesh",
                    points, level, public_contacts(snippet), url, "New", now,
                    evidence, snippet[:900]
                ])
                seen_this_run.add(lead_id)
            time.sleep(1)
        except Exception as exc:
            errors.append(f"{query}: {exc}")

    summary = {
        "date": now,
        "total_new_leads": len(new_rows),
        "high": sum(row[8] == "HIGH" for row in new_rows),
        "medium": sum(row[8] == "MEDIUM" for row in new_rows),
        "low": sum(row[8] == "LOW" for row in new_rows),
        "note": "Bangladesh-only buyer-intent search; Dhaka prioritized; Reddit excluded. Review original public post before outreach."
    }

    sync_result = sync_to_google_sheets(new_rows, summary)
    print("Google Sheets sync:", json.dumps(sync_result, ensure_ascii=False))
    print(json.dumps({
        "searches_run": len(queries),
        "new_leads_submitted": len(new_rows),
        "high": summary["high"],
        "medium": summary["medium"],
        "low": summary["low"],
        "search_errors": errors[:5]
    }, ensure_ascii=False, indent=2))

    if errors:
        print("WARNING: Some search queries failed; inspect the workflow log.")

if __name__=="__main__":
    main()
