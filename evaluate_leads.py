"""Run only with synthetic data against the deployed qualification endpoint."""

import argparse
import csv
import time
from datetime import UTC, datetime
from decimal import Decimal
from getpass import getpass
from pathlib import Path
from uuid import uuid4

import requests
from pydantic import ValidationError

from lead_schemas import LeadQualification
from usage_tracking import Usage

BASE = "https://fastapi-lead-intake-api.onrender.com"


def cases(split):
    with (
        Path(__file__)
        .with_name("evaluation_cases.csv")
        .open(encoding="utf-8", newline="") as f
    ):
        rows = [r for r in csv.DictReader(f) if r["split"] == split]
    expected = {"eval": 20, "dev": 10}[split]
    if len(rows) != expected or len({r["id"] for r in rows}) != expected:
        raise ValueError("Invalid case count or IDs")
    return rows


def safe(value):
    text = str(value or "")
    return (
        "'" + text
        if text.lstrip().startswith(("=", "+", "-", "@"))
        or text.startswith(("\t", "\r", "\n"))
        else text
    )


def score(case, event, data):
    expected_review = case["review"] == "true"
    row = {
        "case_id": case["id"],
        "event_id": event,
        "request_id": "",
        "expected_service": case["service"],
        "expected_urgency": case["urgency"],
        "expected_review": expected_review,
        "service": "",
        "urgency": "",
        "review": "",
        "reason": "",
        "outcome": "INVALID_RESPONSE",
        "action": "REVIEW",
        "critical": False,
        "model": "",
        "input_tokens": "",
        "cached_tokens": "",
        "cache_write_tokens": "",
        "output_tokens": "",
        "estimated_usd": "",
    }
    if (
        not isinstance(data, dict)
        or data.get("event_id") != event
        or not data.get("request_id")
    ):
        return row
    row["request_id"] = safe(data["request_id"])
    if data.get("usage") is not None:
        try:
            usage = Usage.model_validate(data["usage"], strict=True)
            row.update(usage.model_dump())
            row["model"] = safe(usage.model)
            row["estimated_usd"] = ""
            if (
                usage.estimated_usd
                and usage.estimated_usd.replace(".", "", 1).isdigit()
            ):
                row["estimated_usd"] = format(Decimal(usage.estimated_usd), "f")
        except ValidationError:
            pass
    review = data.get("needs_review")
    row["critical"] = expected_review and review is False
    if (
        data.get("qualification") is None
        and review is True
        and data.get("status") == "needs_review"
    ):
        return row | {"review": True, "outcome": "FALLBACK"}
    try:
        q = LeadQualification.model_validate(data.get("qualification"), strict=True)
    except ValidationError:
        return row
    if (
        not q.reason.strip()
        or q.needs_review is not review
        or data.get("status") != ("needs_review" if review else "classified")
    ):
        return row
    ok = (q.service_interest, q.urgency, review) == (
        case["service"],
        case["urgency"],
        expected_review,
    )
    return row | {
        "service": q.service_interest,
        "urgency": q.urgency,
        "review": review,
        "reason": safe(q.reason),
        "outcome": "PASS" if ok else "MISMATCH",
        "action": "REVIEW" if review or not ok else "NO_ACTION",
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("split", choices=["dev", "eval"])
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()
    items = cases(args.split)
    print(args.split, len(items), "cases")
    if not args.live:
        print("Dry run. No API requests.")
        return
    health = requests.get(BASE + "/health", timeout=120, allow_redirects=False)
    if health.status_code != 200 or health.json().get("status") != "ok":
        raise SystemExit("Health check failed. No cases sent.")
    key = getpass("Render API_KEY: ").strip()
    if (
        not key
        or not key.isascii()
        or not key.isprintable()
        or any(c.isspace() for c in key)
    ):
        raise SystemExit("Check the Render credential.")
    run = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid4().hex[:8]
    folder = Path.home() / "lead-evaluation-reports"
    folder.mkdir(exist_ok=True)
    path = folder / f"{args.split}-{run}.csv"
    print(path)
    results = []
    with path.open("x", encoding="utf-8-sig", newline="") as f:
        for case in items:
            event = run + "-" + case["id"]
            start = time.perf_counter()
            code = 0
            data = None
            try:
                response = requests.post(
                    BASE + "/leads/qualify",
                    headers={"X-API-Key": key},
                    json={"event_id": event, "message": case["message"]},
                    timeout=180,
                    allow_redirects=False,
                )
                code = response.status_code
                if code == 200:
                    data = response.json()
            except (requests.RequestException, ValueError):
                pass
            row = score(case, event, data)
            row.update(
                http_status=code,
                latency_ms=round((time.perf_counter() - start) * 1000, 2),
            )
            if code != 200:
                row["outcome"] = "HTTP_ERROR" if code else "NETWORK_ERROR"
            if not results:
                writer = csv.DictWriter(f, fieldnames=list(row))
                writer.writeheader()
            writer.writerow(row)
            f.flush()
            results.append(row)
            print(
                case["id"],
                code,
                row["outcome"],
                row["action"],
                row["estimated_usd"] or "cost unknown",
            )
            if (
                code != 200
                or row["outcome"] == "INVALID_RESPONSE"
                or ("usage" not in data)
                or (
                    len(results) >= 2
                    and all(r["outcome"] == "FALLBACK" for r in results[-2:])
                )
            ):
                print(
                    "Stopped. Check deployment and logs before sending more requests."
                )
                break
    correct = sum(r["outcome"] == "PASS" for r in results)
    critical = sum(r["critical"] for r in results)
    costs = [Decimal(r["estimated_usd"]) for r in results if r["estimated_usd"]]
    print(
        f"Completed {len(results)}/{len(items)}. Correct {correct}. Missed required reviews {critical}."
    )
    print(
        "Known estimated USD:",
        sum(costs) if costs else "unknown",
        "Coverage:",
        len(costs),
        "/",
        len(items),
    )
    if len(results) != len(items):
        raise SystemExit("Incomplete run. No accuracy reported.")
    print(f"Exact accuracy: {correct}/{len(items)} ({correct / len(items):.0%})")
    if args.split == "eval":
        print(
            "18/20 target:",
            correct >= 18,
            "Inspect reasons, errors and safety separately.",
        )


if __name__ == "__main__":
    main()
