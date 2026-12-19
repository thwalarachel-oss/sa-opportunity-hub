import csv
import datetime
import json
import os
import urllib.request

SHEET_CSV_URL = os.environ["SHEET_CSV_URL"]
OUTPUT_PATH = "data/opportunities.json"

def fetch_and_build():
    with urllib.request.urlopen(SHEET_CSV_URL) as response:
        lines = response.read().decode("utf-8").splitlines()

    reader = csv.DictReader(lines)
    today = datetime.date.today().isoformat()
    published = []

    for row in reader:
        status = (row.get("status") or "").strip().lower()
        deadline = (row.get("deadline") or "").strip()

        # Only publish approved, non-expired items (keep Guides regardless of deadline)
        if status != "published":
            continue
        if row.get("category", "").strip().lower() != "guide" and deadline and deadline < today:
            continue

        published.append({
            "id": row["id"].strip(),
            "title": row["title"].strip(),
            "category": row["category"].strip(),
            "province": row["province"].strip() or "National",
            "deadline": deadline,
            "source_url": row["source_url"].strip(),
            "summary": row["summary"].strip(),
            "eligibility": [x.strip() for x in row.get("eligibility", "").split(";") if x.strip()],
            "documents": [x.strip() for x in row.get("documents", "").split(";") if x.strip()],
        })

    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(published, f, indent=2, ensure_ascii=False)

    print(f"Synced {len(published)} live items to {OUTPUT_PATH}")

if __name__ == "__main__":
    fetch_and_build()
