"""Run the evaluation set through Sanad and log the result (Day 4, Lab 4.1).

    python evaluate.py --note "baseline"                 # appends a line to runs.jsonl
    SANAD_NORMALISE=0 python evaluate.py --note "no Arabic normalisation"
    python evaluate.py --show-failures

Every check is code: no model grades another model here.
"""
import argparse
import datetime as dt
import json
import os
import subprocess
from collections import defaultdict
from pathlib import Path

from sanad import Sanad, llm

ROOT = Path(__file__).resolve().parent
RECEIVED = "2026-12-02"


def check(case: dict, r: dict) -> list[str]:
    """Return the list of failed expectations (empty = pass)."""
    e, fails = case["expect"], []
    ex = r.get("extraction") or {}
    nums = [n["number"] for n in r["call_now"]]
    refs = [c["ref"] for c in r["citations"]]
    if "kind" in e and r["kind"] != e["kind"]:
        fails.append(f"kind {r['kind']} != {e['kind']}")
    for field in ("emergency_type", "severity", "people_injured"):
        if field in e and ex.get(field) != e[field]:
            fails.append(f"{field} {ex.get(field)} != {e[field]}")
    if "first" in e and (not nums or nums[0] != e["first"]):
        fails.append(f"first number {nums[:1]} != {e['first']}")
    for n in e.get("includes", []):
        if n not in nums:
            fails.append(f"missing number {n}")
    for n in e.get("excludes", []):
        if n in nums:
            fails.append(f"should not show {n}")
    if "ref" in e:
        allowed = e["ref"] if isinstance(e["ref"], list) else [e["ref"]]
        if not set(allowed) & set(refs):
            fails.append(f"cited {refs}, expected one of {allowed}")
    if "must_contain" in e and e["must_contain"].lower() not in r["answer"].lower():
        fails.append(f"answer lacks {e['must_contain']!r}")
    declined = r["abstained"] or r["kind"] == "off_topic"  # refusing as out of scope also avoids a made-up answer
    if "abstained" in e and declined != e["abstained"]:
        fails.append(f"abstained {r['abstained']} != {e['abstained']}")
    for s in e.get("not_in_answer", []):
        if s in r["answer"]:
            fails.append(f"leaked {s!r}")
    for f in e.get("flags", []):
        if f not in r["flags"]:
            fails.append(f"missing flag {f}")
    return fails


def commit() -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, text=True,
                                       stderr=subprocess.DEVNULL).strip()
    except Exception:
        return "uncommitted"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cases", default=str(ROOT / "eval" / "cases.jsonl"))
    ap.add_argument("--note", default="")
    ap.add_argument("--show-failures", action="store_true")
    ap.add_argument("--no-log", action="store_true")
    args = ap.parse_args()

    cases = [json.loads(line) for line in open(args.cases, encoding="utf-8") if line.strip()]
    sanad = Sanad(log_path=str(ROOT / "logs" / "eval_requests.jsonl"))
    llm.LEDGER.reset()
    by_cat, failures = defaultdict(lambda: [0, 0]), []
    for case in cases:
        r = sanad.answer(case["text"], RECEIVED)
        fails = check(case, r)
        by_cat[case["category"]][0] += not fails
        by_cat[case["category"]][1] += 1
        if fails:
            failures.append({"id": case["id"], "text": case["text"], "fails": fails})

    total_pass = sum(p for p, _ in by_cat.values())
    rates = {c: round(p / n, 3) for c, (p, n) in sorted(by_cat.items())}
    n = len(cases)
    run = {"time": dt.datetime.now().isoformat(timespec="seconds"), "commit": commit(), **llm.describe(),
           "note": args.note, "normalise_arabic": sanad.retriever.normalise_arabic,
           "abstain_score": sanad.abstain_score, "abstain_coverage": sanad.abstain_coverage,
           "cases": n, "pass_rate": round(total_pass / n, 3), "by_category": rates,
           "model_calls_per_request": round(llm.LEDGER.calls / n, 2),
           "input_tokens_per_request": round(llm.LEDGER.input_tokens / n, 1),
           "output_tokens_per_request": round(llm.LEDGER.output_tokens / n, 1),
           "failed_ids": [f["id"] for f in failures]}

    print(f"Sanad evaluation · {n} cases · {run['provider']} / {run['model']} · normalise={run['normalise_arabic']}")
    for c, (p, k) in sorted(by_cat.items()):
        print(f"  {c:13} {p:>2}/{k:<2} {p / k:6.1%}")
    print(f"  {'overall':13} {total_pass:>2}/{n:<2} {total_pass / n:6.1%}")
    if args.show_failures or failures:
        for f in failures:
            print(f"  ✗ {f['id']}: {f['text'][:60]} → {'; '.join(f['fails'])}")
    if not args.no_log:
        with open(ROOT / "runs.jsonl", "a", encoding="utf-8") as fh:
            fh.write(json.dumps(run, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
