"""Public bridge from source trees to the thinker evaluator."""

from typing import Iterable, Mapping, Sequence

from compiler_mapping import CompiledTree, SourceNode, compile_tree, source_role
from thinker import DefenseConfiguration, analyze_tree
from thinker_intervals import IntervalSet, format_interval_set


class InputRequirement:
    """A source node that needs interval or defense-cost input."""

    def __init__(self, path: Sequence[int], label: str, role: str, is_defense: bool):
        self.path = tuple(path)
        self.label = label
        self.role = role
        self.is_defense = is_defense


class AttackNodePriority:
    """A priority BAS identifier paired with its source label."""

    def __init__(self, node_id: str, label: str):
        self.node_id = node_id
        self.label = label


class ImportedTreeAnalysis:
    """Evaluation results decorated with labels from the source tree."""

    def __init__(
        self,
        feasible: Iterable[DefenseConfiguration],
        ranked: Iterable[DefenseConfiguration],
        defense_labels: Mapping[str, str],
        priority_attack_nodes: Iterable[AttackNodePriority] = (),
    ):
        self.feasible = tuple(feasible)
        self.ranked = tuple(ranked)
        self.defense_labels = defense_labels
        self.priority_attack_nodes = tuple(priority_attack_nodes)


def _collect_defender_requirements(
    node: SourceNode,
    path: tuple[int, ...],
    requirements: dict[tuple[int, ...], InputRequirement],
    attack_children: list[tuple[SourceNode, tuple[int, ...]]],
) -> None:
    has_defender_child = any(
        source_role(child) == "defender" for child in node.children
    )
    if not has_defender_child:
        requirements[path] = InputRequirement(
            path, node.label, "Defender", True
        )
    for index, child in enumerate(node.children):
        child_path = path + (index,)
        if source_role(child) == "attacker":
            attack_children.append((child, child_path))
        else:
            _collect_defender_requirements(
                child, child_path, requirements, attack_children
            )


def _collect_attacker_requirements(
    node: SourceNode,
    path: tuple[int, ...],
    requirements: dict[tuple[int, ...], InputRequirement],
) -> None:
    attack_children: list[tuple[SourceNode, tuple[int, ...]]] = []
    for index, child in enumerate(node.children):
        child_path = path + (index,)
        if source_role(child) == "attacker":
            attack_children.append((child, child_path))
        else:
            _collect_defender_requirements(
                child, child_path, requirements, attack_children
            )
    if not attack_children:
        requirements[path] = InputRequirement(
            path, node.label, "Attacker", False
        )
    for child, child_path in attack_children:
        _collect_attacker_requirements(child, child_path, requirements)


def input_requirements(root: SourceNode) -> tuple[InputRequirement, ...]:
    """Find attack BAS nodes and selectable defense options."""
    if source_role(root) != "attacker":
        raise ValueError("The imported tree root must have the Attacker role.")
    requirements: dict[tuple[int, ...], InputRequirement] = {}
    _collect_attacker_requirements(root, (), requirements)
    return tuple(requirements[path] for path in sorted(requirements))


def analyze_imported_tree(
    root: SourceNode,
    budget: float,
    criterion: str = "min_lower",
) -> ImportedTreeAnalysis:
    """Compile the source tree and delegate evaluation to thinker."""
    compiled = compile_tree(root)
    analysis = analyze_tree(
        compiled.root,
        compiled.defenses,
        budget=budget,
        criterion=criterion,
    )
    priority_nodes = _map_priority_nodes(compiled, analysis.priority_bas_ids)
    return ImportedTreeAnalysis(
        analysis.feasible,
        analysis.ranked,
        compiled.defense_labels,
        priority_nodes,
    )


def _map_priority_nodes(
    compiled: CompiledTree,
    priority_ids: Iterable[str],
) -> tuple[AttackNodePriority, ...]:
    priority_id_set = set(priority_ids)
    return tuple(
        AttackNodePriority(node_id, label)
        for node_id, label in compiled.attack_bas_labels.items()
        if node_id in priority_id_set
    )


def _print_configurations(analysis: ImportedTreeAnalysis) -> None:
    for rank, configuration in enumerate(analysis.ranked, start=1):
        selected = [
            analysis.defense_labels[defense_id]
            for defense_id in configuration.active_defenses
        ]
        defense_text = ", ".join(selected) if selected else "Tidak ada"
        print(
            f"{rank}. Pertahanan: {defense_text}; "
            f"κ_D={configuration.deployment_cost:g}; "
            f"S_δ={format_interval_set(configuration.result)}"
        )


def _print_best_configuration(
    analysis: ImportedTreeAnalysis,
    budget: float,
) -> None:
    best = analysis.ranked[0]
    selected = [
        analysis.defense_labels[defense_id]
        for defense_id in best.active_defenses
    ]
    defense_text = ", ".join(selected) if selected else "Tidak ada"
    remaining_budget = budget - best.deployment_cost
    _print_selection_criteria()
    _print_priority_nodes(analysis.priority_attack_nodes)
    print(
        "\nKonfigurasi pertahanan terbaik yang memenuhi budget:"
        f"\n- Pertahanan: {defense_text}"
        f"\n- Biaya deployment: κ_D={best.deployment_cost:g} "
        f"dari B={budget:g} (sisa={remaining_budget:g})"
        f"\n- Biaya serangan residual: S_δ={format_interval_set(best.result)}"
    )


def _print_selection_criteria() -> None:
    print(
        "\nKriteria pemilihan: memaksimalkan min_lower residual; "
        "jika seri, memilih biaya deployment terendah."
    )


def _print_priority_nodes(nodes: Sequence[AttackNodePriority]) -> None:
    print("\nNode serangan prioritas pada jalur residual paling murah (min_lower):")
    if not nodes:
        print("- Tidak ada jalur serangan feasible.")
        return
    for node in nodes:
        print(f"- {node.label} ({node.node_id})")


def print_analysis(analysis: ImportedTreeAnalysis, budget: float) -> None:
    """Print feasible choices, rankings, priority nodes, and residual costs."""
    print(
        f"\nKonfigurasi feasible (B={budget:g}), "
        "diurutkan menurut max min_lower:"
    )
    _print_configurations(analysis)
    if analysis.ranked:
        _print_best_configuration(analysis, budget)


def run_analysis(root: SourceNode, budget: float) -> ImportedTreeAnalysis:
    """Compile, evaluate, print the report, and return the analysis."""
    analysis = analyze_imported_tree(root, budget)
    print_analysis(analysis, budget)
    return analysis
