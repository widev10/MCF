"""Public evaluator API for interval costs and defense configurations."""

from itertools import product
from math import isfinite
from typing import Iterable, Mapping, Sequence

from thinker_engine import evaluate_tree, minimum_attack_path_bas_ids
from thinker_intervals import Interval, IntervalSet
from thinker_model import (
    Defense,
    DefenseConfiguration,
    NodeKind,
    TreeAnalysis,
    TreeNode,
)

__all__ = [
    "Defense",
    "DefenseConfiguration",
    "Interval",
    "IntervalSet",
    "NodeKind",
    "TreeAnalysis",
    "TreeNode",
    "analyze_tree",
    "enumerate_configurations",
    "evaluate_tree",
    "rank_configurations",
]


def _validate_configuration_inputs(
    defenses: Sequence[Defense],
    budget: float | None,
) -> None:
    defense_ids = [defense.defense_id for defense in defenses]
    if len(set(defense_ids)) != len(defense_ids):
        raise ValueError("Defense IDs must be unique.")
    if budget is not None and not _is_valid_budget(budget):
        raise ValueError("Budget must be finite and nonnegative.")


def _is_valid_budget(budget: float) -> bool:
    valid_number = isinstance(budget, (int, float))
    return (
        valid_number
        and not isinstance(budget, bool)
        and isfinite(budget)
        and budget >= 0
    )


def _build_configuration(
    root: TreeNode,
    defenses: Sequence[Defense],
    selected: tuple[bool, ...],
    bas_available: Mapping[str, bool] | None,
) -> DefenseConfiguration:
    active_ids = tuple(
        defense.defense_id
        for defense, is_active in zip(defenses, selected)
        if is_active
    )
    deployment_cost = sum(
        defense.deployment_cost
        for defense, is_active in zip(defenses, selected)
        if is_active
    )
    defense_map = {defense.defense_id: defense for defense in defenses}
    result = evaluate_tree(root, defense_map, active_ids, bas_available)
    return DefenseConfiguration(active_ids, deployment_cost, result)


def enumerate_configurations(
    root: TreeNode,
    defenses: Sequence[Defense],
    budget: float | None = None,
    bas_available: Mapping[str, bool] | None = None,
) -> tuple[DefenseConfiguration, ...]:
    """Evaluate each defense subset and exclude choices over budget."""
    defense_list = tuple(defenses)
    _validate_configuration_inputs(defense_list, budget)
    configurations = []
    for selected in product((False, True), repeat=len(defense_list)):
        configuration = _build_configuration(
            root, defense_list, selected, bas_available
        )
        if budget is None or configuration.deployment_cost <= budget:
            configurations.append(configuration)
    return tuple(configurations)


def _configuration_score(
    configuration: DefenseConfiguration,
    criterion: str,
) -> float:
    intervals = configuration.result.intervals
    if not intervals:
        return float("inf")
    bound_index = 0 if criterion == "min_lower" else 1
    return min(
        interval.lower if bound_index == 0 else interval.upper
        for interval in intervals
    )


def rank_configurations(
    configurations: Sequence[DefenseConfiguration],
    criterion: str = "min_lower",
) -> tuple[DefenseConfiguration, ...]:
    """Rank configurations by maximizing their selected residual bound."""
    if criterion not in {"min_lower", "min_upper"}:
        raise ValueError("criterion must be 'min_lower' or 'min_upper'.")
    return tuple(
        sorted(
            configurations,
            key=lambda item: (
                _configuration_score(item, criterion),
                -item.deployment_cost,
                item.active_defenses,
            ),
            reverse=True,
        )
    )


def analyze_tree(
    root: TreeNode,
    defenses: Sequence[Defense],
    budget: float,
    criterion: str = "min_lower",
) -> TreeAnalysis:
    """Evaluate a model tree, rank feasible choices, and trace priority BAS."""
    feasible = enumerate_configurations(root, defenses, budget=budget)
    ranked = rank_configurations(feasible, criterion)
    if not ranked:
        return TreeAnalysis(feasible, ranked)
    defense_map = {defense.defense_id: defense for defense in defenses}
    priority_ids = minimum_attack_path_bas_ids(
        root,
        defense_map,
        ranked[0].active_defenses,
        criterion,
    )
    return TreeAnalysis(feasible, ranked, priority_ids)
