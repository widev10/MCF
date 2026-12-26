"""XML loading and source-tree presentation for the ADTool importer."""

from pathlib import Path
from typing import List, Optional, Tuple
import xml.etree.ElementTree as ET


class ADTNode:
    """One source-tree node and its user-provided model inputs."""

    def __init__(
        self,
        label: str,
        refinement: str,
        comment: str = "",
        switch_role: bool = False,
        role: str = "Attacker",
        interval: Optional[Tuple[float, float]] = None,
        children: Optional[List["ADTNode"]] = None,
        deployment_cost: Optional[float] = None,
    ):
        self.label = label
        self.refinement = refinement
        self.comment = comment
        self.switch_role = switch_role
        self.role = role
        self.interval = interval
        self.children = list(children) if children is not None else []
        self.deployment_cost = deployment_cost


def _required_label(element: ET.Element) -> str:
    label = (element.findtext("label") or "").strip()
    if not label:
        raise ValueError("Setiap node harus memiliki elemen <label>.")
    return label


def _read_refinement(element: ET.Element, label: str) -> str:
    refinement = element.get("refinement", "").strip().casefold()
    if refinement not in {"conjunctive", "disjunctive"}:
        raise ValueError(
            f"Refinement node '{label}' harus conjunctive atau disjunctive."
        )
    return refinement


def _read_role_switch(element: ET.Element, label: str) -> bool:
    switch_value = element.get("switchRole", "no").strip().casefold()
    if switch_value not in {"yes", "no"}:
        raise ValueError(f"switchRole node '{label}' harus yes atau no.")
    return switch_value == "yes"


def _child_role(parent_role: str, switch_role: bool) -> str:
    if not switch_role:
        return parent_role
    return "Defender" if parent_role == "Attacker" else "Attacker"


def parse_node(element: ET.Element, parent_role: str = "Attacker") -> ADTNode:
    """Convert an XML node and its descendants to source-tree nodes."""
    label = _required_label(element)
    refinement = _read_refinement(element, label)
    switch_role = _read_role_switch(element, label)
    role = _child_role(parent_role, switch_role)
    children = [parse_node(child, role) for child in element.findall("node")]
    return ADTNode(
        label=label,
        refinement=refinement,
        comment=(element.findtext("comment") or "").strip(),
        switch_role=switch_role,
        role=role,
        children=children,
    )


def load_adt_xml(path: Path) -> ADTNode:
    """Load and validate the single-root ADTool XML format."""
    if path.suffix.casefold() != ".xml":
        raise ValueError("File input harus menggunakan ekstensi .xml.")
    document = ET.parse(path).getroot()
    if document.tag != "adtree":
        raise ValueError("Elemen root XML harus <adtree>.")
    roots = document.findall("node")
    if len(roots) != 1:
        raise ValueError("<adtree> harus memiliki tepat satu node root.")
    return parse_node(roots[0])


def _append_tree_lines(
    node: ADTNode,
    prefix: str,
    is_last: bool,
    lines: list[str],
) -> None:
    marker = "└── " if is_last else "├── "
    label = f"[{node.role}; {node.refinement}] {node.label}"
    if node.switch_role:
        label += " [switchRole]"
    if node.interval is not None:
        lower, upper = node.interval
        upper_text = "∞" if upper == float("inf") else f"{upper:g}"
        beta = "β_A" if node.role == "Attacker" else "β_D"
        label += f" ({beta}=[{lower:g}, {upper_text}])"
    if node.deployment_cost is not None:
        label += f" (κ_D={node.deployment_cost:g})"
    lines.append(prefix + marker + label)
    child_prefix = prefix + ("    " if is_last else "│   ")
    for index, child in enumerate(node.children):
        _append_tree_lines(
            child,
            child_prefix,
            index == len(node.children) - 1,
            lines,
        )


def format_tree(root: ADTNode) -> str:
    """Render the imported tree and its entered values."""
    lines: list[str] = []
    _append_tree_lines(root, "", True, lines)
    return "\n".join(lines)


def _open_file_dialog(tk, file_dialog) -> Optional[str]:
    root = tk.Tk()
    try:
        root.withdraw()
        return file_dialog.askopenfilename(
            title="Pilih file Attack-Defense Tree",
            filetypes=[("File XML", "*.xml"), ("Semua file", "*.*")],
        )
    finally:
        root.destroy()


def choose_xml_file() -> Optional[Path]:
    """Open a native file picker or return None when unavailable/cancelled."""
    try:
        import tkinter as tk
        from tkinter import filedialog
    except ImportError:
        print("Pemilih file GUI tidak tersedia; silakan masukkan path secara manual.")
        return None
    try:
        selected = _open_file_dialog(tk, filedialog)
    except tk.TclError as error:
        print(f"Pemilih file GUI tidak dapat dibuka ({error}); silakan masukkan path secara manual.")
        return None
    return Path(selected) if selected else None


def normalize_xml_path(path: Path) -> Path:
    """Add a missing XML suffix and verify that the file exists."""
    if path.suffix == "":
        path = path.with_suffix(".xml")
    elif path.suffix.casefold() != ".xml":
        raise ValueError("File input harus menggunakan ekstensi .xml.")
    if not path.is_file():
        raise FileNotFoundError(f"File tidak ditemukan: {path}")
    return path


def _read_manual_xml_path() -> Path:
    print("Masukkan path file XML secara manual (contoh: /folder/BankAccount.xml).")
    while True:
        entered_path = input("Masukkan lokasi file ADT (.xml): ").strip()
        if not entered_path:
            print("Lokasi file tidak boleh kosong.")
            continue
        try:
            return normalize_xml_path(Path(entered_path).expanduser())
        except (OSError, ValueError) as error:
            print(error)


def input_xml_path() -> Path:
    """Get an existing XML path from the picker or terminal."""
    selected = choose_xml_file()
    if selected is not None:
        try:
            return normalize_xml_path(selected)
        except (OSError, ValueError) as error:
            print(error)
    return _read_manual_xml_path()
