import csv, json
from pathlib import Path
T = Path(__file__).resolve().parent.parent
sets = {"blind2": "labelled_blind2_e2e.jsonl", "blind1": "labelled_blind_e2e.jsonl", "heldout": "labelled_titles_heldout.jsonl"}
for name, f in sets.items():
    rows = [json.loads(l) for l in open(T / f)]
    with open(Path(__file__).parent / f"to_label_{name}.csv", "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["row", "firm", "title", "location", "source", "programme", "uk", "undergrad", "notes"])
        for i, r in enumerate(rows):
            w.writerow([i, r["firm"], r["title"], r.get("location", ""), r["source"], "", "", "", ""])
p = T / "data/production_sample.json"
if p.exists():
    with open(Path(__file__).parent / "to_label_production.csv", "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["row", "firm", "title", "board_location", "vacancy_location", "url", "relevant", "notes"])
        for i, r in enumerate(json.loads(p.read_text())):
            w.writerow([i, r["firm"], r["title"], r["board_location"], r["vacancy_location"], r["url"], "", ""])
print("written to", Path(__file__).parent)
