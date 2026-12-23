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
    "looking for an architect", "need an architect", "need a structural engineer",
    "looking for a structural engineer", "need architectural design",
    "need a building plan", "need a house plan", "looking for a building designer",
    "looking for a construction company", "need construction consultancy",
    "need help with rajuk approval", "can anyone recommend an architect",
    "recommend a structural engineer", "planning to build a house",
    "planning to construct a building", "want to build a residential building",
    "who can prepare my building plan", "who can design my house",
    "need an engineer for my building", "architect required for house",
    "বিল্ডিং প্ল্যান করাতে চাই", "বাড়ির প্ল্যান করাতে চাই",
    "বাড়ির নকশা করাতে চাই", "বাড়ির ডিজাইন করাতে চাই",
    "আর্কিটেক্ট খুঁজছি", "আর্কিটেক্ট দরকার", "স্থপতি খুঁজছি",
    "স্ট্রাকচারাল ডিজাইন করাতে চাই", "স্ট্রাকচারাল ইঞ্জিনিয়ার দরকার",
    "বিল্ডিং ডিজাইন করাতে চাই", "বাড়ি নির্মাণের জন্য ইঞ্জিনিয়ার দরকার",
    "রাজউক অনুমোদন করাতে চাই", "রাজউক অনুমোদনের জন্য সাহায্য চাই",
    "বাড়ির নকশা করার লোক দরকার", "বিল্ডিং প্ল্যানের জন্য কাউকে খুঁজছি",
    "বাড়ির ডিজাইনের জন্য ভালো আর্কিটেক্ট", "কনস্ট্রাকশন কোম্পানি খুঁজছি",
    "বাড়ি নির্মাণের জন্য ভালো কোম্পানি খুঁজছি",
    "building plan korate chai", "bari plan korate chai",
    "architect khujchi", "architect dorkar", "structural engineer dorkar",
    "rajuk approval korate chai", "bari design korate chai",
    "building design korate chai", "bari bananor jonno engineer chai"
]
SERVICE_CONTEXT = [
    "architect", "architecture", "architectural", "building plan", "house plan",
    "building design", "structural design", "structural engineer",
    "construction consultancy", "construction company", "building construction",
    "rajuk", "approval for building", "বিল্ডিং প্ল্যান", "বাড়ির প্ল্যান",
    "বাড়ির নকশা", "বাড়ির ডিজাইন", "বিল্ডিং ডিজাইন", "আর্কিটেক্ট",
    "স্থপতি", "ইঞ্জিনিয়ার", "ইঞ্জিনিয়ার", "engineer", "স্ট্রাকচারাল", "কনস্ট্রাকশন", "বাড়ি নির্মাণ", "বাড়ি করতে", "house", "রাজউক",
    "building plan korate", "architect khujchi", "structural engineer dorkar"
]
SHOPPING_EXCLUSIONS = [
    "where can i buy", "where to buy", "where can i get", "shop", "shopping",
    "outlet", "market", "showroom", "price of", "buy online", "overcoat",
    "coat", "jacket", "hoodie", "school bag", "bag", "formal pant", "pant",
    "shirt", "shoe", "shoes", "dress", "clothing", "rajlokkhi kothay pabo",
    "uttara te kothay pabo", "কোথায় কিনব", "কোথায় পাব", "কোন দোকানে",
    "দোকান", "শপিং", "জ্যাকেট", "হুডি", "ব্যাগ", "প্যান্ট", "জুতা",
    "কাপড়", "ওভারকোট", "কেনাকাটা"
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
    """Bangladesh-targeted discovery using natural buyer language."""
    sites = "(site:facebook.com OR site:quora.com OR site:linkedin.com/posts OR site:linkedin.com/pulse)"
    exclusions = "-reddit -jobs -hiring -vacancy -careers -portfolio -our-projects -overcoat -jacket -hoodie -school-bag -clothing"
    bangla = (
        f'{sites} '
        '("বাড়ি" OR "বিল্ডিং" OR "জমি" OR "প্লট") '
        '("আর্কিটেক্ট" OR "স্থপতি" OR "নকশা" OR "প্ল্যান" OR "ইঞ্জিনিয়ার" OR "রাজউক") '
        '("খুঁজছি" OR "দরকার" OR "চাই" OR "করাতে চাই" OR "পরামর্শ" OR "সাজেস্ট" OR "কেউ জানেন" OR "কে ভালো") '
        f'Bangladesh {exclusions}'
    )
    english = (
        f'{sites} '
        '("house" OR "building" OR "plot" OR "land") '
        '("architect" OR "building plan" OR "structural engineer" OR "RAJUK approval" OR "construction consultancy") '
        '("looking for" OR "need" OR "recommend" OR "suggest" OR "anyone know" OR "who can" OR "planning to build") '
        f'Bangladesh {exclusions}'
    )
    return [bangla, english]


def is_bangladesh_relevant(title, snippet, url):
    """Queries use gl=bd and explicitly include Bangladesh; snippets may omit location."""
    import re
    text = clean(f"{title} {snippet}").lower()
    foreign_patterns = [r"\bindia\b", r"\bindian\b", r"\bpakistan\b", r"\bpakistani\b",
        r"\busa\b", r"\bunited states\b", r"\bcanada\b", r"\baustralia\b",
        r"\buae\b", r"\bdubai\b", r"\bsaudi arabia\b", r"\bsingapore\b",
        r"\bmalaysia\b", r"\bnepal\b", r"\bsri lanka\b"]
    if any(re.search(p, text) for p in foreign_patterns):
        return False
    if any(term in text for term in ["ভারত", "পাকিস্তান", "নেপাল", "শ্রীলঙ্কা"]):
        return False
    return True

def score(title, snippet):
    """Require a building-service context plus natural-language buyer intent."""
    t = clean(title + " " + snippet).lower()
    service = [k for k in KEYWORDS if k.lower() in t]
    service_context = [k for k in SERVICE_CONTEXT if k.lower() in t]
    explicit_intent = [k for k in BUY_INTENT if k.lower() in t]
    broad_terms = [
        "looking for", "need", "require", "recommend", "suggest", "anyone know", "who can",
        "planning to build", "want to build", "need help", "কেউ জানেন", "কেউ কি জানেন",
        "সাজেস্ট", "পরামর্শ", "দরকার", "প্রয়োজন", "চাই", "করাতে চাই", "খুঁজছি",
        "খুঁজতেছি", "কে ভালো", "কাকে দিয়ে", "কোন আর্কিটেক্ট", "কোন ইঞ্জিনিয়ার", "ভালো প্রতিষ্ঠান"
    ]
    broad_intent = [x for x in broad_terms if x in t]
    shopping = [k for k in SHOPPING_EXCLUSIONS if k.lower() in t]
    info = [k for k in INFO_ONLY if k.lower() in t]
    provider_ad = any(x in t for x in ["we provide", "we offer", "our services", "our portfolio", "our completed projects", "আমরা সার্ভিস দেই", "আমাদের সার্ভিস"])
    if shopping or not service_context or not (explicit_intent or broad_intent) or info or provider_ad:
        return 0, "LOW", service, []
    n = 60 + min(15, len(service_context) * 5) + min(10, len(explicit_intent) * 5)
    if any(x in t for x in ["budget", "quotation", "estimate", "cost", "জমি", "কাঠা", "তলা", "বাজেট", "খরচ", "কত লাগবে"]):
        n += 8
    if any(x in t for x in DHAKA_TERMS):
        n += 10
    elif any(x in t for x in BANGLADESH_TERMS):
        n += 5
    n = min(100, n)
    level = "HIGH" if n >= 80 else "MEDIUM" if n >= 65 else "LOW"
    return n, level, service, (explicit_intent or broad_intent)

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
        "gl":"bd","google_domain":"google.com.bd","hl":"en","num":10,
        "tbs":"qdr:m"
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



def parse_published_date(value, now):
    """
    Parse common Google/SerpApi date strings.
    Returns a date object, or None when publication date is not verifiable.
    """
    value = clean(value)
    if not value:
        return None
    text = value.lower().strip()
    today = now.date()

    if text in {"today", "আজ"}:
        return today
    if text in {"yesterday", "গতকাল"}:
        return today - dt.timedelta(days=1)

    relative = re.search(r"(\d+)\s*(minute|hour|day|week|month)s?\s+ago", text)
    if relative:
        n = int(relative.group(1))
        unit = relative.group(2)
        days = {
            "minute": 0, "hour": 0, "day": 1, "week": 7, "month": 30
        }[unit] * n
        return today - dt.timedelta(days=days)

    # ISO date/time and common Google date formats.
    candidate = value.replace("Z", "+00:00")
    try:
        parsed = dt.datetime.fromisoformat(candidate)
        return parsed.date()
    except ValueError:
        pass

    formats = [
        "%b %d, %Y", "%B %d, %Y", "%d %b %Y", "%d %B %Y",
        "%Y-%m-%d", "%m/%d/%Y", "%d/%m/%Y"
    ]
    for fmt in formats:
        try:
            return dt.datetime.strptime(value, fmt).date()
        except ValueError:
            continue

    # Snippets sometimes contain e.g. "Dec 4" without a year.
    for fmt in ("%b %d", "%B %d"):
        try:
            parsed = dt.datetime.strptime(value, fmt).date()
            return parsed.replace(year=today.year)
        except ValueError:
            continue
    return None


def is_fresh_result(item, now, max_age_days=30):
    """
    Only admit results with a parseable publication date within the last 30 days.
    Unknown dates are excluded from verified leads.
    """
    raw_date = item.get("date") or item.get("published_date") or ""
    published = parse_published_date(raw_date, now)
    if published is None:
        return False, "", "date_unverified"
    age_days = (now.date() - published).days
    if age_days < 0 or age_days > max_age_days:
        return False, published.isoformat(), "outside_30_days"
    return True, published.isoformat(), "fresh"

def main():
    api_key = os.environ.get("SERPAPI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("Missing SERPAPI_API_KEY GitHub Actions secret")

    now = dt.datetime.now(dt.timezone(dt.timedelta(hours=6))).isoformat(timespec="seconds")
    new_rows = []
    seen_this_run = set()
    errors = []
    stats = {"search_results_seen": 0, "foreign_excluded": 0, "reddit_excluded": 0,
             "date_unverified": 0, "outside_30_days": 0, "fresh_results": 0,
             "buyer_filter_rejected": 0, "duplicate_results": 0, "accepted_leads": 0}

    queries = make_queries()
    for query in queries:
        try:
            results = search(query, api_key)
            stats["search_results_seen"] += len(results)
            for item in results:
                link = item.get("link", "")
                if not link.startswith("http"):
                    continue
                url = normalize_url(link)
                if "reddit.com" in urlparse(url).netloc.lower():
                    stats["reddit_excluded"] += 1
                    continue
                title = clean(item.get("title"))
                snippet = clean(item.get("snippet"))
                fresh, published_date, date_status = is_fresh_result(item, dt.datetime.fromisoformat(now))
                if not fresh:
                    stats[date_status] += 1
                    continue
                stats["fresh_results"] += 1
                if not is_bangladesh_relevant(title, snippet, url):
                    stats["foreign_excluded"] += 1
                    continue
                lead_id = hashlib.sha256(url.encode()).hexdigest()[:16].upper()
                if lead_id in seen_this_run:
                    stats["duplicate_results"] += 1
                    continue

                points, level, services, intents = score(title, snippet)
                if points < 45 or not intents:
                    stats["buyer_filter_rejected"] += 1
                    continue

                evidence = "Buyer intent: " + "; ".join(intents[:4])
                new_rows.append([
                    lead_id, now, published_date, "", platform(url),
                    "; ".join(services[:5]) or title[:160], "Bangladesh",
                    points, level, public_contacts(snippet), url, "New", now,
                    evidence, snippet[:900]
                ])
                seen_this_run.add(lead_id)
                stats["accepted_leads"] += 1
            time.sleep(1)
        except Exception as exc:
            errors.append(f"{query}: {exc}")

    summary = {
        "date": now,
        "total_new_leads": len(new_rows),
        "high": sum(row[8] == "HIGH" for row in new_rows),
        "medium": sum(row[8] == "MEDIUM" for row in new_rows),
        "low": sum(row[8] == "LOW" for row in new_rows),
        "note": "Bangladesh-only buyer-intent search; past 30 days only; Dhaka prioritized; Reddit excluded. Publication date must be verifiable."
    }

    sync_result = sync_to_google_sheets(new_rows, summary)
    print("Google Sheets sync:", json.dumps(sync_result, ensure_ascii=False))
    print(json.dumps({
        "searches_run": len(queries),
        "filter_diagnostics": stats,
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
