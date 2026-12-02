"""Summarize paired readability outcomes and draw comparison charts."""

import argparse
import json
from pathlib import Path
from statistics import mean

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


MODES = ("baseline", "improved")
METRICS = ("flesch_kincaid_grade", "smog_grade")
LEVELS = ("simple", "standard", "advanced")


def summarize(rows):
    counts = {}
    for level in LEVELS:
        cases = [r for r in rows if r["level"] == level and r["status"] == "answered"]
        target_pairs = [
            r for r in cases if all(r[m]["target_met"] is not None for m in MODES)
        ]
        metrics = {}
        for metric in METRICS:
            comparable = [
                r for r in cases if all(r[m]["scores"][metric] is not None for m in MODES)
            ]
            metrics[metric] = {
                "comparable_pairs": len(comparable),
                **{m: round(mean(r[m]["scores"][metric] for r in comparable), 2)
                   if comparable else None for m in MODES},
            }
        counts[level] = {
            "answered_pairs": len(cases),
            "assessable_pairs": len(target_pairs),
            "target_met": {m: sum(r[m]["target_met"] for r in target_pairs) for m in MODES},
            "metrics": metrics,
        }
    return {
        "total_pairs": len(rows), "answered_pairs": sum(r["status"] == "answered" for r in rows),
        "changed_answers": sum(r["status"] == "answered" and r["baseline"]["answer"]["text"]
                               != r["improved"]["answer"]["text"] for r in rows),
        "levels": counts,
    }


def plot(summary, path):
    figure, axes = plt.subplots(1, 3, figsize=(11, 4.1), layout="constrained")
    for axis, metric, title in zip(
        axes, ("target_met", *METRICS),
        ("Met readability target", "Flesch–Kincaid grade", "SMOG grade"),
    ):
        for mode, offset, color in zip(MODES, (-0.19, 0.19), ("#356d9b", "#bc593c")):
            for index, level in enumerate(LEVELS):
                info = summary["levels"][level]
                if metric == "target_met":
                    n = info["assessable_pairs"]
                    value = 100 * info["target_met"][mode] / n if n else None
                else:
                    value = info["metrics"][metric][mode]
                if value is not None:
                    axis.bar(index + offset, value, width=0.34, color=color,
                             label=mode.title() if index == 0 else None)
        axis.set_xticks(range(len(LEVELS)), [level.title() for level in LEVELS])
        axis.set_title(title)
        axis.grid(axis="y", alpha=0.2)
        if metric == "target_met":
            axis.set_ylim(0, 100)
            axis.set_ylabel("Percent of assessable pairs")
        else:
            axis.set_ylabel("Mean grade, paired scores only")
            for index, level in enumerate(LEVELS):
                if not summary["levels"][level]["metrics"][metric]["comparable_pairs"]:
                    axis.text(index, 0.08, "N/A", ha="center", transform=axis.get_xaxis_transform())
            if not axis.patches:
                axis.set_ylim(0, 1)
                axis.set_yticks([])
    axes[0].legend(frameon=False)
    figure.suptitle("Baseline vs. readability-revised RAG · local pilot", fontweight="bold")
    figure.savefig(path, dpi=175)
    plt.close(figure)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results_dir", type=Path)
    directory = parser.parse_args().results_dir
    rows = [json.loads(line) for line in (directory / "pairs.jsonl").read_text().splitlines()]
    if not rows:
        parser.error("No evaluation pairs found.")
    summary = summarize(rows)
    (directory / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    plot(summary, directory / "readability_comparison.png")
