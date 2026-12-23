import os
import time
from .quipper_to_circuit import parse_quipper_to_circuit
from ..ablations.match import opt_a_circuit, opt_with_patterns, opt_with_patterns_no_restart
import ech_matcher.match as matcher
from ech_matcher.patterns.registry import get_all_patterns
from ech_matcher.patterns.nct.nct_5a_3 import nct_5a_3

template = nct_5a_3()

print(
    "name", "gates", "qubits", 
    "Igates", "ITime", "Igates2", "ITime2",
    "Egates", "ETime", "Egates2", "ETime2",
    "Rgates2", "RTime2",
    sep="\t"
)

# Set the directory containing the Quipper files
QUIPPER_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data')

all_templates = get_all_patterns()

for fname in sorted(os.listdir(QUIPPER_DIR)):
    src_path = os.path.join(QUIPPER_DIR, fname)
    cir = parse_quipper_to_circuit(src_path)
    original_gates = len(cir.data)

    t_start = time.perf_counter()
    cir_opt = opt_a_circuit(cir, template)
    imm_time = time.perf_counter() - t_start
    imm_gates = len(cir_opt.data)

    t_start = time.perf_counter()
    cir_opt2 = opt_with_patterns(cir, all_templates)
    imm_time2 = time.perf_counter() - t_start
    imm_gates2 = len(cir_opt2.data)

    t_start = time.perf_counter()
    cir_opt = matcher.opt_a_circuit(cir, template, early_exit=False)
    early_time = time.perf_counter() - t_start
    early_gates = len(cir_opt.data)

    t_start = time.perf_counter()
    cir_opt2 = matcher.opt_with_patterns(cir, all_templates, early_exit=False)
    early_time2 = time.perf_counter() - t_start
    early_gates2 = len(cir_opt2.data)

    t_start = time.perf_counter()
    cir_opt2 = opt_with_patterns_no_restart(cir, all_templates)
    restart_time2 = time.perf_counter() - t_start
    restart_gates2 = len(cir_opt2.data)

    print(
        fname, original_gates, cir.num_qubits,
        imm_gates, f"{imm_time:.3f}", imm_gates2, f"{imm_time2:.3f}",
        early_gates, f"{early_time:.3f}", early_gates2, f"{early_time2:.3f}",
        restart_gates2, f"{restart_time2:.3f}",
        sep="\t", flush=True
    )
