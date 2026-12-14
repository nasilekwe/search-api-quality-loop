"""Offline Search API quality loop; no dependencies or network."""
import argparse
import hashlib
import json
import sys
from dataclasses import dataclass, asdict

REQUIRED = {"search_metadata": dict, "search_parameters": dict, "organic_results": list}
RESULT = {"position": int, "title": str, "link": str}
LIMITS = {"retention": 0.66, "latency_ratio": 1.5, "cost_ratio": 1.2}


@dataclass
class Finding:
    scenario: str
    check: str
    severity: str
    evidence: str


def contract(payload):
    if not isinstance(payload, dict):
        return ["response is not an object"]
    missing = [f"{key} missing or not {typ.__name__}"
               for key, typ in REQUIRED.items() if type(payload.get(key)) is not typ]
    if missing:
        return missing
    for index, item in enumerate(payload["organic_results"]):
        for key, kind in RESULT.items():
            if not isinstance(item, dict) or type(item.get(key)) is not kind:
                missing.append(f"organic_results[{index}].{key} missing or not {kind.__name__}")
    return missing


def links(response):
    return {i["link"] for i in response["organic_results"][:3]}


def evaluate(fixtures):
    findings = []
    for case in fixtures:
        name, baseline, candidate = (case[k] for k in ("id", "baseline", "candidate"))
        def flag(check, severity, evidence):
            findings.append(Finding(name, check, severity, evidence))
        if contract(baseline["response"]):
            raise ValueError(f"{name}: invalid baseline contract")
        defects = contract(candidate["response"])
        if defects:
            for defect in defects:
                flag("contract", "block", defect)
        else:
            original = links(baseline["response"])
            current = links(candidate["response"])
            if original:
                score = len(original & current) / len(original)
                if score < LIMITS["retention"]:
                    flag("top3_retention", "review", f"{score:.2f} < {LIMITS['retention']:.2f}")
        for metric, threshold, check in [
            ("latency_ms", "latency_ratio", "latency"), ("cost_units", "cost_ratio", "cost")
        ]:
            if (type(baseline[metric]) is not int or baseline[metric] <= 0
                or type(candidate[metric]) is not int or candidate[metric] < 0):
                raise ValueError(f"{name}: invalid synthetic {metric}")
            ratio = candidate[metric] / baseline[metric]
            if ratio > LIMITS[threshold]:
                flag(check, "review", f"{ratio:.2f}× baseline; limit {LIMITS[threshold]:.2f}×")
    records = []
    for finding in findings:
        data = asdict(finding)
        key = json.dumps(data, sort_keys=True)
        records.append({"id": hashlib.sha256(key.encode()).hexdigest()[:16], **data})
    return {"fixture_count": len(fixtures), "decision": (
        "block" if any(f.severity == "block" for f in findings)
        else "review" if findings else "pass"),
        "thresholds": LIMITS, "alerts": records}


def response(keys):
    return {"search_metadata": {"status": "Success"}, "search_parameters": {"engine": "google"},
            "organic_results": [{"position": i, "link": f"https://example.invalid/{key}",
                                 "title": key.upper()} for i, key in enumerate(keys, 1)]}


def demo():
    def metric(keys, latency=100, cost=10):
        return {"response": response(keys), "latency_ms": latency, "cost_units": cost}
    baseline = metric("abc")
    drift = metric("abc")
    drift["response"]["natural_results"] = drift["response"].pop("organic_results")
    return [{"id": "control", "baseline": baseline, "candidate": metric("acb")},
            {"id": "shape-drift", "baseline": baseline, "candidate": drift},
            {"id": "quality-regression", "baseline": baseline, "candidate": metric("axy", 165, 13)},
            {"id": "expected-empty", "baseline": metric(""), "candidate": metric("")}]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixtures", help="Replay a local JSON fixture array; built-in scenarios by default")
    parser.add_argument("--report-only", action="store_true", help="Emit alerts without enforcing deploy gate")
    args = parser.parse_args(argv)
    try:
        if args.fixtures:
            with open(args.fixtures, encoding="utf-8") as handle:
                fixtures = json.load(handle)
        else:
            fixtures = demo()
        if not isinstance(fixtures, list) or not fixtures:
            raise ValueError("expected a non-empty fixture array")
        identifiers = [item["id"] for item in fixtures]
        if len(identifiers) != len(set(identifiers)):
            raise ValueError("scenario IDs must be unique")
        result = evaluate(fixtures)
    except (KeyError, OSError, ValueError, TypeError) as error:
        print(f"invalid replay: {error}", file=sys.stderr)
        return 3
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0 if args.report_only else {"pass": 0, "review": 1, "block": 2}[result["decision"]]


if __name__ == "__main__":
    sys.exit(main())
