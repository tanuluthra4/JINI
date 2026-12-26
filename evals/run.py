"""Measure routing quality. No tool is ever executed.

    python -m evals.run            # offline rules only
    python -m evals.run --llm      # rules plus Gemini (needs GEMINI_API_KEY)
"""

import argparse
import json
import sys
import time
from pathlib import Path

from jini.agent import create_agent
from jini.config import Settings, load_settings


def is_correct(case: dict, decision) -> bool:
    if decision.tool != case["tool"]:
        return False
    return all(
        str(decision.args.get(key, "")).lower().rstrip(".") == value.lower()
        for key, value in case.get("args", {}).items()
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--llm", action="store_true")
    parser.add_argument("--delay", type=float, default=0, help="seconds between cases")
    options = parser.parse_args()

    # Default targets only, so results don't depend on your targets.json.
    key = model = ""
    if options.llm:
        live = load_settings()
        key, model = live.api_key, live.model
        if not key:
            sys.exit("Set GEMINI_API_KEY to evaluate the LLM.")
    agent = create_agent(Settings(api_key=key, model=model, db_path=":memory:"))

    path = Path(__file__).with_name("cases.jsonl")
    cases = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]
    passed, false_actions, latencies, failures = 0, 0, [], []
    for case in cases:
        start = time.perf_counter()
        try:
            decision = agent.decide(case["text"])
        except Exception as error:
            failures.append(f"{case['text']!r}: {type(error).__name__}")
            continue
        latencies.append((time.perf_counter() - start) * 1000)
        if is_correct(case, decision):
            passed += 1
        else:
            failures.append(f"{case['text']!r}: got {decision.tool} {decision.args}")
        false_actions += case["tool"] is None and decision.tool is not None
        time.sleep(options.delay)

    print(f"mode: {'rules + ' + model if options.llm else 'rules only'}")
    print(f"correct: {passed}/{len(cases)}")
    print(f"actions triggered when none was wanted: {false_actions}")
    if latencies:
        print(f"median latency: {sorted(latencies)[len(latencies) // 2]:.0f} ms")
    for failure in failures:
        print("  miss", failure)
    sys.exit(1 if false_actions else 0)


if __name__ == "__main__":
    main()
