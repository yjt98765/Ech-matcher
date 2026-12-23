import copy
from typing import Dict
from ech_matcher.graph import Circuit, to_H_Graph, H_Graph_to_Cir
import ech_matcher.match as matcher
from ech_matcher.match import (
    preprocess_cost_dict, calculate_cost, match, replace_cir
)

def opt_with_patterns(
        cir: Circuit,
        patterns: list[Circuit],
        cost_dict: Dict[tuple[str, int], int] | None = None,
    ) -> Circuit:
    """Optimize ``cir`` with multiple patterns."""

    cost_dict = preprocess_cost_dict(cost_dict)
    cir_g = to_H_Graph(cir)

    cost_thresholds = []
    pattern_gs = []
    for pattern in patterns:
        cost_threshold = calculate_cost(pattern.data, cost_dict) / 2
        cost_thresholds.append(cost_threshold)
        # Double the pattern to support wrap around matching
        copied_gates = [copy.copy(g) for g in pattern.data]
        pattern2 = Circuit(pattern.num_qubits, pattern.data + copied_gates)
        pattern_g = to_H_Graph(pattern2)
        pattern_gs.append(pattern_g)

    while True:
        for pattern_g, cost_threshold in zip(pattern_gs, cost_thresholds):
            matcher.best_matched_nodes = {}
            matcher.best_matched_gates = {}
            matcher.best_matched_qubits = {}
            matcher.best_cost = 0
            for gate in cir_g.gates:
                node = gate.nodes[gate.q_t] if gate.q_t != -1 else next(iter(gate.nodes.values()))
                for qubit in range(pattern_g.num_qubits):
                    pnode = pattern_g.start_nodes[qubit].successor
                    while pnode.successor is not None:
                        if pnode.is_commutable(node):
                            match(cir_g, pattern_g, cost_dict, {pnode: node}, {}, {qubit: node.qubit}, 0)
                        pnode = pnode.successor

            cost = calculate_cost(matcher.best_matched_gates.values(), cost_dict)
            if cost > cost_threshold:
                cir_g = replace_cir(cir_g, pattern_g, matcher.best_matched_gates, matcher.best_matched_qubits)
                break
        else:
            break

    cir_n = H_Graph_to_Cir(cir_g)
    return cir_n

def opt_a_circuit(
        cir: Circuit,
        pattern: Circuit,
        cost_dict: Dict[tuple[str, int], int] | None = None,
    ):
    """Optimize ``cir`` with one pattern."""
    return opt_with_patterns(cir, [pattern], cost_dict)

def opt_with_patterns_no_restart(
        cir: Circuit,
        patterns: list[Circuit],
        cost_dict: Dict[tuple[str, int], int] | None = None,
        early_exit: bool = True
    ) -> Circuit:
    """Optimize ``cir`` with multiple patterns."""

    cost_dict = preprocess_cost_dict(cost_dict)
    cir_g = to_H_Graph(cir)

    for pattern in patterns:
        cost_threshold = calculate_cost(pattern.data, cost_dict) / 2
        # Double the pattern to support wrap around matching
        copied_gates = [copy.copy(g) for g in pattern.data]
        pattern2 = Circuit(pattern.num_qubits, pattern.data + copied_gates)
        pattern_g = to_H_Graph(pattern2)

        idx = 0
        while idx < len(cir_g.gates):
            matcher.best_matched_nodes = {}
            matcher.best_matched_gates = {}
            matcher.best_matched_qubits = {}
            matcher.best_cost = 0
            gate = cir_g.gates[idx]
            node = gate.nodes[gate.q_t] if gate.q_t != -1 else next(iter(gate.nodes.values()))
            for qubit in range(pattern_g.num_qubits):
                pnode = pattern_g.start_nodes[qubit].successor
                while pnode.successor is not None:
                    if pnode.is_commutable(node):
                        match(
                            cir_g, pattern_g, cost_dict, {pnode: node}, {}, {qubit: node.qubit},
                            0, early_exit=early_exit
                        )
                    pnode = pnode.successor

            cost = calculate_cost(matcher.best_matched_gates.values(), cost_dict)
            if cost > cost_threshold:
                cir_g = replace_cir(cir_g, pattern_g, matcher.best_matched_gates, matcher.best_matched_qubits)
                idx = max(0, idx - len(pattern_g.gates) // 2)
            else:
                idx += 1

    cir_n = H_Graph_to_Cir(cir_g)
    return cir_n
