"""Evaluator node and defense model types."""

from enum import Enum
from math import isfinite
from typing import Iterable, Sequence

from thinker_intervals import Interval, IntervalSet


class NodeKind(str, Enum):
    """Kinds of nodes used by the evaluator."""

    BAS = "BAS"
    OR = "OR"
    AND = "AND"
    INH = "INH"


def _normalize_node_kind(kind: NodeKind | str) -> NodeKind:
    try:
        return kind if isinstance(kind, NodeKind) else NodeKind(kind.upper())
    except (AttributeError, ValueError) as error:
        raise ValueError(f"Unsupported node kind: {kind!r}.") from error


def _validate_node_shape(
    kind: NodeKind,
    children: tuple["TreeNode", ...],
    attack_cost: Interval | None,
    defense_id: str | None,
) -> None:
    if kind is NodeKind.BAS:
        if children or attack_cost is None or defense_id is not None:
            raise ValueError("A BAS needs an attack cost and no children or defense ID.")
    elif kind is NodeKind.INH:
        if len(children) != 1 or not defense_id or attack_cost is not None:
            raise ValueError("An INH needs one child and a defense ID.")
    elif not children or attack_cost is not None or defense_id is not None:
        raise ValueError(f"An {kind.value} node needs children and no BAS/INH data.")


class TreeNode:
    """A node in the evaluator tree."""

    def __init__(
        self,
        node_id: str,
        kind: NodeKind,
        children: Sequence["TreeNode"] = (),
        attack_cost: Interval | None = None,
        defense_id: str | None = None,
    ):
        if not node_id.strip():
            raise ValueError("Every tree node must have a nonempty ID.")
        normalized_kind = _normalize_node_kind(kind)
        normalized_children = tuple(children)
        _validate_node_shape(
            normalized_kind, normalized_children, attack_cost, defense_id
        )
        if normalized_kind is NodeKind.BAS and not isinstance(attack_cost, Interval):
            attack_cost = Interval(*attack_cost)
        self.node_id = node_id
        self.kind = normalized_kind
        self.children = normalized_children
        self.attack_cost = attack_cost
        self.defense_id = defense_id


def _validate_deployment_cost(deployment_cost: float) -> float:
    valid_number = isinstance(deployment_cost, (int, float))
    if (
        not valid_number
        or isinstance(deployment_cost, bool)
        or not isfinite(deployment_cost)
        or deployment_cost < 0
    ):
        raise ValueError("Defense deployment cost must be finite and nonnegative.")
    return float(deployment_cost)


def _validate_defense_mode(mode: int) -> None:
    if not isinstance(mode, int) or isinstance(mode, bool) or mode not in (0, 1):
        raise ValueError("Defense mode μ must be 0 or 1.")


class Defense:
    """An inhibition penalty and its deployment cost."""

    def __init__(
        self,
        defense_id: str,
        penalty: Interval,
        deployment_cost: float,
        mode: int = 1,
    ):
        if not defense_id.strip():
            raise ValueError("Every defense must have a nonempty ID.")
        self.defense_id = defense_id
        self.penalty = penalty if isinstance(penalty, Interval) else Interval(*penalty)
        self.deployment_cost = _validate_deployment_cost(deployment_cost)
        _validate_defense_mode(mode)
        self.mode = mode


class DefenseConfiguration:
    """One active defense selection and its evaluation result."""

    def __init__(
        self,
        active_defenses: Iterable[str],
        deployment_cost: float,
        result: IntervalSet,
    ):
        self.active_defenses = tuple(active_defenses)
        self.deployment_cost = deployment_cost
        self.result = result


class TreeAnalysis:
    """Feasible and ranked evaluator results with critical BAS identifiers."""

    def __init__(
        self,
        feasible: Iterable[DefenseConfiguration],
        ranked: Iterable[DefenseConfiguration],
        priority_bas_ids: Iterable[str] = (),
    ):
        self.feasible = tuple(feasible)
        self.ranked = tuple(ranked)
        self.priority_bas_ids = tuple(priority_bas_ids)
