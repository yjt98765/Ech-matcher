"""Compare I/E/R ablations with the matching H baselines.

Gate deltas are method - baseline; runtime ratios are method / baseline.
The output table preserves input order, benchmark names, gates, and qubits.
Separate runtime figures show methods without immediate replacement (I) and
without early exit (E).
R traverses the 65 templates once without restarting after a match; its figure
shows both gate differences and runtime ratios against the 65-template baseline.
"""

from __future__ import annotations

import argparse
import csv
import math
from pathlib import Path

from plot_fixed_speedup import DATA_DIR, read_table
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator


METHODS = ("I", "E", "R")
METHOD_NAMES = {
    "I": "w/o immediate replacement",
    "E": "w/o early exit",
    "R": "w/o template restart",
}
VERSIONS = (("", 1), ("2", 65))
METHOD_VERSIONS = {"H": VERSIONS, "I": VERSIONS, "E": VERSIONS, "R": (("2", 65),)}
METADATA = ("name", "gates", "qubits")


def read_results(path: Path, methods: tuple[str, ...]) -> dict[str, dict]:
    """Read named columns and reject ambiguous or invalid benchmark rows."""
    header, rows = read_table(path)
    required = set(METADATA) | {
        f"{method}{metric}{suffix}"
        for method in methods
        for suffix, _ in METHOD_VERSIONS[method]
        for metric in ("gates", "Time")
    }
    missing = required.difference(header)
    if missing:
        raise ValueError(f"{path}: missing columns: {', '.join(sorted(missing))}")
    if len(set(header)) != len(header):
        raise ValueError(f"{path}: duplicate column names")
    results = {}
    for line_number, values in rows:
        row = dict(zip(header, values))
        name = row["name"]
        if name in results:
            raise ValueError(f"{path}:{line_number}: duplicate benchmark {name}")
        for column in required - {"name"}:
            try:
                value = float(row[column]) if "Time" in column else int(row[column])
            except ValueError as error:
                raise ValueError(
                    f"{path}:{line_number}: invalid {column}: {row[column]}"
                ) from error
            if not math.isfinite(value) or value < 0 or (
                ("Time" in column or column in ("gates", "qubits")) and value == 0
            ):
                raise ValueError(f"{path}:{line_number}: invalid {column}: {value}")
            row[column] = value
        results[name] = row
    if not results:
        raise ValueError(f"{path}: no benchmark rows")
    return results


def compare_results(raw_path: Path, baseline_path: Path) -> list[dict]:
    raw = read_results(raw_path, METHODS)
    baseline = read_results(baseline_path, ("H",))
    if raw.keys() != baseline.keys():
        raise ValueError(
            "Benchmark names differ: "
            f"missing from baseline={sorted(raw.keys() - baseline.keys())}; "
            f"missing from ablation={sorted(baseline.keys() - raw.keys())}"
        )
    comparisons = []
    for name, row in raw.items():
        reference = baseline[name]
        if any(row[key] != reference[key] for key in ("gates", "qubits")):
            raise ValueError(f"{name}: original gates or qubits differ from baseline")
        result = {key: row[key] for key in METADATA}
        for method in METHODS:
            for suffix, templates in METHOD_VERSIONS[method]:
                result[f"{method}_gates_delta_{templates}"] = (
                    row[f"{method}gates{suffix}"] - reference[f"Hgates{suffix}"]
                )
                result[f"{method}_time_ratio_{templates}"] = (
                    row[f"{method}Time{suffix}"] / reference[f"HTime{suffix}"]
                )
        comparisons.append(result)
    return comparisons


def write_comparisons(rows: list[dict], output: Path) -> None:
    """Write a tab-separated table with explicit delta/ratio column names."""
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), delimiter="\t")
        writer.writeheader()
        writer.writerows(rows)


def plot_comparisons(rows: list[dict], method: str, output: Path, dpi: int) -> None:
    """Plot one ablation's runtime ratios, using a symbol per template count."""
    if method == "R":
        plot_single_pass(rows, output, dpi)
        return
    figure, axis = plt.subplots(figsize=(6.4, 4.5), constrained_layout=True)
    gates = [row["gates"] for row in rows]
    for templates, color, marker in ((1, "tab:blue", "o"), (65, "tab:orange", "^")):
        axis.scatter(
            gates,
            [row[f"{method}_time_ratio_{templates}"] for row in rows],
            marker=marker,
            s=55,
            facecolors="none",
            edgecolors=color,
            linewidths=1.4,
            label=f"{templates} template{'s' if templates != 1 else ''}",
            zorder=3,
        )
    axis.axhline(1, color="0.4", linestyle="--", linewidth=1, label="Baseline")
    axis.set_title(METHOD_NAMES[method])
    axis.set_ylabel("Runtime ratio (method / baseline)")
    axis.set_xlabel("Original number of gates")
    axis.set_xscale("log")
    axis.set_yscale("log")
    axis.grid(alpha=0.2)
    axis.legend()
    output.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(output, dpi=dpi, bbox_inches="tight")
    plt.close(figure)


def plot_single_pass(rows: list[dict], output: Path, dpi: int) -> None:
    """Show the gate/runtime tradeoff of traversing all 65 templates once."""
    figure, runtime_axis = plt.subplots(figsize=(7.6, 4.8), constrained_layout=True)
    gate_axis = runtime_axis.twinx()
    runtime_axis.set_title(METHOD_NAMES["R"])
    gates = [row["gates"] for row in rows]
    points = []
    for axis, metric, reference, ylabel, color, marker, label in (
        (runtime_axis, "time_ratio", 1, "Runtime ratio (method / baseline)",
         "tab:blue", "o", "Runtime"),
        (gate_axis, "gates_delta", 0, "Gate difference (method - baseline)",
         "tab:orange", "^", "Gates"),
    ):
        points.append(axis.scatter(
            gates, [row[f"R_{metric}_65"] for row in rows],
            marker=marker, s=55, facecolors="none", edgecolors=color,
            linewidths=1.4, label=label, zorder=3,
        ))
        axis.axhline(reference, color=color, linestyle="--", linewidth=1, alpha=0.5)
        axis.set_ylabel(ylabel, color=color)
        axis.tick_params(axis="y", colors=color)
    runtime_axis.set_xlabel("Original number of gates")
    runtime_axis.set_xscale("log")
    runtime_axis.set_yscale("log")
    runtime_axis.tick_params(axis="y", which="both", colors="tab:blue")
    runtime_axis.grid(alpha=0.2)
    runtime_axis.spines["left"].set_color("tab:blue")
    gate_axis.spines["right"].set_color("tab:orange")
    gate_axis.yaxis.set_major_locator(MaxNLocator(integer=True))
    gate_axis.margins(y=0.12)
    gate_axis.legend(handles=points, loc="center left", bbox_to_anchor=(0.02, 0.28))
    # Identify benchmarks whose final gate count differs from the baseline.
    for row in rows:
        if row["R_gates_delta_65"]:
            gate_axis.annotate(
                row["name"], (row["gates"], row["R_gates_delta_65"]),
                xytext=(6, 8), textcoords="offset points", fontsize=9,
            )
    output.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(output, dpi=dpi, bbox_inches="tight")
    plt.close(figure)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DATA_DIR / "ablation_raw.dat")
    parser.add_argument("--baseline", type=Path, default=DATA_DIR / "fixed.dat")
    parser.add_argument("--table-output", type=Path, default=DATA_DIR / "ablation.dat")
    parser.add_argument(
        "--no-immediate-output", type=Path,
        default=DATA_DIR / "ablation_no_immediate_replace.png",
    )
    parser.add_argument(
        "--no-early-output", type=Path,
        default=DATA_DIR / "ablation_no_early_exit.png",
    )
    parser.add_argument(
        "--single-pass-output", type=Path,
        default=DATA_DIR / "ablation_single_pass.png",
    )
    parser.add_argument("--dpi", type=int, default=300)
    args = parser.parse_args()
    inputs = {args.input.resolve(), args.baseline.resolve()}
    figure_outputs = {
        "I": args.no_immediate_output,
        "E": args.no_early_output,
        "R": args.single_pass_output,
    }
    outputs = {args.table_output.resolve(), *(path.resolve() for path in figure_outputs.values())}
    if len(outputs) != len(figure_outputs) + 1 or inputs & outputs:
        parser.error("Output paths must differ from each other and from input paths")
    if args.dpi <= 0:
        parser.error("--dpi must be positive")
    rows = compare_results(args.input, args.baseline)
    write_comparisons(rows, args.table_output)
    print(f"Saved {len(rows)} benchmark comparisons to {args.table_output.resolve()}")
    for method, output in figure_outputs.items():
        plot_comparisons(rows, method, output, args.dpi)
        print(f"Saved {METHOD_NAMES[method]} figure to {output.resolve()}")


if __name__ == "__main__":
    main()
