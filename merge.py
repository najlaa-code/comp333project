"""
Stack all the hourly snapshots into one table per file.
Usage (after fetch_artifacts.sh): python merge.py dataset [outdir]
daily.yml also runs it every night to build that day's file.
Output goes to <outdir>/<name>.csv (default merged/). Rows are deduped on permit + Mise_a_jour,
since the same snapshot gets downloaded more than once when MSSS is slow
to update. Total rows (no permit number) are still in there, remove them
when cleaning.
"""
import sys
from pathlib import Path
import pandas as pd

def read(f):
    # msss files are latin-1, the donneesquebec ones are utf-8
    try:
        df = pd.read_csv(f, dtype=str, encoding="utf-8")
    except UnicodeDecodeError:
        df = pd.read_csv(f, dtype=str, encoding="latin-1")
    df.columns = df.columns.str.strip()  # one header has a bunch of tabs/spaces in it
    return df

root = Path(sys.argv[1] if len(sys.argv) > 1 else "dataset")
out = Path(sys.argv[2] if len(sys.argv) > 2 else "merged"); out.mkdir(parents=True, exist_ok=True)

for name in ("releve_horaire_7jours_nbpers", "releve_horaire_7jours"):
    # no "_" after name so it also picks up the merged daily files,
    # but then the second glob matches the nbpers files too, skip those
    files = [f for f in root.rglob(f"{name}*.csv")
             if not (name == "releve_horaire_7jours" and "nbpers" in f.name)]
    if not files:
        print(f"{name}: no files"); continue
    df = pd.concat((read(f) for f in files), ignore_index=True)
    key = ["RSS", "Nom_installation", "No_permis_installation", "Mise_a_jour"]
    df = df.drop_duplicates(subset=[c for c in key if c in df.columns])
    df = df.sort_values(["Mise_a_jour", "Nom_installation"])
    df.to_csv(out / f"{name}.csv", index=False)
    print(f"{name}: {len(files)} files -> {len(df)} rows, "
          f"{df['Mise_a_jour'].nunique()} snapshots")
