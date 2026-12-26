"""User prompts and input validation for imported source trees."""

from math import isfinite
from typing import Tuple

from compiler import input_requirements
from absorb_xml import ADTNode


def _read_lower_bound(label: str, beta: str) -> float:
    while True:
        try:
            lower = float(input(f"Batas bawah {beta} ({label}): ").strip())
        except ValueError:
            print("Masukkan angka valid yang tidak negatif.")
            continue
        if not isfinite(lower) or lower < 0:
            print("Batas bawah harus berupa angka terbatas dan tidak negatif.")
            continue
        return lower


def _read_upper_bound(label: str, beta: str, lower: float, role: str) -> float:
    allows_infinity = role == "Attacker"
    prompt = f"Batas atas {beta} ({label})"
    prompt += ", angka atau 'inf': " if allows_infinity else ": "
    while True:
        upper_text = input(prompt).strip()
        if allows_infinity and upper_text.casefold() == "inf":
            return float("inf")
        try:
            upper = float(upper_text)
        except ValueError:
            print("Masukkan angka valid yang tidak negatif.")
            continue
        if not isfinite(upper) or upper < lower:
            print(f"Batas atas harus terbatas dan >= batas bawah ({lower}).")
            continue
        return upper


def read_interval(label: str, role: str) -> Tuple[float, float]:
    """Prompt for one valid nonnegative attack or defense interval."""
    beta = "β_A" if role == "Attacker" else "β_D"
    lower = _read_lower_bound(label, beta)
    upper = _read_upper_bound(label, beta, lower, role)
    return lower, upper


def _collect_leaf_intervals(node: ADTNode) -> None:
    if not node.children:
        node.interval = read_interval(node.label, node.role)
        return
    for child in node.children:
        _collect_leaf_intervals(child)


def collect_leaf_intervals(root: ADTNode) -> None:
    """Collect an interval for every XML leaf."""
    _collect_leaf_intervals(root)


def _node_at_path(root: ADTNode, path: tuple[int, ...]) -> ADTNode:
    node = root
    for child_index in path:
        node = node.children[child_index]
    return node


def collect_analysis_inputs(root: ADTNode) -> None:
    """Collect the intervals and deployment costs required by the compiler."""
    requirements = input_requirements(root)
    if not requirements:
        raise ValueError("Tree tidak memiliki langkah serangan atau opsi pertahanan.")
    print("Masukkan interval untuk langkah dasar serangan dan opsi pertahanan.")
    for requirement in requirements:
        node = _node_at_path(root, requirement.path)
        node.interval = read_interval(node.label, requirement.role)
        if requirement.is_defense:
            node.deployment_cost = read_deployment_cost(node.label)


def read_nonnegative_cost(prompt: str) -> float:
    """Prompt until the user enters a finite, nonnegative cost."""
    while True:
        try:
            value = float(input(prompt).strip())
        except ValueError:
            print("Masukkan angka valid yang tidak negatif.")
            continue
        if not isfinite(value) or value < 0:
            print("Nilai harus finite dan tidak negatif.")
            continue
        return value


def read_deployment_cost(label: str) -> float:
    """Read one defense deployment cost κ_D."""
    return read_nonnegative_cost(f"Biaya implementasi κ_D ({label}): ")


def read_budget() -> float:
    """Read the defense budget B."""
    return read_nonnegative_cost("Masukkan total budget pertahanan B: ")
