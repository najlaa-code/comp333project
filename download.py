"""
Hourly download of the MSSS ER files (same data as the quebec.ca
'Situation dans les urgences' page). The files are called "7jours" but they
only hold the current snapshot, one row per facility, so we have to grab
them every hour or that hour is gone.

Saves to out/<YYYY-MM-DD>/<name>_<source>_<HHMM>.csv, then the workflow
uploads it as an artifact. Repeated snapshots get dropped in merge.py.
Source 1: msss.gouv.qc.ca direct CSV
Source 2 (fallback): Données Québec CKAN datastore API (same data, JSON -> CSV)
No third-party packages needed.
"""
import csv, io, json, sys, time, urllib.request, urllib.parse
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

FILES = {
    # name: (direct MSSS url, Données Québec resource id)
    "releve_horaire_7jours_nbpers": (
        "https://www.msss.gouv.qc.ca/professionnels/statistiques/documents/urgences/Releve_horaire_urgences_7jours_nbpers.csv",
        "b256f87f-40ec-4c79-bdba-a23e9c50e741"),
    "releve_horaire_7jours": (
        "https://www.msss.gouv.qc.ca/professionnels/statistiques/documents/urgences/Releve_horaire_urgences_7jours.csv",
        "a9272cc9-8234-40d1-9806-9f6b4c75c20d"),
}
CKAN = "https://www.donneesquebec.ca/recherche/api/3/action/datastore_search"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/129.0 Safari/537.36",
    "Accept": "text/csv,application/json,*/*",
    "Accept-Language": "fr-CA,fr;q=0.9,en;q=0.8",
}

def get(url: str, tries: int = 3) -> bytes:
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read()
        except Exception as e:
            print(f"  attempt {i+1} failed: {e}")
            time.sleep(5 * (i + 1))
    raise RuntimeError(f"failed: {url}")

def looks_like_html(b: bytes) -> bool:
    head = b[:500].lstrip().lower()
    return head.startswith(b"<") or b"<html" in head

def from_msss(url: str) -> bytes:
    data = get(url)
    if looks_like_html(data):
        raise RuntimeError("got HTML (bot block page?) instead of CSV: "
                           + data[:200].decode("utf-8", "replace"))
    return data

def from_ckan(resource_id: str) -> bytes:
    rows, offset, fields = [], 0, None
    while True:
        q = urllib.parse.urlencode({"resource_id": resource_id, "limit": 32000, "offset": offset})
        res = json.loads(get(f"{CKAN}?{q}"))["result"]
        fields = fields or [f["id"] for f in res["fields"] if f["id"] != "_id"]
        rows += res["records"]
        offset += len(res["records"])
        if not res["records"] or offset >= res.get("total", 0):
            break
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=fields, extrasaction="ignore")
    w.writeheader(); w.writerows(rows)
    return buf.getvalue().encode("utf-8")

def main():
    now = datetime.now(ZoneInfo("America/Montreal"))
    day, hhmm = now.date().isoformat(), now.strftime("%H%M")
    out = Path("out") / day
    out.mkdir(parents=True, exist_ok=True)
    ok = 0
    for name, (url, rid) in FILES.items():
        print(f"{name}:")
        for label, fn, arg in (("msss", from_msss, url), ("donneesquebec", from_ckan, rid)):
            try:
                data = fn(arg)
                path = out / f"{name}_{label}_{hhmm}.csv"
                path.write_bytes(data)
                lines = data.count(b"\n")
                print(f"  ok via {label}: {len(data):,} bytes, {lines:,} lines -> {path}")
                ok += 1
                break
            except Exception as e:
                print(f"  {label} failed: {e}")
    if ok == 0:
        sys.exit("All sources failed.")
    print(f"day={day}")

if __name__ == "__main__":
    main()