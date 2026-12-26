"""Tree evaluation and minimum attack-path tracing."""

from typing import Iterable, Mapping

from thinker_intervals import IntervalSet
from thinker_model import Defense, NodeKind, TreeNode


class _TreeEvaluator:
    def __init__(
        self,
        root: TreeNode,
        defenses: Mapping[str, Defense] | None,
        active_defenses: Iterable[str],
        bas_available: Mapping[str, bool] | None,
    ):
        self.root = root
        self.defense_map = dict(defenses or {})
        self.active = frozenset(active_defenses)
        self.availability = dict(bas_available or {})
        self.node_ids: set[str] = set()
        self.bas_ids: set[str] = set()
        self._collect_node_ids(root)
        self._validate_inputs()

    def _collect_node_ids(self, node: TreeNode) -> None:
        if node.node_id in self.node_ids:
            raise ValueError(f"Tree node IDs must be unique; repeated ID: {node.node_id}.")
        self.node_ids.add(node.node_id)
        if node.kind is NodeKind.BAS:
            self.bas_ids.add(node.node_id)
        for child in node.children:
            self._collect_node_ids(child)

    def _validate_inputs(self) -> None:
        mismatched = any(
            key != defense.defense_id for key, defense in self.defense_map.items()
        )
        if mismatched:
            raise ValueError("Each defense mapping key must match its defense_id.")
        if set(self.availability) - self.bas_ids:
            raise ValueError("BAS availability contains an unknown or non-BAS node ID.")
        if any(not isinstance(value, bool) for value in self.availability.values()):
            raise ValueError("BAS availability values must be bool.")
        if self.active - self.defense_map.keys():
            raise ValueError("An active defense is missing from the defense mapping.")

    def evaluate(self) -> IntervalSet:
        return self._visit(self.root)

    def _visit(self, node: TreeNode) -> IntervalSet:
        if node.kind is NodeKind.BAS:
            return self._evaluate_basic_step(node)
        child_results = [self._visit(child) for child in node.children]
        if node.kind is NodeKind.OR:
            return self._evaluate_alternatives(child_results)
        if node.kind is NodeKind.AND:
            return self._evaluate_required_children(child_results)
        return self._evaluate_inhibition(node, child_results[0])

    def _evaluate_basic_step(self, node: TreeNode) -> IntervalSet:
        if not self.availability.get(node.node_id, True):
            return IntervalSet.zero()
        if node.attack_cost is None:
            raise ValueError(f"BAS node '{node.node_id}' has no attack cost.")
        return IntervalSet.singleton(node.attack_cost)

    @staticmethod
    def _evaluate_alternatives(results: list[IntervalSet]) -> IntervalSet:
        combined = IntervalSet.zero()
        for result in results:
            combined = combined.alternative(result)
        return combined

    @staticmethod
    def _evaluate_required_children(results: list[IntervalSet]) -> IntervalSet:
        combined = IntervalSet.one()
        for result in results:
            combined = combined.combine(result)
        return combined

    def _evaluate_inhibition(
        self,
        node: TreeNode,
        child_result: IntervalSet,
    ) -> IntervalSet:
        defense = self.defense_map.get(node.defense_id)
        if defense is None:
            raise ValueError(f"No defense parameters found for INH '{node.node_id}'.")
        selected = node.defense_id in self.active and defense.mode == 1
        penalty = IntervalSet.singleton(defense.penalty) if selected else IntervalSet.one()
        return child_result.combine(penalty)


class _MinimumPathTracer:
    def __init__(
        self,
        defenses: Mapping[str, Defense],
        active_defenses: Iterable[str],
        criterion: str,
    ):
        self.defenses = defenses
        self.active = frozenset(active_defenses)
        self.bound_index = 0 if criterion == "min_lower" else 1
        if self.active - defenses.keys():
            raise ValueError("An active defense is missing from the defense mapping.")

    def trace(self, root: TreeNode) -> frozenset[str]:
        return self._visit(root)[1]

    def _visit(self, node: TreeNode) -> tuple[float, frozenset[str]]:
        if node.kind is NodeKind.BAS:
            return self._basic_step_result(node)
        child_results = [self._visit(child) for child in node.children]
        if node.kind is NodeKind.OR:
            return self._minimum_alternative(child_results)
        if node.kind is NodeKind.AND:
            return self._required_path(child_results)
        return self._inhibited_path(node, child_results[0])

    def _basic_step_result(self, node: TreeNode) -> tuple[float, frozenset[str]]:
        if node.attack_cost is None:
            raise ValueError(f"BAS node '{node.node_id}' has no attack cost.")
        bound = (
            node.attack_cost.lower
            if self.bound_index == 0
            else node.attack_cost.upper
        )
        return bound, frozenset((node.node_id,))

    @staticmethod
    def _minimum_alternative(
        results: list[tuple[float, frozenset[str]]],
    ) -> tuple[float, frozenset[str]]:
        minimum = min(cost for cost, _ in results)
        critical_ids = frozenset(
            node_id
            for cost, node_ids in results
            if cost == minimum
            for node_id in node_ids
        )
        return minimum, critical_ids

    @staticmethod
    def _required_path(
        results: list[tuple[float, frozenset[str]]],
    ) -> tuple[float, frozenset[str]]:
        total = sum(cost for cost, _ in results)
        critical_ids = frozenset(
            node_id for _, node_ids in results for node_id in node_ids
        )
        return total, critical_ids

    def _inhibited_path(
        self,
        node: TreeNode,
        child_result: tuple[float, frozenset[str]],
    ) -> tuple[float, frozenset[str]]:
        defense = self.defenses.get(node.defense_id)
        if defense is None:
            raise ValueError(f"No defense parameters found for INH '{node.node_id}'.")
        penalty = self._defense_penalty(node.defense_id, defense)
        child_cost, child_ids = child_result
        return child_cost + penalty, child_ids

    def _defense_penalty(self, defense_id: str, defense: Defense) -> float:
        if defense_id not in self.active or defense.mode != 1:
            return 0.0
        if self.bound_index == 0:
            return defense.penalty.lower
        return defense.penalty.upper


def evaluate_tree(
    root: TreeNode,
    defenses: Mapping[str, Defense] | None = None,
    active_defenses: Iterable[str] = (),
    bas_available: Mapping[str, bool] | None = None,
) -> IntervalSet:
    """Evaluate BAS, OR, AND, and INH nodes from leaves to root."""
    evaluator = _TreeEvaluator(root, defenses, active_defenses, bas_available)
    return evaluator.evaluate()


def minimum_attack_path_bas_ids(
    root: TreeNode,
    defenses: Mapping[str, Defense],
    active_defenses: Iterable[str],
    criterion: str,
) -> frozenset[str]:
    """Return BAS IDs on all cheapest paths for the selected bound."""
    tracer = _MinimumPathTracer(defenses, active_defenses, criterion)
    return tracer.trace(root)
