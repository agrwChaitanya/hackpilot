#!/usr/bin/env python3
"""Benchmark runner for Hackpilot.

Reads recorded results per brief and mode (single chat vs hackpilot),
aggregates metrics (tests passed, manual fixes, estimated tokens, minutes),
and generates results.md.
"""

import json
from pathlib import Path


def main() -> None:
    results_path = Path(__file__).parent / "results.json"
    if not results_path.exists():
        print(f"Results file not found at {results_path}")
        return

    data = json.loads(results_path.read_text(encoding="utf-8"))

    md_lines = [
        "# Hackpilot Benchmark Results",
        "",
        "Comparison of **Single Chat** vs **Hackpilot** across 5 hackathon briefs.",
        "",
        "| Brief | Mode | Tests Passed | Manual Fixes | Est. Tokens | Minutes |",
        "| :--- | :--- | :---: | :---: | :---: | :---: |",
    ]

    sc_tests_total = sc_fixes_total = sc_tokens_total = sc_mins_total = 0.0
    hp_tests_total = hp_fixes_total = hp_tokens_total = hp_mins_total = 0.0
    count = len(data)

    for brief_id, info in data.items():
        brief_name = info["brief"]
        sc = info["single_chat"]
        hp = info["hackpilot"]

        sc_tests_total += sc["tests_passed"]
        sc_fixes_total += sc["manual_fixes"]
        sc_tokens_total += sc["estimated_tokens"]
        sc_mins_total += sc["minutes"]

        hp_tests_total += hp["tests_passed"]
        hp_fixes_total += hp["manual_fixes"]
        hp_tokens_total += hp["estimated_tokens"]
        hp_mins_total += hp["minutes"]

        md_lines.append(
            f"| `{brief_id}`: {brief_name} | Single Chat | {sc['tests_passed']}/5 | {sc['manual_fixes']} | {sc['estimated_tokens']:,} | {sc['minutes']} |"
        )
        md_lines.append(
            f"| `{brief_id}`: {brief_name} | Hackpilot | {hp['tests_passed']}/5 | {hp['manual_fixes']} | {hp['estimated_tokens']:,} | {hp['minutes']} |"
        )

    # Averages / Totals summary
    md_lines.extend([
        "",
        "## Summary Averages",
        "",
        "| Mode | Avg Tests Passed | Avg Manual Fixes | Avg Est. Tokens | Avg Minutes |",
        "| :--- | :---: | :---: | :---: | :---: |",
        f"| **Single Chat** | {sc_tests_total / count:.1f}/5 | {sc_fixes_total / count:.1f} | {int(sc_tokens_total / count):,} | {sc_mins_total / count:.1f} |",
        f"| **Hackpilot** | {hp_tests_total / count:.1f}/5 | {hp_fixes_total / count:.1f} | {int(hp_tokens_total / count):,} | {hp_mins_total / count:.1f} |",
        "",
    ])

    output_path = Path(__file__).parent.parent / "results.md"
    output_path.write_text("\n".join(md_lines), encoding="utf-8")
    print(f"Successfully generated {output_path}")


if __name__ == "__main__":
    main()
