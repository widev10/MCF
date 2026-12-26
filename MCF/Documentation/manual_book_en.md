# MCF User Manual

## 1. Purpose

This manual explains how to run MCF to import an ADTool Attack-Defense Tree,
enter interval and cost values, and read the evaluation results. It explains
the role of each layer:

- `absorb.py` is the CLI entry point; `absorb_xml.py` parses the source file
  and `absorb_inputs.py` collects user values.
- `compiler.py` is the bridge API; `compiler_mapping.py` translates source
  nodes to evaluator nodes.
- `thinker.py` keeps the public evaluator API. Its implementation is split
  across interval, model, and engine modules.

The program uses the Python standard library and regular Python classes.
Intervals and analysis results exist only while the program is running; MCF
does not yet save scenarios or reports to files.

## 2. Workflow overview

```text
ADTool XML file
      |
      v
absorb.py: select file, validate structure, read node roles
      |
      v
compiler.py: determine which nodes need input
      |
      v
User enters β_A, β_D, κ_D, and budget B
      |
      v
absorb.py: display the reconstructed source tree
      |
      v
compiler.py: translate the source tree into the evaluator model
      |
      v
thinker.py: evaluate S_δ, filter by budget, and rank results
      |
      v
compiler.py: display configurations, costs, priorities, and S_δ
```

`absorb.py` passes the same in-memory source tree to `compiler.py`, which
passes the evaluator model to `thinker.py`. No intermediate file is created.
An importer for another file format can replace the absorb modules as long as
it produces the same source-tree structure. Interval algebra lives in
`thinker_intervals.py`, tree evaluation in `thinker_engine.py`, and
configuration ranking in `thinker.py`.

## 3. Terms and input values

| Symbol | Meaning in the program |
|---|---|
| β_A | Cost interval for one attack basic step (Attack BAS). |
| β_D | Attack-cost penalty interval added when a defense is active. |
| κ_D | Implementation/deployment cost of one defense option. |
| B | Total available defense budget. |
| δ | One selection of active defense options. |
| S_δ | Set of residual attack-cost intervals after evaluating the tree for δ. |

Intervals use the format `[lower bound, upper bound]`. For example, `[2, 5]`
represents a cost between 2 and 5. `S_δ` is not the defense budget: `S_δ` is
the calculated attack cost, while budget feasibility is checked by summing
κ_D.

Input rules:

- All cost values must be nonnegative.
- An interval's lower bound must be finite.
- An attacker upper bound may be a number or `inf`.
- A defender upper bound must be finite and at least as large as its lower
  bound.
- κ_D and B must be finite.

## 4. XML file requirements

The imported file must be an ADTool XML file with:

1. An outer `<adtree>` element.
2. Exactly one top-level `<node>`.
3. A `<label>` element in every node.
4. A `refinement="conjunctive"` or `refinement="disjunctive"` attribute on
   every node.
5. If `switchRole` is used, its value must be `yes` or `no`.

The root role starts as `Attacker`. Roles are inherited by child nodes.
`switchRole="yes"` toggles the role on that node and its descendants; a later
role switch toggles it again. Attribute values are case-insensitive.

### How refinements are used

- `conjunctive` refinement on an internal Attacker node becomes an **AND**
  gate: all attack children are required.
- `disjunctive` refinement on an internal Attacker node becomes an **OR**
  gate: one attack path can be chosen.
- Defender-node refinements do not constrain option combinations. In the
  current model, defense options are treated as independent.

The mapping from Defender nodes to the evaluator is a simplified MCF
convention, not a general transformation validated for every ADTool structure.
See Section 10 for details.

## 5. Running the program

Use Python 3.10 or newer. No third-party packages are required.

From the MCF directory, run without arguments to try the file picker:

```bash
python absorb.py
```

Or provide the XML path directly:

```bash
python absorb.py "/path/to/BankAccount.xml"
```

Display command-line help:

```bash
python absorb.py --help
```

If Tkinter or a graphical display is unavailable, the program asks for the
path in the terminal. If the file picker is cancelled, it also falls back to
manual path entry. If the path has no extension, `.xml` is appended; the file
must exist.

Differences between the two launch modes:

- **Without an argument:** file errors can be corrected by selecting or
  entering another file.
- **With a path argument:** an invalid path or XML file produces a
  command-line error and stops the process.

## 6. Using the program

### Step 1 — Select or enter a file

Select an XML file in the dialog or enter its path in the terminal. The
program checks the extension, file existence, XML syntax, root element, and
number of root nodes.

### Step 2 — Check the structure and roles

After loading the XML, the program determines Attacker/Defender roles and
identifies which nodes need input. Internal gates do not need intervals
because their values are calculated from their children.

**An XML leaf is not always a BAS.** The program checks whether an Attacker
node has effective Attacker children. For example, an Attacker node named
`Find Note` with only Defender children is still treated as a BAS.

A defense option is a Defender node with no Defender children. Such a node
may still have Attacker descendants; that attack subtree is processed
separately according to the MCF mapping convention.

### Step 3 — Enter node values

For each Attack BAS, enter β_A:

```text
Lower bound β_A (node name):
Upper bound β_A (node name), number or 'inf':
```

For each defense option, enter β_D and κ_D:

```text
Lower bound β_D (node name):
Upper bound β_D (node name):
Implementation cost κ_D (node name):
```

The program repeats a prompt if the value is not a valid number, is negative,
is non-finite where that is not allowed, or if the upper bound is below the
lower bound. Enter `inf` for an unbounded β_A upper bound.

### Step 4 — Enter the budget

Enter the total defense budget B. A value of 0 is allowed; only selections
whose total implementation cost is 0 will be feasible.

### Step 5 — Review the tree and results

The program displays the tree with roles, refinements, entered intervals, and
κ_D values on defense options. It then displays the feasible configurations
and the highest-ranked configuration.

## 7. How `absorb.py` works

`absorb.py` is the import and user-interaction layer. Its main sequence is:

1. `main()` reads command-line arguments with `argparse`.
2. `input_xml_path()` or the direct command-line argument supplies a
   normalized path.
3. `absorb_xml.load_adt_xml()` validates the file format and begins parsing.
4. `absorb_xml.parse_node()` reads labels, refinements, comments, children, and
   recursively inherited roles based on `switchRole`.
5. `absorb_inputs.collect_analysis_inputs()` requests input requirements from
   `compiler.input_requirements()`.
6. `_node_at_path()` in `absorb_inputs.py` finds a node by its child-index path. This prevents
   duplicate labels from causing values to be assigned to the wrong node.
7. `absorb_inputs.read_interval()`, `read_deployment_cost()`, and
   `read_budget()` validate
   and read β_A, β_D, κ_D, and B.
8. `absorb_xml.format_tree()` displays the structure and entered values.
9. `absorb.py` displays the reconstructed source tree, then passes it to
   `compiler.py`.
10. `compiler.py` builds the evaluator model, calls `thinker.py`, and displays
    the ranking, priority attack nodes, and best configuration.

`absorb_inputs.collect_leaf_intervals()` is available as a helper that requests
intervals for every XML leaf, but it is **not** used by the main workflow. The main
workflow uses `collect_analysis_inputs()` so requested values match the
evaluator's rules.

## 8. How `thinker.py` evaluates the tree

`thinker.py` works from the base nodes up to the root.

### 8.1 Intervals and interval sets

`Interval` stores a lower and upper bound. Interval addition uses:

```text
[a, b] + [c, d] = [a + c, b + d]
```

`IntervalSet` stores possible costs and removes dominated intervals.
`[a,b]` dominates `[c,d]` when `a <= c` and `b <= d`. In other words, an
interval that is no lower on either bound does not need to be retained as a
better alternative.

The evaluator uses two identities:

- `∅` is the empty result.
- `{[0, 0]}` is a zero-cost interval that does not change a value when
  combined with it.

### 8.2 Node types

| Type | Evaluator operation |
|---|---|
| BAS | Returns `{β_A}`. |
| OR | Combines alternatives, then removes dominated intervals. |
| AND | Adds every pair of intervals from the required components. |
| INH | Adds β_D when the defense is active and μ=1. Otherwise it uses the identity cost `[0,0]`. |

### 8.3 The role of `compiler.py`

`compiler.py` is the bridge between the imported tree and the evaluator.
`input_requirements()` identifies which nodes need inputs.
`compiler_mapping.py`, called through `compiler.compile_tree()`, converts the
source structure into BAS, OR, AND, and INH nodes:

- Attacker `conjunctive` refinement becomes AND.
- Attacker `disjunctive` refinement becomes OR.
- An Attack node with no effective Attacker children becomes a BAS and must
  have β_A.
- A defense option becomes a `Defense` value with β_D, κ_D, and μ=1.
- Each defense option is attached as an INH to its nearest Attacker ancestor.
- An Attacker subtree inside a Defender branch is lifted to that Attacker
  ancestor, while retaining its attack refinement.

The compiler rejects incomplete inputs or invalid evaluator-node structures
instead of calculating with substitute values.

### 8.4 Enumerating configurations and checking the budget

`analyze_tree()` in `thinker.py` delegates to `enumerate_configurations()`,
which tries every combination of active/inactive
defenses. For `n` defense options, there are at most `2^n` combinations. For
each selection δ, the program:

1. Sums κ_D for all active defenses.
2. Discards selections whose cost exceeds B.
3. Evaluates the tree for each remaining selection.
4. Stores the selection, deployment cost, and S_δ result.

Therefore, a selection is feasible when:

```text
Σ κ_D for active defenses <= B
```

### 8.5 Ranking and priority nodes

`rank_configurations()` uses `min_lower` by default. A configuration's score
is the smallest lower bound among the intervals in S_δ. Configurations are
sorted with the highest score first. If scores tie, the lower deployment cost
is preferred.

This is a simple MCF ranking policy. The code does not implement the complete
exploitability-weighted AttackRank or portfolio-dominance relation from the
paper. The evaluator API accepts `min_upper`, but `absorb.py` uses
`min_lower`.

After choosing the best configuration, `_minimum_attack_path_bas_ids()`
traces the path using the selected bound:

- At an OR node, the minimum-cost path is chosen; all tied paths are reported.
- At an AND node, the cheapest path from every required component is included.
- At an INH node, β_D is counted for an active defense with μ=1.

The reported priority nodes are Attack BAS nodes on this cheapest residual
path. This explains the evaluation result; it is not an additional defense
ranking.

## 9. Example interval operations

Suppose an OR attack has two paths:

```text
Path A: [2, 4]
Path B: [5, 8]
```

Before minimization, the OR result contains both alternatives. Since `[2,4]`
has lower and upper bounds no greater than `[5,8]`, the second interval is
dominated. The result is:

```text
S = {[2, 4]}
```

If an attack requires two AND steps, for example `[2,4]` and `[1,3]`, the
result is:

```text
S = {[2, 4] + [1, 3]} = {[3, 7]}
```

If an active defense with β_D `[2,5]` is applied through INH, the evaluated
attack cost increases by the penalty interval:

```text
[3, 7] + [2, 5] = [5, 12]
```

This example illustrates interval operations. Actual results depend on the
XML structure, all entered values, the Defender mapping, and the budget.

## 10. Reading the terminal report

The report contains the following sections.

### Feasible configurations

```text
Feasible configurations (B=...)
1. Defense: ...; κ_D=...; S_δ=...
```

Each row is a defense selection whose total cost does not exceed B. The first
row has the highest ranking. `None` means that no defense option is active in
that selection.

### Selection criterion

For the main workflow, the top-ranked result maximizes `min_lower` in S_δ. If
scores tie, the program selects the lower deployment cost. Therefore, a
selection with no defenses can rank first if it ties another selection's
result and costs less. This does not mean the program has concluded that
defenses are never needed.

### Priority attack nodes

This list shows BAS nodes on the cheapest residual path for the top-ranked
configuration. If an OR has multiple equally cheap paths, all may appear. At
an AND node, the path from each required component is shown.

### S_δ and remaining budget

- `S_δ` is the residual attack cost after applying the defense selection.
- `κ_D` is the selection's total deployment cost.
- `remaining` is `B - κ_D`.

Do not interpret `S_δ` as the amount of money to spend. Budget feasibility is
always determined from κ_D.

## 11. Common issues

| Message/condition | What to check |
|---|---|
| File not found | Check the path; quote paths containing spaces when passing them as command-line arguments. |
| File extension is not XML | Use a `.xml` file. |
| Invalid XML or root is not `<adtree>` | Re-export or correct the ADTool XML structure. |
| A node has no valid label/refinement | Make sure every node has a `<label>` and a supported refinement. |
| The program keeps asking for a value | Enter a nonnegative number and ensure the upper bound is not below the lower bound. |
| The file dialog does not appear | Enter the file path when prompted in the terminal. |
| The result cannot be found as a file | Results are currently printed only to the terminal and are not saved automatically. |
| “None” appears as the top defense selection | Review β_A, β_D, κ_D, B, and the ranking rule; the top result follows the entered data and criterion. |

## 12. Model limitations to keep in mind

1. The ADTool-to-INH mapping is a simplified convention: each Defender option
   is attached to its nearest Attacker ancestor.
2. Defense options are selected independently. Refinements in Defender
   branches do not currently make options mutually exclusive.
3. XML defenses use μ=1. In the evaluator API, μ=0 currently contributes the
   attack-cost identity `[0,0]`; if selected, κ_D is still counted in the
   budget. This interpretation of μ=0 should be checked against the paper's
   worked examples before being treated as final.
4. The CLI ranks by `min_lower`, not by the paper's complete ranking procedure.
5. Enumerating all combinations grows exponentially as the number of defense
   options increases.
6. β_A, β_D, κ_D, and B are entered manually for each run. There is no live
   threat-data connection or saved-scenario loading.

## 13. Running the tests

From the MCF directory:

```bash
python -m unittest -v test_absorb test_thinker
```

The tests cover parsing and role inheritance, input validation, interval
operations, BAS/OR/AND/INH evaluation, μ=0, budget filtering, ranking, and
priority-node tracing.

## 14. File responsibilities

| File | Responsibility |
|---|---|
| `absorb.py`, `absorb_xml.py`, `absorb_inputs.py` | CLI flow, source parsing, and user-input collection. |
| `compiler.py`, `compiler_mapping.py` | Bridge API, input requirements, source mapping, and report formatting. |
| `thinker.py`, `thinker_intervals.py`, `thinker_model.py`, `thinker_engine.py` | Public evaluator API, interval algebra, model types, and tree evaluation. |
| `test_absorb.py` | Tests the import flow, input, and `absorb.py` output. |
| `test_thinker.py` | Tests interval operations, tree evaluation, configurations, and `thinker.py` ranking. |
