import unittest
import xml.etree.ElementTree as ET
from unittest.mock import patch

from absorb import collect_analysis_inputs, parse_node
from compiler import analyze_imported_tree, input_requirements
from thinker import (
    Defense,
    Interval,
    IntervalSet,
    NodeKind,
    TreeNode,
    enumerate_configurations,
    evaluate_tree,
    rank_configurations,
)


class IntervalSetTests(unittest.TestCase):
    def test_minimize_removes_dominated_and_duplicate_intervals(self):
        intervals = IntervalSet(
            [
                (2, 5),
                (1, 6),
                (1, 6),
                (3, 8),
            ]
        )

        self.assertEqual(intervals.intervals, (Interval(1, 6), Interval(2, 5)))

    def test_alternative_and_pairwise_combination(self):
        first = IntervalSet([(1, 2), (3, 4)])
        second = IntervalSet([(5, 6)])

        self.assertEqual(
            first.alternative(second).intervals,
            (Interval(1, 2),),
        )
        self.assertEqual(
            first.combine(second).intervals,
            (Interval(6, 8),),
        )

    def test_zero_one_identities_and_infinite_upper_bound(self):
        costs = IntervalSet([(2, float("inf"))])

        self.assertEqual(costs.alternative(IntervalSet.zero()), costs)
        self.assertEqual(costs.combine(IntervalSet.one()), costs)
        self.assertEqual(costs.combine(IntervalSet.zero()), IntervalSet.zero())

    def test_scalar_multiplication_and_invalid_intervals(self):
        costs = IntervalSet([(1, float("inf"))]).scalar_multiply(2)
        self.assertEqual(costs.intervals, (Interval(2, float("inf")),))
        with self.assertRaises(ValueError):
            IntervalSet([(3, 2)])
        with self.assertRaises(ValueError):
            costs.scalar_multiply(0)


class TreeEvaluationTests(unittest.TestCase):
    def test_and_or_and_inhibition_evaluation(self):
        root = TreeNode(
            "goal",
            NodeKind.OR,
            children=(
                TreeNode(
                    "required",
                    NodeKind.AND,
                    children=(
                        TreeNode("a", NodeKind.BAS, attack_cost=Interval(1, 2)),
                        TreeNode(
                            "inhibited",
                            NodeKind.INH,
                            children=(
                                TreeNode("b", NodeKind.BAS, attack_cost=Interval(3, 4)),
                            ),
                            defense_id="d",
                        ),
                    ),
                ),
                TreeNode("c", NodeKind.BAS, attack_cost=Interval(9, 10)),
            ),
        )
        defense = Defense("d", Interval(5, 7), deployment_cost=2, mode=1)

        self.assertEqual(
            evaluate_tree(root, {"d": defense}).intervals,
            (Interval(4, 6),),
        )
        self.assertEqual(
            evaluate_tree(root, {"d": defense}, {"d"}).intervals,
            (Interval(9, 10),),
        )

    def test_mu_zero_is_identity_but_deployment_cost_is_charged(self):
        root = TreeNode(
            "inh",
            NodeKind.INH,
            children=(TreeNode("attack", NodeKind.BAS, attack_cost=Interval(2, 3)),),
            defense_id="d",
        )
        defense = Defense("d", Interval(10, 20), deployment_cost=4, mode=0)

        configs = enumerate_configurations(root, [defense])

        self.assertEqual(configs[0].result.intervals, (Interval(2, 3),))
        self.assertEqual(configs[1].result.intervals, (Interval(2, 3),))
        self.assertEqual(configs[1].deployment_cost, 4)

    def test_unavailable_bas_blocks_and_missing_defense_is_reported(self):
        bas = TreeNode("attack", NodeKind.BAS, attack_cost=Interval(1, 2))
        self.assertEqual(
            evaluate_tree(bas, bas_available={"attack": False}),
            IntervalSet.zero(),
        )

        inh = TreeNode(
            "inh",
            NodeKind.INH,
            children=(bas,),
            defense_id="missing",
        )
        with self.assertRaisesRegex(ValueError, "No defense parameters"):
            evaluate_tree(inh)

    def test_enumeration_filters_budget_and_ranks_best_result(self):
        root = TreeNode(
            "inh",
            NodeKind.INH,
            children=(TreeNode("attack", NodeKind.BAS, attack_cost=Interval(1, 2)),),
            defense_id="d",
        )
        defense = Defense("d", Interval(5, 7), deployment_cost=2)

        configurations = enumerate_configurations(root, [defense], budget=2)
        ranked = rank_configurations(configurations, criterion="min_lower")

        self.assertEqual(len(configurations), 2)
        self.assertEqual(ranked[0].active_defenses, ("d",))
        self.assertEqual(ranked[0].result.intervals, (Interval(6, 9),))
        self.assertEqual(len(enumerate_configurations(root, [defense], budget=1)), 1)


class ImportedTreeIntegrationTests(unittest.TestCase):
    def test_priority_nodes_trace_the_cheapest_attack_path(self):
        root = parse_node(
            ET.fromstring(
                """
                <node refinement="disjunctive">
                  <label>Goal</label>
                  <node refinement="disjunctive">
                    <label>Route A</label>
                  </node>
                  <node refinement="disjunctive">
                    <label>Route B</label>
                  </node>
                </node>
                """
            )
        )
        root.children[0].interval = (1, 5)
        root.children[1].interval = (2, 3)

        analysis = analyze_imported_tree(root, budget=0)

        self.assertEqual(
            [(node.node_id, node.label) for node in analysis.priority_attack_nodes],
            [("node-0", "Route A")],
        )

    def test_attacker_with_only_defender_child_is_a_basic_step(self):
        root = parse_node(
            ET.fromstring(
                """
                <node refinement="disjunctive">
                  <label>Goal</label>
                  <node refinement="conjunctive">
                    <label>Find Note</label>
                    <node refinement="disjunctive" switchRole="yes">
                      <label>Memorize</label>
                    </node>
                  </node>
                </node>
                """
            )
        )
        requirements = input_requirements(root)

        self.assertEqual(
            [(item.label, item.role, item.is_defense) for item in requirements],
            [
                ("Find Note", "Attacker", False),
                ("Memorize", "Defender", True),
            ],
        )

    def test_absorb_inputs_flow_into_inh_evaluation_and_budget_ranking(self):
        root = parse_node(
            ET.fromstring(
                """
                <node refinement="conjunctive">
                  <label>Goal</label>
                  <node refinement="disjunctive">
                    <label>Attack action</label>
                  </node>
                  <node refinement="disjunctive" switchRole="yes">
                    <label>Protection</label>
                    <node refinement="disjunctive">
                      <label>Defense option</label>
                    </node>
                    <node refinement="conjunctive" switchRole="yes">
                      <label>Counter attack</label>
                      <node refinement="disjunctive">
                        <label>Malware step</label>
                      </node>
                    </node>
                  </node>
                </node>
                """
            )
        )
        requirements = input_requirements(root)
        self.assertEqual(
            [(item.label, item.role, item.is_defense) for item in requirements],
            [
                ("Attack action", "Attacker", False),
                ("Defense option", "Defender", True),
                ("Malware step", "Attacker", False),
            ],
        )

        with patch(
            "builtins.input",
            side_effect=["1", "2", "3", "4", "1", "5", "6"],
        ):
            collect_analysis_inputs(root)

        analysis = analyze_imported_tree(root, budget=1)

        self.assertEqual(len(analysis.feasible), 2)
        self.assertEqual(analysis.ranked[0].active_defenses, ("node-1.0",))
        self.assertEqual(analysis.ranked[0].result.intervals, (Interval(9, 12),))
        self.assertEqual(analysis.ranked[1].result.intervals, (Interval(6, 8),))
        self.assertEqual(
            [node.label for node in analysis.priority_attack_nodes],
            ["Attack action", "Malware step"],
        )
        self.assertEqual(
            len(analyze_imported_tree(root, budget=0).feasible),
            1,
        )


if __name__ == "__main__":
    unittest.main()
