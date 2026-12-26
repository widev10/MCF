"""Import an ADTool tree, collect inputs, and pass the reconstructed tree on."""

import argparse
from pathlib import Path
from typing import List, Optional
import xml.etree.ElementTree as ET

from mylab.SCP.MCF.Absorb.absorb_inputs import (
    collect_analysis_inputs,
    collect_leaf_intervals,
    read_budget,
    read_deployment_cost,
    read_interval,
    read_nonnegative_cost,
)
from mylab.SCP.MCF.Absorb.absorb_xml import (
    ADTNode,
    choose_xml_file,
    format_tree,
    input_xml_path,
    load_adt_xml,
    normalize_xml_path,
    parse_node,
)
from mylab.SCP.MCF.Compiler.compiler import run_analysis

__all__ = [
    "ADTNode",
    "choose_xml_file",
    "collect_analysis_inputs",
    "collect_leaf_intervals",
    "format_tree",
    "input_xml_path",
    "load_adt_xml",
    "main",
    "normalize_xml_path",
    "parse_node",
    "read_budget",
    "read_deployment_cost",
    "read_interval",
    "read_nonnegative_cost",
]


def _create_argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Muat Attack-Defense Tree dari file XML ADTool."
    )
    parser.add_argument(
        "xml_file",
        nargs="?",
        help="Path file XML (jika tidak diberikan, pemilih file akan dibuka).",
    )
    return parser


def _load_argument_tree(
    parser: argparse.ArgumentParser,
    xml_argument: str,
) -> tuple[Path, ADTNode]:
    try:
        path = normalize_xml_path(Path(xml_argument).expanduser())
    except (OSError, ValueError) as error:
        parser.error(str(error))
    try:
        return path, load_adt_xml(path)
    except (OSError, ET.ParseError, ValueError) as error:
        parser.error(f"Gagal membaca ADT XML: {error}")


def _load_interactive_tree() -> tuple[Path, ADTNode]:
    while True:
        path = input_xml_path()
        try:
            return path, load_adt_xml(path)
        except (OSError, ET.ParseError, ValueError) as error:
            print(f"Gagal membaca ADT XML: {error}")


def _load_tree(
    parser: argparse.ArgumentParser,
    xml_argument: Optional[str],
) -> tuple[Path, ADTNode]:
    if xml_argument:
        return _load_argument_tree(parser, xml_argument)
    return _load_interactive_tree()


def _collect_user_inputs(
    parser: argparse.ArgumentParser,
    root: ADTNode,
) -> float:
    try:
        collect_analysis_inputs(root)
        return read_budget()
    except ValueError as error:
        parser.error(f"Input model tidak valid: {error}")


def _run_compiler(
    parser: argparse.ArgumentParser,
    root: ADTNode,
    budget: float,
) -> None:
    try:
        run_analysis(root, budget)
    except ValueError as error:
        parser.error(f"Gagal mengevaluasi tree: {error}")


def main(argv: Optional[List[str]] = None) -> None:
    """Import a source tree, collect its inputs, then invoke the compiler."""
    parser = _create_argument_parser()
    args = parser.parse_args(argv)
    path, root = _load_tree(parser, args.xml_file)
    print(f"\nTree berhasil dimuat: {path}")
    print(
        "Batas atas β_A dapat 'inf'; batas atas β_D harus finite. "
        "Opsi pertahanan independen dan memakai μ=1."
    )
    budget = _collect_user_inputs(parser, root)
    print(format_tree(root))
    _run_compiler(parser, root, budget)


if __name__ == "__main__":
    main()
