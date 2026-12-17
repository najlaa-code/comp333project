"""Stage 0 ground-truth profile of the raw data (used to check what the LLMs said).
Run from the repo root:  python prompts/data_discovery/profile_data.py
"""
import glob, os
import pandas as pd

FILES = {
    "hourly ER snapshot (live feed, 1 hour)": ("data/raw/hourly_er_nbpers_2026-10-29_1158.csv", "cp1252"),
    "hourly ER archive (8 weeks)": ("data/archive/er-hourly.csv", "utf-8"),
    "facilities": ("data/archive/facilities.csv", "utf-8"),
    "cumulative ER (fiscal periods)": ("data/raw/cumulative_er.csv", "utf-8-sig"),
    "weather 2026": ("data/raw/weather_daily_51157_2026.csv", "utf-8-sig"),
}

def profile(name, path, enc):
    df = pd.read_csv(path, encoding=enc, dtype=str, keep_default_na=False)
    df.columns = [c.strip() for c in df.columns]
    print(f"\n=== {name}: {path}")
    print(f"size {os.path.getsize(path)/1e6:.2f} MB | encoding read as {enc} | rows {len(df):,} | cols {df.shape[1]}")
    blank = (df.apply(lambda s: s.str.strip()) == "").mean().mul(100).round(1)
    num = df.apply(lambda s: pd.to_numeric(s.str.strip().replace("", None), errors="coerce"))
    for c in df.columns:
        nn = num[c].notna().sum(); filled = (df[c].str.strip() != "").sum()
        kind = "numeric" if filled and nn == filled else ("mixed" if nn else "text")
        line = f"  {c[:55]:55s} {kind:7s} blank {blank[c]:5.1f}%  unique {df[c].nunique():>6}"
        if kind == "numeric":
            line += f"  min {num[c].min():g}  median {num[c].median():g}  max {num[c].max():g}"
        elif kind == "mixed":
            bad = df[c][(num[c].isna()) & (df[c].str.strip() != "")].unique()[:5]
            line += f"  non-numeric values e.g. {list(bad)}"
        print(line)
    return df

h = profile(*("hourly ER archive (8 weeks)",) and ("hourly ER archive (8 weeks)",) + FILES["hourly ER archive (8 weeks)"])
for k, (p, e) in FILES.items():
    if k != "hourly ER archive (8 weeks)":
        profile(k, p, e)

print("\n=== Key facts for the prediction task")
h["ts"] = pd.to_datetime(h["ts_local"])
occ = pd.to_numeric(h["stretcher_occupancy_pct"], errors="coerce")
mtl = h["region_code"].str.strip() == "06"
print("archive time range:", h.ts.min(), "->", h.ts.max(), "| distinct hours:", h.ts.nunique())
print("facilities in archive:", h.facility_id.nunique(), "| Montréal (region 06):", h[mtl].facility_id.nunique())
print("duplicate (facility_id, ts_local) rows:", h.duplicated(["facility_id", "ts_local"]).sum())
print(f"occupancy missing: all {occ.isna().mean():.1%} | Montréal {occ[mtl].isna().mean():.1%}")
print(f"occupancy >100%: all {(occ>100).mean():.1%} of readings | Montréal {(occ[mtl]>100).mean():.1%}; max {occ.max():g}")
dark = h[mtl].groupby("facility_name")["stretcher_occupancy_pct"].apply(lambda s: (s.str.strip()!="").sum())
print("Montréal ERs with NO occupancy readings:", list(dark[dark == 0].index))
live = pd.read_csv(FILES["hourly ER snapshot (live feed, 1 hour)"][0], encoding="cp1252", dtype=str)
print("live snapshot: distinct extraction hours:", live.iloc[:, -2].nunique(), "| aggregate 'Total' rows:",
      live["Nom_installation"].str.contains("Total", case=False).sum())
cum = pd.read_csv(FILES["cumulative ER (fiscal periods)"][0], encoding="utf-8-sig", dtype=str)
print("cumulative: fiscal years", sorted(cum.annee.unique()), "| periods", sorted(cum.cumul_periode.unique(), key=int),
      "| 'Total' rows:", cum.nom_installation.str.contains("Total", case=False).sum())
fac = pd.read_csv(FILES["facilities"][0], dtype=str)
print("archive facility_ids found in facilities.csv:", f"{h.facility_id.isin(fac.id).mean():.1%}")
