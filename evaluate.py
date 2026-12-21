"""Run a fixed development set. Retrieval and answer checks are scored separately."""

import argparse
import asyncio
import json
import os
from pathlib import Path

from assistant import answer, read_rows


async def run(llm=False, ragas=False, guard=True):
    if ragas:
        os.environ["RAGAS_DO_NOT_TRACK"] = "true"
        from ragas.metrics.collections import StringPresence

        metric = StringPresence()
    rows = []
    for case in read_rows("questions.txt"):
        result = answer(case["question"], llm, guard)
        ref, got = case["expected"].lower(), result["answer"].lower()
        match = ref in got
        if ragas:
            match = bool((await metric.ascore(reference=ref, response=got)).value)
        citation_ok = case["source"] == result["source"]
        ok = citation_ok and match
        if case["source"] == "NONE":
            ok = citation_ok and result["answer"] == "INSUFFICIENT"
        rows.append(
            {
                "pass": ok,
                "citation_ok": citation_ok,
                "contains_expected": match,
                "case": case,
                "result": result,
            }
        )
        print("PASS" if ok else "MISS", case["source"], "->", result["source"], case["question"])
    supported = [r for r in rows if r["case"]["source"] != "NONE"]
    top1 = sum(r["citation_ok"] for r in supported)
    top3 = sum(r["case"]["source"] in r["result"]["hits"] for r in supported)
    refusals = sum(r["pass"] for r in rows if r["case"]["source"] == "NONE")
    passed = sum(r["pass"] for r in rows)
    print("Weak-match guard:", guard)
    print(
        "Mode:",
        "Ollama" if llm else "extractive",
        "/",
        "Ragas StringPresence" if ragas else "substring",
    )
    print(
        f"Correct answer token + citation or abstention: {passed}/{len(rows)} ({100 * passed / len(rows):.0f}%)"
    )
    print(f"Supported: top-1 {top1}/{len(supported)}, hit@3 {top3}/{len(supported)}")
    print(f"Unsupported: abstention {refusals}/{len(rows) - len(supported)}")
    folder = Path("out")
    folder.mkdir(exist_ok=True)
    name = (
        ("llm" if llm else "baseline")
        + ("-guard" if guard else "-raw")
        + ("-ragas" if ragas else "")
        + ".json"
    )
    (folder / name).write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--llm", action="store_true")
    cli.add_argument("--ragas", action="store_true")
    cli.add_argument("--raw", action="store_true", help="Disable the weak-match guard")
    args = cli.parse_args()
    asyncio.run(run(args.llm, args.ragas, not args.raw))
