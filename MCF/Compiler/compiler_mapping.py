"""Translate normalized source trees into thinker evaluator models."""

from typing import Iterable, Mapping, Protocol, Sequence

from thinker_intervals import Interval
from thinker_model import Defense, NodeKind, TreeNode


class SourceNode(Protocol):
    """Minimum node structure required by the source-tree compiler."""

    label: str
    refinement: str
    role: str
    interval: tuple[float, float] | None
    deployment_cost: float | None
    children: Sequence["SourceNode"]


class CompiledTree:
    """Evaluator tree plus labels needed to report source nodes."""

    def __init__(
        self,
        root: TreeNode,
        defenses: Iterable[Defense],
        defense_labels: Mapping[str, str],
        attack_bas_labels: Mapping[str, str],
    ):
        self.root = root
        self.defenses = tuple(defenses)
        self.defense_labels = defense_labels
        self.attack_bas_labels = attack_bas_labels


def source_role(node: SourceNode) -> str:
    normalized_role = node.role.casefold()
    if normalized_role not in {"attacker", "defender"}:
        raise ValueError(f"Unsupported node role at '{node.label}': {node.role}.")
    return normalized_role


def _node_id(path: tuple[int, ...]) -> str:
    return "node-root" if not path else "node-" + ".".join(map(str, path))


class _TreeCompiler:
    def __init__(self) -> None:
        self.defenses: list[Defense] = []
        self.defense_labels: dict[str, str] = {}
        self.attack_bas_labels: dict[str, str] = {}

    def compile(self, source_root: SourceNode) -> CompiledTree:
        if source_role(source_root) != "attacker":
            raise ValueError("The imported tree root must have the Attacker role.")
        evaluator_root = self._build_attacker(source_root, ())
        return CompiledTree(
            evaluator_root,
            self.defenses,
            self.defense_labels,
            self.attack_bas_labels,
        )

    def _build_attacker(self, node: SourceNode, path: tuple[int, ...]) -> TreeNode:
        if source_role(node) != "attacker":
            raise ValueError(f"Expected an Attacker node at '{node.label}'.")
        attack_children, attached_defenses = self._collect_attacker_children(
            node, path
        )
        if attack_children:
            compiled = self._build_gate(node, path, attack_children)
        else:
            compiled = self._build_basic_step(node, path)
        return self._attach_defenses(compiled, attached_defenses)

    def _collect_attacker_children(
        self,
        node: SourceNode,
        path: tuple[int, ...],
    ) -> tuple[list[tuple[SourceNode, tuple[int, ...]]], list[Defense]]:
        attack_children: list[tuple[SourceNode, tuple[int, ...]]] = []
        attached_defenses: list[Defense] = []
        for index, child in enumerate(node.children):
            child_path = path + (index,)
            if source_role(child) == "attacker":
                attack_children.append((child, child_path))
            else:
                self._collect_defender_branch(
                    child, child_path, attack_children, attached_defenses
                )
        return attack_children, attached_defenses

    def _collect_defender_branch(
        self,
        node: SourceNode,
        path: tuple[int, ...],
        attack_children: list[tuple[SourceNode, tuple[int, ...]]],
        attached_defenses: list[Defense],
    ) -> None:
        has_defender_children = any(
            source_role(child) == "defender" for child in node.children
        )
        if not has_defender_children:
            attached_defenses.append(self._make_defense(node, path))
        for index, child in enumerate(node.children):
            child_path = path + (index,)
            if source_role(child) == "attacker":
                attack_children.append((child, child_path))
            else:
                self._collect_defender_branch(
                    child, child_path, attack_children, attached_defenses
                )

    def _make_defense(self, node: SourceNode, path: tuple[int, ...]) -> Defense:
        if node.interval is None or node.deployment_cost is None:
            raise ValueError(
                f"Defense option '{node.label}' needs β_D and deployment cost κ_D."
            )
        defense_id = _node_id(path)
        defense = Defense(
            defense_id,
            Interval(*node.interval),
            node.deployment_cost,
            mode=1,
        )
        self.defenses.append(defense)
        self.defense_labels[defense_id] = node.label
        return defense

    def _build_gate(
        self,
        node: SourceNode,
        path: tuple[int, ...],
        attack_children: list[tuple[SourceNode, tuple[int, ...]]],
    ) -> TreeNode:
        if node.interval is not None:
            raise ValueError(
                f"Internal Attacker node '{node.label}' must not have β_A."
            )
        refinement = node.refinement.casefold()
        gate_kinds = {
            "conjunctive": NodeKind.AND,
            "disjunctive": NodeKind.OR,
        }
        kind = gate_kinds.get(refinement)
        if kind is None:
            raise ValueError(
                f"Unsupported refinement at '{node.label}': {node.refinement}."
            )
        children = tuple(
            self._build_attacker(child, child_path)
            for child, child_path in attack_children
        )
        return TreeNode(_node_id(path), kind, children)

    def _build_basic_step(self, node: SourceNode, path: tuple[int, ...]) -> TreeNode:
        if node.interval is None:
            raise ValueError(f"Attack basic step '{node.label}' is missing β_A.")
        attack_id = _node_id(path)
        self.attack_bas_labels[attack_id] = node.label
        return TreeNode(
            attack_id,
            NodeKind.BAS,
            attack_cost=Interval(*node.interval),
        )

    @staticmethod
    def _attach_defenses(
        compiled_node: TreeNode,
        defenses: Sequence[Defense],
    ) -> TreeNode:
        for defense in defenses:
            compiled_node = TreeNode(
                f"inh-{defense.defense_id}",
                NodeKind.INH,
                (compiled_node,),
                defense_id=defense.defense_id,
            )
        return compiled_node


def compile_tree(source_root: SourceNode) -> CompiledTree:
    """Compile one normalized source tree for thinker.py."""
    return _TreeCompiler().compile(source_root)
