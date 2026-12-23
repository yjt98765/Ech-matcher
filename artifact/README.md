# Artifact for *Template Matching for Quantum Circuits Using Eigen-Cluster Hypergraphs*

This directory contains the scripts, benchmark circuits, and reference results
needed to reproduce the experiments in Section VI of the paper *Template
Matching for Quantum Circuits Using Eigen-Cluster Hypergraphs*.

All commands below must be run from the repository root, not from the
`artifact/` directory.

## Artifact contents

```text
artifact/
|-- README.md
|-- ablations/            # Matcher variants used in the ablation experiment
|-- data/                 # Quipper benchmark circuits used in Section VI.B
|-- expected-results/     # Reference measurements and figures
`-- scripts/
    |-- fixed_circuit.py
    |-- plot_ablation.py
    |-- plot_random_speedup.py
    |-- plot_fixed_speedup.py
    |-- quipper_to_circuit.py
    |-- random_circuit.py
    |-- run_ablation.py
    `-- scale_with_ngate.py
```

The reference results are:

| File | Paper result | Description |
| --- | --- | --- |
| `expected-results/random.dat` | Table II | Random-circuit gate counts and running times |
| `expected-results/scale_with_qubits.png` | Figure 9 | Execution time and speed-up versus qubit count at 700 gates |
| `expected-results/scale_with_gates.png` | Figure 9 | Execution time and speed-up versus gate count at 10 qubits |
| `expected-results/fixed.dat` | Table III | Fixed-circuit gate counts and running times |
| `expected-results/speedup.png` | Figure 10 | Speed-up of ECH Matcher over Qiskit |
| `expected-results/scale.dat` | Figure 11 | Raw measurements used to construct the figure |
| `expected-results/scale.png` | Figure 11 | Figure included in the paper |
| `expected-results/ablation_raw.dat` | Ablation experiment | Gate counts and running times for the three ablations |
| `expected-results/ablation.dat` | Ablation experiment | Gate-count differences and runtime ratios relative to ECH Matcher |
| `expected-results/ablation_no_immediate_replace.png` | Ablation experiment | Runtime ratios without immediate replacement |
| `expected-results/ablation_no_early_exit.png` | Ablation experiment | Runtime ratios without early exit |
| `expected-results/ablation_single_pass.png` | Ablation experiment | Gate-count differences and runtime ratios without template restart |

The files in `data/` are arithmetic circuits from Nam et al. [1], obtained
from the [`Arithmetic_and_Toffoli` directory of the original repository][nam-data].
They correspond to the files whose original names end in `_after_heavy`; that
suffix was removed here for brevity. The files use the Quipper text format and
are loaded by `scripts/quipper_to_circuit.py`. See the repository's
[`THIRD_PARTY_NOTICES.md`](../THIRD_PARTY_NOTICES.md) for provenance and the
current redistribution status.

## Requirements and setup

The artifact uses Python 3.13 and [uv](https://docs.astral.sh/uv/). The first
setup requires network access to download the locked dependencies.

```console
uv python install 3.13
uv sync --locked --extra artifact
```

This creates `.venv`, installs the local `ech_matcher` source tree and the
artifact plotting dependencies, and uses the exact dependency versions
recorded in `uv.lock`. Activate the environment before running the commands in
this guide.

On Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

On Linux or macOS:

```bash
source .venv/bin/activate
```

Confirm the setup before starting a long experiment:

```console
python -c "import ech_matcher, qiskit; print('artifact environment ready')"
```

The remaining commands assume that this virtual environment is active.

## Quick smoke test

The following command runs only ECH Matcher on the eight random circuits and
normally completes in seconds:

```console
python artifact/scripts/random_circuit.py ech
```

A successful run prints a tab-separated header followed by eight rows: four
10-qubit circuits with 100, 300, 500, and 700 gates, followed by four 700-gate
circuits with 6, 14, 18, and 22 qubits. Together, these cover the gate-count
and qubit-count sweeps, with the 10-qubit, 700-gate circuit shared by both.
The output columns are `gates`, `nqubits`, `gates_h`, and `time_h`. The `ech`
argument selects the ECH-Matcher-only mode and skips the substantially slower
Qiskit baselines.

## Section VI.A: random circuits (Table II)

Run the complete comparison with:

```console
python artifact/scripts/random_circuit.py
```

To save the tab-separated output:

```console
python artifact/scripts/random_circuit.py > reproduced-random.dat
```

The complete experiment evaluates ECH Matcher, Qiskit template matching, and
Qiskit template matching with its qubit heuristic. It can take approximately
13 hours, depending on the machine. For the shorter ECH-only run, append
`ech` to either command.

The output columns are:

| Column | Meaning |
| --- | --- |
| `gates` | Number of gates in the generated input circuit |
| `nqubits` | Number of qubits in the input circuit |
| `gates_h`, `time_h` | Gate count and time for ECH Matcher |
| `gates_q`, `time_q` | Gate count and time for Qiskit template matching |
| `gates_qh`, `time_qh` | Gate count and time for Qiskit with its qubit heuristic |

Compare the output with `artifact/expected-results/random.dat`.

### Figure 9: random-circuit execution time and speed-up

Generate the two plots in Figure 9 from the complete random-circuit results:

```console
python artifact/scripts/plot_random_speedup.py --input reproduced-random.dat --output reproduced-scale-with-qubits.png --gates-output reproduced-scale-with-gates.png
```

The first plot varies the qubit count for circuits with 700 gates; the second
varies the gate count for circuits with 10 qubits. Each plot shows ECH Matcher
and Qiskit execution times on a logarithmic left axis, with speed-up
(`Qiskit time / ECH time`) on a linear right axis. The input must contain
`gates`, `nqubits`, `time_h`, and `time_q` columns and include rows for both
selections; ECH-only results are insufficient.

To use the committed `artifact/expected-results/random.dat` instead, omit
`--input`:

```console
python artifact/scripts/plot_random_speedup.py --output reproduced-scale-with-qubits.png --gates-output reproduced-scale-with-gates.png
```

Compare the plots with `artifact/expected-results/scale_with_qubits.png` and
`artifact/expected-results/scale_with_gates.png`, respectively. Without output
options, the script writes to those reference paths. Use distinct paths for
`--output` and `--gates-output`; `--dpi` controls resolution (default: 300).

## Section VI.B: fixed circuits (Table III)

Run the complete comparison with:

```console
python artifact/scripts/fixed_circuit.py
```

To save the tab-separated output:

```console
python artifact/scripts/fixed_circuit.py > reproduced-fixed.dat
```

The script reads every circuit in `artifact/data/`. The complete experiment
can take approximately ten hours because Qiskit is applied repeatedly until
the circuit size stops changing. The shorter ECH-only mode is:

```console
python artifact/scripts/fixed_circuit.py ech
```

The common output columns are `name`, `gates`, and `qubits`, identifying the
benchmark and its original size. The remaining columns report gate count and
time for these configurations:

| Columns | Configuration |
| --- | --- |
| `Qgates`, `QTime` | Qiskit applied repeatedly until the gate count stabilizes; omitted in ECH-only mode |
| `Hgates`, `HTime` | ECH Matcher using the `nct_5a_3` template |
| `Hgates2`, `HTime2` | ECH Matcher using all registered templates |

Compare the output with `artifact/expected-results/fixed.dat`.

### Figure 10: speed-up over Qiskit

After producing the complete Table III results, generate Figure 10
from the fixed-circuit tab-separated data file:

```console
python artifact/scripts/plot_fixed_speedup.py \
  --input reproduced-fixed.dat \
  --output reproduced-speedup.png
```

On Windows PowerShell, use backticks for line continuation or enter the command
on one line:

```powershell
python artifact/scripts/plot_fixed_speedup.py --input reproduced-fixed.dat --output reproduced-speedup.png
```

The figure plots `Qiskit time / ECH time` against the input gate count on
logarithmic axes. Triangles denote fixed arithmetic circuits; color indicates
the number of qubits. Compare the result
with `artifact/expected-results/speedup.png`.

To reproduce the paper figure directly from `artifact/expected-results/fixed.dat`
instead of rerunning the fixed-circuit experiment, use:

```console
python artifact/scripts/plot_fixed_speedup.py --output reproduced-speedup.png
```

## Section VI.C: scalability (Figure 11)

Run the scalability experiment with:

```console
python artifact/scripts/scale_with_ngate.py --output reproduced-scale.png
```

To retain the raw measurements and save the plot:

```console
python artifact/scripts/scale_with_ngate.py --output reproduced-scale.png > reproduced-scale.dat
```

For each circuit size from 10 to 4,010 gates, the script generates 15
six-qubit circuits with fixed seeds. It prints the individual running times,
their mean and standard deviation, the mean optimized gate count, and the
coefficients of a quadratic fit. It saves the reproduced plot to the path
specified by `--output`; no graphical display is required.

Compare the measurements with `artifact/expected-results/scale.dat` and the
plot with `artifact/expected-results/scale.png`.

## Ablation experiment

The ablation experiment uses the fixed arithmetic circuits in `artifact/data/`
to measure the effects of immediate replacement, early exit, and restarting
the template sequence after a successful replacement. Run it from the
repository root and save its tab-separated output:

```console
python -m artifact.scripts.run_ablation > reproduced-ablation-raw.dat
```

Use the module invocation shown above because the runner uses relative
imports. It evaluates all three ablations for every benchmark. The common
columns are `name`, `gates`, and `qubits`, identifying the benchmark and its
original size. Times are measured in seconds.

| Columns | Configuration |
| --- | --- |
| `Igates`, `ITime` | Without immediate replacement, using `nct_5a_3` |
| `Igates2`, `ITime2` | Without immediate replacement, using all 65 registered templates |
| `Egates`, `ETime` | Without early exit, using `nct_5a_3` |
| `Egates2`, `ETime2` | Without early exit, using all 65 registered templates |
| `Rgates2`, `RTime2` | Without template restart: traverse all 65 templates once |

Compare these measurements with `artifact/expected-results/ablation_raw.dat`.
To obtain the corresponding ECH Matcher baseline on the same machine, run:

```console
python artifact/scripts/fixed_circuit.py ech > reproduced-ablation-baseline.dat
```

This supplies the `Hgates`, `HTime`, `Hgates2`, and `HTime2` columns needed
for comparison. Complete fixed-circuit results from Section VI.B also work;
Qiskit measurements are not required. Both input files must contain the same
benchmark names and matching original gate and qubit counts, and all measured
times must be positive.

Generate the comparison table and all three figures with:

```console
python artifact/scripts/plot_ablation.py --input reproduced-ablation-raw.dat --baseline reproduced-ablation-baseline.dat --table-output reproduced-ablation.dat --no-immediate-output reproduced-ablation-no-immediate-replace.png --no-early-output reproduced-ablation-no-early-exit.png --single-pass-output reproduced-ablation-single-pass.png
```

To plot the reference measurements without rerunning the experiments, omit
`--input` and `--baseline`:

```console
python artifact/scripts/plot_ablation.py --table-output reproduced-ablation.dat --no-immediate-output reproduced-ablation-no-immediate-replace.png --no-early-output reproduced-ablation-no-early-exit.png --single-pass-output reproduced-ablation-single-pass.png
```

The default inputs are `artifact/expected-results/ablation_raw.dat` and
`artifact/expected-results/fixed.dat`. Without output options, the script
writes the table and figures to the corresponding `ablation*` reference paths
listed above. All four output paths must differ from one another and from the
input paths. `--dpi` controls figure resolution (default: 300); no graphical
display is required.

The comparison table preserves benchmark order and metadata from the ablation
input. Columns such as `I_gates_delta_1` and `I_time_ratio_65` identify the
ablation and template count. Gate differences are **ablation minus baseline**:
positive values mean more gates remain. Runtime ratios are **ablation divided
by baseline**: values above 1 mean the ablation is slower. Each ablation is
compared with the baseline using the same number of templates.

The immediate-replacement and early-exit figures show runtime ratios for one
and 65 templates against the original gate count on logarithmic axes. The
template-restart figure shows the runtime ratio on a logarithmic left axis
and the gate difference on a linear right axis for 65 templates, with a
logarithmic gate-count axis. It labels benchmarks whose final gate counts
differ from the baseline. Compare the generated table and figures with their
counterparts in `artifact/expected-results/`.

## Interpreting differences

The random-circuit experiments use fixed seeds, so the generated circuits and
their input gate counts are deterministic. With the committed code and the
dependency versions in `uv.lock`, optimized gate counts should normally match
the reference results. Small differences may occur across platforms or Python
versions because template matching uses heuristic choices and tie-breaking.

Running times are inherently machine-dependent and will vary with CPU
performance, operating system, background load, and system configuration.
Reviewers should compare gate counts directly, while evaluating timings and
speed-ups by their overall scale and qualitative trends rather than expecting
identical values.

## Reference

[1] Y. Nam, N. J. Ross, Y. Su, A. M. Childs, and D. Maslov, "Automated
optimization of large quantum circuits with continuous parameters," *npj
Quantum Information*, vol. 4, article 23, 2018.

[nam-data]: https://github.com/njross/optimizer/tree/master/Arithmetic_and_Toffoli
