import io
import unittest
import xml.etree.ElementTree as ET
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from absorb import (
    collect_leaf_intervals,
    format_tree,
    input_xml_path,
    main,
    normalize_xml_path,
    parse_node,
)


class ADTIntervalTests(unittest.TestCase):
    def test_main_reports_priority_node_and_best_feasible_configuration(self):
        xml = """
        <adtree>
          <node refinement="disjunctive">
            <label>Goal</label>
            <node refinement="disjunctive"><label>Route A</label></node>
            <node refinement="disjunctive"><label>Route B</label></node>
          </node>
        </adtree>
        """
        with TemporaryDirectory() as directory:
            xml_path = Path(directory) / "tree.xml"
            xml_path.write_text(xml, encoding="utf-8")
            output = io.StringIO()
            with (
                patch("builtins.input", side_effect=["1", "2", "2", "3", "0"]),
                redirect_stdout(output),
            ):
                main([str(xml_path)])

        report = output.getvalue()
        self.assertIn("Node serangan prioritas pada jalur residual", report)
        self.assertIn("- Route A (node-0)", report)
        self.assertIn("Konfigurasi pertahanan terbaik yang memenuhi budget", report)
        self.assertIn("κ_D=0 dari B=0 (sisa=0)", report)
        self.assertIn("S_δ={[1, 2]}", report)

    def test_parse_node_inherits_and_switches_roles(self):
        element = ET.fromstring(
            """
            <node refinement="disjunctive">
              <label>Goal</label>
              <node refinement="conjunctive" switchRole="yes">
                <label>Defense</label>
                <node refinement="disjunctive">
                  <label>Defense option</label>
                  <node refinement="disjunctive" switchRole="yes">
                    <label>Counter attack</label>
                  </node>
                </node>
              </node>
            </node>
            """
        )

        root = parse_node(element)

        self.assertEqual(root.role, "Attacker")
        self.assertEqual(root.children[0].role, "Defender")
        self.assertEqual(root.children[0].children[0].role, "Defender")
        self.assertEqual(root.children[0].children[0].children[0].role, "Attacker")

    def test_collect_leaf_intervals_uses_role_specific_beta(self):
        root = parse_node(
            ET.fromstring(
                """
                <node refinement="conjunctive">
                  <label>Goal</label>
                  <node refinement="disjunctive">
                    <label>Attack action</label>
                  </node>
                  <node refinement="disjunctive" switchRole="yes">
                    <label>Defense action</label>
                  </node>
                </node>
                """
            )
        )

        with patch("builtins.input", side_effect=["2", "inf", "1", "3"]):
            collect_leaf_intervals(root)

        self.assertEqual(root.children[0].interval, (2.0, float("inf")))
        self.assertEqual(root.children[1].interval, (1.0, 3.0))
        self.assertIn("β_A=[2, ∞]", format_tree(root))
        self.assertIn("β_D=[1, 3]", format_tree(root))

    def test_defender_interval_rejects_infinite_upper_bound(self):
        with patch("builtins.input", side_effect=["1", "inf", "2"]):
            defender = parse_node(
                ET.fromstring(
                    """
                    <node refinement="disjunctive" switchRole="yes">
                      <label>Defense action</label>
                    </node>
                    """
                )
            )
            collect_leaf_intervals(defender)

        self.assertEqual(defender.interval, (1.0, 2.0))

    def test_input_xml_path_uses_selected_file(self):
        selected_file = Path(__file__).with_name("selected.xml")
        with (
            patch("absorb_xml.choose_xml_file", return_value=selected_file),
            patch("builtins.input") as manual_input,
            patch("pathlib.Path.is_file", return_value=True),
        ):
            result = input_xml_path()

        self.assertEqual(result, selected_file)
        manual_input.assert_not_called()

    def test_normalize_xml_path_adds_extension_and_rejects_missing_file(self):
        with patch("pathlib.Path.is_file", return_value=True):
            self.assertEqual(
                normalize_xml_path(Path("/tmp/BankAccount")),
                Path("/tmp/BankAccount.xml"),
            )

        with patch("pathlib.Path.is_file", return_value=False):
            with self.assertRaises(FileNotFoundError):
                normalize_xml_path(Path("/tmp/missing.xml"))


if __name__ == "__main__":
    unittest.main()
