# MCF

MCF imports an Attack-Defense Tree from ADTool XML, collects interval and
deployment-cost inputs, evaluates attack costs, and ranks defense choices
that fit a user-provided budget.

The program has three layers:

- `absorb.py` is the CLI entry point. `absorb_xml.py` parses XML and
  `absorb_inputs.py` collects user values.
- `compiler.py` is the bridge API; `compiler_mapping.py` translates the source
  tree to the evaluator model and the bridge formats the report.
- `thinker.py` keeps the public evaluator API. `thinker_intervals.py`,
  `thinker_model.py`, and `thinker_engine.py` contain its implementation.

The program uses Python's standard library only. Its model objects are regular
Python classes with explicit constructors. It does not fetch live zero-day
data; the user supplies intervals for each run.

## Full workflow

1. Start `absorb.py` and select an XML file, or pass its path on the command
   line.
2. `absorb.py` checks the XML structure, reads node labels and refinements,
   and determines each node's Attacker or Defender role.
3. The program finds attack basic steps (BAS) and selectable defense options.
   It asks for β_A on each attack BAS, β_D and κ_D for each defense option,
   then asks for the defense budget B.
4. `absorb.py` displays the reconstructed source tree with the user's inputs.
   No intermediate input file is created.
5. `compiler.py` converts the normalized source tree to BAS, OR, AND, and INH
   evaluator nodes, then passes that model to `thinker.py`.
6. `thinker.py` enumerates defense selections, discards selections whose total
   deployment cost exceeds B, evaluates the remaining trees, and ranks the
   feasible selections.
7. `compiler.py` prints the priority attack BAS nodes, all feasible defense
   selections, and the top-ranked selection with its deployment cost, budget
   remaining, and residual attack-cost set S_δ.

The boundary between the input and calculation layers is the normalized tree
object returned by `absorb.py`. A different file format can be supported by
changing the importer to produce this same tree shape; `compiler.py` and
`thinker.py` do not parse XML. Changes to the ADTool-to-evaluator mapping
belong in `compiler_mapping.py`. Interval formulas belong in
`thinker_intervals.py`, evaluator-model changes in `thinker_model.py` and
`thinker_engine.py`, and configuration ranking in `thinker.py`.

## Model values

- **β_A** — interval cost of an attacker basic step.
- **β_D** — interval penalty added to attacker cost by an active defense
  through an INH node in the imported workflow.
- **κ_D** — deployment cost of a defense option.
- **B** — total available defense budget.
- **δ** — a selection of active defense options.
- **S_δ** — the interval set of residual attacker costs after evaluating the
  tree for δ. It is not the defender's budget.

Intervals are written `[lower, upper]`. Bounds must be nonnegative. The lower
bound must be finite. An attacker upper bound may be `inf`; defender bounds,
deployment costs, and B must be finite.

## Evaluation rules

`thinker.py` uses minimized interval sets. An interval `[l1, u1]` dominates
`[l2, u2]` when `l1 <= l2` and `u1 <= u2`; dominated intervals are removed.
The additive identity is the empty set `∅`; the multiplicative identity is
`{[0, 0]}`.

- **BAS** returns the singleton set containing its β_A interval.
- **OR** combines alternatives using ⊕A, then minimizes.
- **AND** combines required costs using pairwise interval addition ⊗A.
- **INH** adds β_D when its defense is active and μ=1. An inactive defense
  contributes the zero-cost identity interval `[0, 0]`.

The imported workflow sets μ=1. The explicit evaluator API also accepts μ=0;
in the current implementation, this contributes `[0, 0]`. The paper's prose
and equation descriptions should be checked against its worked examples
before treating this interpretation as final.

The evaluator's `scalar_multiply(weight)` operation is available for future
weighted scoring, but the current command-line workflow does not use it.

## ADTool tree mapping

The importer expects one `<adtree>` root with exactly one top-level `<node>`.
Each node needs a `<label>` and a `refinement` of `conjunctive` or
`disjunctive`. `switchRole="yes"` changes the role for that node and its
descendants; another role switch changes it again.

The current simplified mapping is:

- Attacker `conjunctive` nodes become AND gates; `disjunctive` nodes become
  OR gates.
- An Attacker node with no effective Attacker children is treated as a BAS.
  It can still have Defender children in the XML.
- A Defender node with no Defender children is treated as an independent
  defense option.
- Each defense option is attached as a hidden INH to its nearest Attacker
  ancestor.
- Attacker subtrees inside a Defender branch are moved to that Attacker
  ancestor while retaining their own refinements.
- Defender branch refinements do not currently create mutual-exclusion
  constraints between options.

This mapping is a project convention, not a general ADTool-to-paper
translation. It needs comparison with the paper's worked examples.

## Running MCF

Use Python 3.10 or newer. No third-party packages are required.

Run from the MCF directory and open the file picker:

```bash
python absorb.py
```

Or provide an XML path directly:

```bash
python absorb.py "/path/to/BankAccount.xml"
```

Show command-line help:

```bash
python absorb.py --help
```

If Tkinter or a graphical display is unavailable, the program asks for the
XML path in the terminal. The importer accepts `.xml` files.

## Understanding the report

Every defense selection is feasible only when the sum of its κ_D values is
at most B. Among feasible selections, the default ranking maximizes
`min_lower`: the smallest lower bound among the intervals in S_δ. If scores
tie, the selection with the lower deployment cost ranks first.

The public evaluator API also accepts `min_upper`; the command-line workflow
currently uses `min_lower`. An empty S_δ represents no available attack path
and is ranked ahead of nonempty results by the current policy.

The reported priority attack BAS nodes are on the cheapest residual path for
the top-ranked defense selection. AND paths include the cheapest required
route from each child; tied cheapest OR branches are all included.

If the report lists “Tidak ada” as the top defense selection, it is the
selection chosen by the ranking rule for the inputs in that run. It does not
mean that defenses are never needed. If all feasible selections produce the
same S_δ, the ranking favors the selection with the lowest deployment cost.

The report is printed to the terminal. MCF does not save collected inputs or
evaluation results to a file.

## Other files

- `absorb.py`, `absorb_xml.py`, `absorb_inputs.py` — CLI orchestration, source
  tree parsing, and input prompts.
- `compiler.py`, `compiler_mapping.py` — bridge API, source mapping, and
  evaluation report.
- `thinker.py`, `thinker_intervals.py`, `thinker_model.py`, `thinker_engine.py`
  — public evaluator API, interval algebra, model types, and tree evaluation.
- `conv.py` — separate ADTerm-to-ADTool XML export helper. It is not called by
  the `absorb.py` → `compiler.py` → `thinker.py` workflow. Its export function
  creates a file only when another caller invokes it; the default name is
  `output_tree.adt` in the caller's current working directory.
- `test_absorb.py` and `test_thinker.py` — focused tests.
- `absorb_documentation.md` — detailed guide to the importer.
- `compiler_documentation.md` — details the boundary and source-to-evaluator
  mapping.
- `thinker_documentation.md` — detailed guide to the evaluator.

Run the tests from this directory:

```bash
python -m unittest -v test_absorb test_thinker
```

## Current limitations

- Defense mapping from `switchRole` is simplified and not yet validated for
  every ADTool structure.
- Ranking is based on `min_lower` or `min_upper`, not exploitability-weighted
  AttackRank or the paper's full portfolio-dominance relation.
- Inputs are entered manually for each run; there is no live threat-data
  source or saved scenario.
- Defense configurations are enumerated exhaustively, so runtime grows
  exponentially with the number of defense options.
