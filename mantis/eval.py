import argparse
import json
from collections import Counter
from pathlib import Path

from mantis.agent import ask
from mantis.api import configured_agent


def main() -> int:
    parser = argparse.ArgumentParser(description="Run labeled cases against the configured model.")
    parser.add_argument("cases", type=Path)
    args = parser.parse_args()
    cases = [json.loads(line) for line in args.cases.read_text().splitlines() if line.strip()]
    if not cases:
        parser.error("The case file is empty.")

    agent = configured_agent()
    counts = Counter()
    failures = 0
    for case in cases:
        result = ask(agent, case["question"])
        expected = case["status"]
        matched = result.status == expected and result.rows == case["rows"]
        counts[expected, "total"] += 1
        counts[expected, "passed"] += matched
        failures += not matched
        print(json.dumps({
            "id": case["id"], "passed": matched, "expected_status": expected,
            "status": result.status, "rows": result.rows, "latency_ms": result.latency_ms,
        }))

    for status in sorted({case["status"] for case in cases}):
        print(f"{status}: {counts[status, 'passed']}/{counts[status, 'total']}")
    return int(bool(failures))


if __name__ == "__main__":
    raise SystemExit(main())
