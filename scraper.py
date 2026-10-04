"""
Scraper for "Situation dans les urgences au Québec" (quebec.ca).
Page is server-rendered (TYPO3/Solr), paginated via ?tx_solr[page]=N.

Outputs (in ./data):
  latest.json          full snapshot: last_update, province summary, hospitals
  latest.csv           one row per hospital (current snapshot)
  history.csv          append-only, one row per hospital per new MSSS update
  province_history.csv append-only, province-wide summary per update

Usage:
  python scraper.py                 # live scrape
  python scraper.py --html page.html  # parse a saved page (testing)
"""
import argparse, csv, json, re, sys, time, unicodedata
from datetime import datetime, timedelta
from pathlib import Path
from urllib.parse import urlparse, parse_qs
from zoneinfo import ZoneInfo

import requests
from bs4 import BeautifulSoup
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

URL = ("https://www.quebec.ca/sante/systeme-et-services-de-sante/organisation-des-services/"
       "donnees-systeme-sante-quebecois-services/situation-urgences")
TZ = ZoneInfo("America/Montreal")
DATA = Path("data")
HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; urgences-qc-scraper/1.0; +https://github.com/)",
    "Accept-Language": "fr-CA,fr;q=0.9",
}
MAX_PAGES = 50          # safety cap
DELAY = 1.5             # seconds between page requests

# label substring (normalized) -> (field name, parser)
FIELDS = [
    ("temps d'attente estime",                         "wait_nonpriority_min", "duration"),
    ("nombre de personnes qui attendent",              "people_waiting_md",    "int"),
    ("nombre total de personnes",                      "people_total",         "int"),
    ("taux d'occupation des civieres",                 "stretcher_occupancy_pct", "pct"),
    ("sejour des personnes dans la salle d'attente",   "avg_stay_waiting_room_min", "duration"),
    ("sejour des personnes en attente sur une civiere","avg_stay_stretcher_min",    "duration"),
    ("attente moyenne au 811",                         "avg_wait_811_min",     "duration"),
]
HOSP_COLS = ["last_update", "scraped_at", "nofiche", "name", "address", "region"] + [f[1] for f in FIELDS]
PROV_COLS = ["last_update", "scraped_at"] + [f[1] for f in FIELDS]

MONTHS = {m: i + 1 for i, m in enumerate(
    ["janvier", "fevrier", "mars", "avril", "mai", "juin", "juillet",
     "aout", "septembre", "octobre", "novembre", "decembre"])}


# ---------- text helpers ----------
def norm(s: str) -> str:
    """lowercase, strip accents, unify apostrophes/spaces."""
    s = (s or "").replace("’", "'").replace("‘", "'")
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", s).strip().lower()

def clean(s: str) -> str:
    return re.sub(r"[\s\u00a0\u202f]+", " ", s or "").strip()

def parse_value(raw: str, kind: str):
    raw = clean(raw)
    if not raw or "disponible" in raw.lower():
        return None
    if kind == "duration":                      # "3 h 21", "00 h 54"
        m = re.search(r"(\d+)\s*h\s*(\d+)?", raw)
        if m:
            return int(m.group(1)) * 60 + int(m.group(2) or 0)
        m = re.search(r"(\d+)\s*min", raw)
        return int(m.group(1)) if m else None
    digits = re.sub(r"[^\d]", "", raw)          # "1 574", "98 %"
    return int(digits) if digits else None

def parse_last_update(text: str, now: datetime):
    """'samedi 3 octobre à 21 h 00' -> ISO datetime (America/Montreal)."""
    t = norm(text)
    m = re.search(r"(\d{1,2})\s+([a-z]+)\s+a\s+(\d{1,2})\s*h\s*(\d{2})", t)
    if not m or m.group(2) not in MONTHS:
        return None
    day, mon, hh, mm = int(m.group(1)), MONTHS[m.group(2)], int(m.group(3)), int(m.group(4))
    dt = datetime(now.year, mon, day, hh, mm, tzinfo=TZ)
    if dt - now > timedelta(days=2):            # Dec update read in Jan
        dt = dt.replace(year=now.year - 1)
    return dt.isoformat()


# ---------- parsing ----------
def parse_items(container) -> dict:
    out = {f[1]: None for f in FIELDS}
    for li in container.select("li.hopital-item"):
        divs = li.find_all("div", recursive=False)
        body = divs[-1] if divs else li
        span = body.find("span")
        label = norm(body.get_text(" ", strip=True).split(":")[0])
        value = span.get_text(" ", strip=True) if span else body.get_text(" ", strip=True).split(":", 1)[-1]
        for key, field, kind in FIELDS:
            if key in label:
                out[field] = parse_value(value, kind)
                break
        else:
            print(f"  [warn] unknown field: {label!r}", file=sys.stderr)
    return out

def parse_hospitals(soup) -> list[dict]:
    rows = []
    for el in soup.select("#situation-urgences-c1 .hospital_element, .results-list .hospital_element"):
        title = el.select_one("li.title")
        if not title:
            continue
        name_el = title.select_one(".font-weight-bold")
        addr_el = title.select_one(".adresse")
        address = region = None
        if addr_el:
            parts = [clean(p) for p in addr_el.get_text("\n").split("\n") if clean(p)]
            address = parts[0] if parts else None
            region = parts[-1] if len(parts) > 1 else None
        nofiche = None
        link = title.select_one(".lien-fiche-sante a[href]")
        if link:
            nofiche = (parse_qs(urlparse(link["href"]).query).get("nofiche") or [None])[0]
        rows.append({"nofiche": nofiche, "name": clean(name_el.get_text()) if name_el else None,
                     "address": address, "region": region, **parse_items(el)})
    # .select with two selectors can match the same node twice
    seen, uniq = set(), []
    for r in rows:
        k = (r["name"], r["address"])
        if k not in seen:
            seen.add(k); uniq.append(r)
    return uniq

def parse_province(soup) -> dict | None:
    c2 = soup.select_one("#situation-urgences-c2")
    return parse_items(c2) if c2 and c2.select("li.hopital-item") else None

def parse_last_update_text(soup):
    el = soup.select_one(".last-update-info p")
    if not el:
        return None
    spans = el.find_all("span")
    return clean(spans[1].get_text()) if len(spans) > 1 else clean(el.get_text())

def max_page(soup) -> int:
    pages = [int(a["data-page"]) for a in soup.select("a.solr-ajaxified[data-page]")
             if a["data-page"].isdigit()]
    return max(pages, default=1)


# ---------- fetching ----------
def session() -> requests.Session:
    s = requests.Session()
    s.headers.update(HEADERS)
    retry = Retry(total=4, backoff_factor=2, status_forcelist=[429, 500, 502, 503, 504])
    s.mount("https://", HTTPAdapter(max_retries=retry))
    return s

def fetch(s, page: int) -> BeautifulSoup:
    r = s.get(URL, params={"tx_solr[page]": page}, timeout=30)
    r.raise_for_status()
    return BeautifulSoup(r.text, "html.parser")

def scrape_live():
    s = session()
    first = fetch(s, 1)
    n = min(max_page(first), MAX_PAGES)
    print(f"pages: {n}")
    hospitals = parse_hospitals(first)
    for p in range(2, n + 1):
        time.sleep(DELAY)
        rows = parse_hospitals(fetch(s, p))
        print(f"  page {p}: {len(rows)} hospitals")
        if not rows:
            break
        hospitals += rows
    return first, hospitals


# ---------- output ----------
def append_csv(path: Path, cols, rows):
    new = not path.exists()
    with path.open("a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        if new:
            w.writeheader()
        w.writerows(rows)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--html", help="parse a saved HTML file instead of scraping live")
    ap.add_argument("--out", default="data")
    args = ap.parse_args()
    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)

    now = datetime.now(TZ)
    if args.html:
        first = BeautifulSoup(Path(args.html).read_text(encoding="utf-8"), "html.parser")
        hospitals = parse_hospitals(first)
    else:
        first, hospitals = scrape_live()

    # dedupe across pages (results can shift if data refreshes mid-scrape)
    seen, uniq = set(), []
    for h in hospitals:
        k = (h["name"], h["address"])
        if k not in seen:
            seen.add(k); uniq.append(h)
    hospitals = uniq

    if not hospitals:
        sys.exit("No hospitals parsed — page structure may have changed.")

    lu_text = parse_last_update_text(first)
    last_update = parse_last_update(lu_text, now) if lu_text else None
    scraped_at = now.isoformat(timespec="seconds")
    province = parse_province(first)
    print(f"hospitals: {len(hospitals)} | last update: {lu_text!r} -> {last_update}")

    for h in hospitals:
        h.update(last_update=last_update, scraped_at=scraped_at)

    # skip history append if MSSS hasn't published new data since last run
    latest_json = out / "latest.json"
    prev = json.loads(latest_json.read_text()) if latest_json.exists() else {}
    is_new = last_update is None or prev.get("last_update") != last_update

    latest_json.write_text(json.dumps({
        "source": URL, "last_update": last_update, "last_update_raw": lu_text,
        "scraped_at": scraped_at, "province": province, "hospitals": hospitals,
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    with (out / "latest.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=HOSP_COLS, extrasaction="ignore")
        w.writeheader(); w.writerows(hospitals)

    if is_new:
        append_csv(out / "history.csv", HOSP_COLS, hospitals)
        if province:
            append_csv(out / "province_history.csv", PROV_COLS,
                       [{**province, "last_update": last_update, "scraped_at": scraped_at}])
        print("history: appended")
    else:
        print("history: no new MSSS update, skipped")

if __name__ == "__main__":
    main()
