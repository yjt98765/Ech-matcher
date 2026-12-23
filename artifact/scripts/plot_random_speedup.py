"""Plot runtime and speedup versus qubits at 700 gates and gates at 10 qubits."""

from __future__ import annotations

import argparse
from pathlib import Path
from plot_fixed_speedup import Benchmark, DATA_DIR, parse_benchmark, read_table
import matplotlib.pyplot as plt


DEFAULT_RANDOM_INPUT = DATA_DIR / "random.dat"
DEFAULT_OUTPUT = DEFAULT_RANDOM_INPUT.parent / "scale_with_qubits.png"
DEFAULT_GATES_OUTPUT = DEFAULT_RANDOM_INPUT.parent / "scale_with_gates.png"


def read_random_benchmarks(path: Path) -> list[Benchmark]:
    """Read random-circuit results; time_qh and gates_qh are intentionally ignored."""
    header, rows = read_table(path)
    required = {"gates", "nqubits", "time_q", "time_h"}
    missing = required.difference(header)
    if missing:
        raise ValueError(f"{path} is missing columns: {', '.join(sorted(missing))}")

    column = {name: header.index(name) for name in required}
    benchmarks = [
        parse_benchmark(
            path=path,
            line_number=line_number,
            name=f"random_{row[column['gates']]}",
            gates=row[column["gates"]],
            qubits=row[column["nqubits"]],
            qiskit_time=row[column["time_q"]],
            hgraph_time=row[column["time_h"]],
        )
        for line_number, row in rows
    ]
    if not benchmarks:
        raise ValueError(f"{path} contains no random-circuit rows")
    return benchmarks


def plot_scaling(
    benchmarks: list[Benchmark],
    x_values: list[int],
    xlabel: str,
    title: str,
    output: Path,
    dpi: int,
) -> None:
    """Draw runtimes and speedup on a shared X axis with two Y axes."""
    figure, axis = plt.subplots(figsize=(4, 5), constrained_layout=True)
    speedup_axis = axis.twinx()
    axis.plot(
        x_values,
        [row.hgraph_time for row in benchmarks],
        marker="o",
        linewidth=2,
        label="ECH",
    )
    axis.plot(
        x_values,
        [row.qiskit_time for row in benchmarks],
        marker="s",
        linewidth=2,
        label="Qiskit",
    )
    axis.set_xlabel(xlabel)
    axis.set_ylabel("Execution time (s)")
    axis.set_title(title)
    axis.set_xticks(sorted(set(x_values)))
    axis.set_yscale("log")
    axis.grid(True, which="major", alpha=0.3)

    speedup_axis.plot(
        x_values,
        [row.speedup for row in benchmarks],
        marker="^",
        linestyle="--",
        linewidth=2,
        color="tab:green",
        label="Speedup",
    )
    speedup_axis.set_ylabel("Speedup (Qiskit / ECH)", color="tab:green")
    speedup_axis.tick_params(axis="y", colors="tab:green")
    speedup_axis.spines["right"].set_color("tab:green")
    speedup_axis.set_ylim(bottom=0)

    time_lines, time_labels = axis.get_legend_handles_labels()
    speedup_lines, speedup_labels = speedup_axis.get_legend_handles_labels()
    axis.legend(time_lines + speedup_lines, time_labels + speedup_labels, loc="upper left")

    output.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(output, dpi=dpi, bbox_inches="tight")
    plt.close(figure)
    print(
        f"Saved execution time and speedup for {len(benchmarks)} benchmarks "
        f"to {output.resolve()}"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_RANDOM_INPUT)
    parser.add_argument(
        "--output", type=Path, default=DEFAULT_OUTPUT,
        help="Output figure for varying qubits at 700 gates.",
    )
    parser.add_argument(
        "--gates-output", type=Path, default=DEFAULT_GATES_OUTPUT,
        help="Output figure for varying gates at 10 qubits.",
    )
    parser.add_argument("--dpi", type=int, default=300)
    args = parser.parse_args()
    if args.output.resolve() == args.gates_output.resolve():
        parser.error("--output and --gates-output must be different paths")

    # nqubits, time_h, and time_q are columns 2, 4, and 6, respectively.
    benchmarks = read_random_benchmarks(args.input)
    qubit_benchmarks = sorted(
        (row for row in benchmarks if row.gates == 700),
        key=lambda row: row.qubits,
    )
    gate_benchmarks = sorted(
        (row for row in benchmarks if row.qubits == 10),
        key=lambda row: row.gates,
    )
    if not qubit_benchmarks:
        parser.error(f"{args.input} contains no rows with 700 gates")
    if not gate_benchmarks:
        parser.error(f"{args.input} contains no rows with 10 qubits")

    plot_scaling(
        qubit_benchmarks,
        [row.qubits for row in qubit_benchmarks],
        "Number of qubits",
        "Random circuits with 700 gates",
        args.output,
        args.dpi,
    )
    plot_scaling(
        gate_benchmarks,
        [row.gates for row in gate_benchmarks],
        "Number of gates",
        "Random circuits with 10 qubits",
        args.gates_output,
        args.dpi,
    )


if __name__ == "__main__":
    main()
