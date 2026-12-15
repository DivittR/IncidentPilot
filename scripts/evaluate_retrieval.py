"""Run the 10-query retrieval spot-check against a running IncidentPilot API."""
import argparse
import csv
import json
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
INPUT_CSV = ROOT / "evaluation" / "retrieval_queries.csv"
OUTPUT_CSV = ROOT / "evaluation" / "retrieval_results.csv"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    args = parser.parse_args()

    with INPUT_CSV.open(newline="", encoding="utf-8") as handle:
        queries = list(csv.DictReader(handle))

    output_rows = []
    for row in queries:
        payload = json.dumps({"query": row["query"], "top_k": 5}).encode("utf-8")
        request = Request(
            args.base_url.rstrip("/") + "/runbooks/search",
            data=payload,
            headers={"Content-Type": "application/json", "Accept": "application/json"},
            method="POST",
        )
        try:
            with urlopen(request, timeout=60) as response:
                result = json.loads(response.read().decode("utf-8"))
        except HTTPError as error:
            detail = error.read().decode("utf-8", errors="replace")
            raise SystemExit(f"Query {row['query_id']} failed with HTTP {error.code}: {detail}")
        except URLError as error:
            raise SystemExit(f"Cannot reach {args.base_url}: {error}")

        matches = result.get("results", [])
        expected_title = row["expected_source_title"].strip().lower()
        expected_section = row["expected_section"].strip().lower()
        hit = any(
            item.get("source_title", "").strip().lower() == expected_title
            and item.get("section", "").strip().lower() == expected_section
            for item in matches
        )
        top = matches[0] if matches else {}
        output_rows.append({
            "query_id": row["query_id"],
            "query": row["query"],
            "expected_source_title": row["expected_source_title"],
            "expected_section": row["expected_section"],
            "top_source_title": top.get("source_title", ""),
            "top_section": top.get("section", ""),
            "top_similarity": top.get("similarity_score", ""),
            "expected_chunk_in_top_5": str(hit).lower(),
            "reviewer_relevant": "",
            "reviewer_notes": "",
        })
        print(
            f"{row['query_id']}: expected chunk {'FOUND' if hit else 'NOT FOUND'} in top 5; "
            f"top result={top.get('source_title', 'none')} / {top.get('section', 'none')}"
        )

    OUTPUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT_CSV.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(output_rows[0].keys()))
        writer.writeheader()
        writer.writerows(output_rows)

    hits = sum(row["expected_chunk_in_top_5"] == "true" for row in output_rows)
    print(f"\nSaved: {OUTPUT_CSV}")
    print(f"Expected-chunk hit@5: {hits}/{len(output_rows)}")
    print("This is a small manual spot-check, not a general accuracy claim.")


if __name__ == "__main__":
    main()
