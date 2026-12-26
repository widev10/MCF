# Thinker: evaluator documentation

The `Thinker` folder contains the interval-cost model and evaluator used by the
MCF workflow. It accepts an evaluator tree and defense definitions, evaluates
the attack-cost interval set for each defense selection, filters by budget,
and ranks the remaining configurations.

Thinker does not read ADTool XML, prompt for values, or know source-node
labels. [`Absorb`](../Absorb/absorb_documentation.md) imports a source tree and
collects its inputs; [`Compiler`](../Compiler/compiler.py) maps the source
structure into the evaluator model and formats the user-facing report.

## 1. Modules in this folder

| Module | Responsibility |
|---|---|
| [`thinker.py`](./thinker.py) | Public API; enumerates defense configurations, filters by budget, ranks results, and traces priority attack BAS IDs. |
| [`thinker_intervals.py`](./thinker_intervals.py) | `Interval`, `IntervalSet`, their validation and operations, and interval-set formatting. |
| [`thinker_model.py`](./thinker_model.py) | `NodeKind`, evaluator `TreeNode`, `Defense`, and analysis/result containers. |
| [`thinker_engine.py`](./thinker_engine.py) | Recursive BAS/OR/AND/INH evaluation and minimum attack-path tracing. |

`thinker.py` re-exports the main model classes and functions for callers that
use `from thinker import ...`. The implementations are split into the other
modules to keep the public API separate from interval logic, model
construction, and recursive evaluation. The code uses ordinary Python classes
and the standard library; it does not use `dataclass`.

## 2. End-to-end MCF flow

```text
ADTool XML
   │
   ▼
Absorb: parse tree and collect β_A, β_D, κ_D, and budget B
   │
   ▼
Compiler: map source nodes to BAS, OR, AND, and INH evaluator nodes
   │
   ▼
Thinker: evaluate each defense selection, filter by B, rank, trace BAS IDs
   │
   ▼
Compiler: map IDs to source labels and print the report
```

The source-to-evaluator mapping is implemented in
[`compiler_mapping.py`](../Compiler/compiler_mapping.py). In the current XML
workflow, imported defense options are independently selectable and use
μ=1. The evaluator itself supports both μ=0 and μ=1 when callers construct
`Defense` objects directly.

## 3. Public API

The public names re-exported by `thinker.py` are:

- Values and models: `Interval`, `IntervalSet`, `NodeKind`, `TreeNode`,
  `Defense`, `DefenseConfiguration`, and `TreeAnalysis`.
- Evaluation: `evaluate_tree`, `enumerate_configurations`,
  `rank_configurations`, and `analyze_tree`.

The compiler imports `format_interval_set` from `thinker_intervals.py` to
format interval sets in its terminal report. Thinker returns structured
objects; report labels and printing belong to the compiler.

## 4. Interval values

### `Interval(lower, upper)`

An `Interval` represents a closed cost range `[lower, upper]`.

- Bounds must be numeric and cannot be booleans or NaN.
- The lower bound must be finite and nonnegative.
- The upper bound must be at least the lower bound; positive infinity is
  allowed.
- Adding two intervals performs Minkowski addition:
  `[a, b] + [c, d] = [a+c, b+d]`.
- An `Interval` is immutable after construction.

```python
from thinker import Interval

total = Interval(1, 3) + Interval(2, 4)
# Interval(lower=3.0, upper=7.0)
```

### `IntervalSet`

An `IntervalSet` is a minimized collection of cost intervals. Construction
removes exact duplicates and intervals dominated componentwise. For example,
`[1, 4]` dominates `[2, 5]` because both of its bounds are no greater.
Remaining intervals are sorted for stable output.

| Operation | Meaning |
|---|---|
| `IntervalSet.zero()` | Empty set `∅`; represents no feasible result. |
| `IntervalSet.one()` | `{[0, 0]}`; identity for required-cost combination. |
| `alternative(other)` | Union alternatives, then remove dominated intervals. |
| `combine(other)` | Pairwise Minkowski sums, then remove dominated intervals. |
| `scalar_multiply(weight)` | Multiply both bounds by a finite positive weight. |
| `intervals` | Read-only tuple of the minimized intervals. |

`alternative` and `combine` require another `IntervalSet`. For combination,
the empty set is absorbing: if a required component has no feasible result,
the combined result is empty. `one()` contributes no additional cost.

## 5. Evaluator tree and defense model

### `NodeKind` and `TreeNode`

`NodeKind` defines `BAS`, `OR`, `AND`, and `INH`. A `TreeNode` has a unique
`node_id`, a kind, children, and kind-specific data:

- **BAS** requires an `attack_cost` interval and cannot have children.
- **OR** and **AND** require one or more children.
- **INH** requires exactly one child and a `defense_id`.

Malformed node shapes are rejected at construction. Tree node IDs must also be
unique when the evaluator traverses the tree.

### `Defense`

A defense stores:

| Field | Meaning |
|---|---|
| `defense_id` | ID referenced by an INH node. |
| `penalty` | β_D interval. |
| `deployment_cost` | κ_D, finite and nonnegative. |
| `mode` | μ, restricted to integer `0` or `1`. |

### Result containers

- `DefenseConfiguration` records the active defense IDs, their summed
  deployment cost, and the resulting interval set.
- `TreeAnalysis` records all feasible configurations, their ranking, and the
  BAS IDs on the selected configuration's minimum-cost attack path.

These are ordinary classes with explicit constructors.

## 6. Recursive tree evaluation

`evaluate_tree(root, defenses, active_defenses, bas_available)` evaluates
children before their parent:

| Node | Evaluation |
|---|---|
| BAS | Returns the singleton attack-cost interval. If `bas_available[node_id]` is `False`, returns `∅`; unspecified BAS nodes are available. |
| OR | Combines alternatives using `IntervalSet.alternative`. |
| AND | Combines all required children using `IntervalSet.combine`. |
| INH | Combines its child with the active defense contribution, or with the identity if that defense is inactive. |

For an INH node, the current implementation interprets an active μ=1 defense
as adding its β_D interval. An inactive defense and an active μ=0 defense
contribute the identity `{[0, 0]}`, so neither adds attack cost. Therefore,
μ=0 does not remove the attack path in this implementation.

Input relationships are validated explicitly: defense mapping keys must match
their `defense_id`, active defense IDs must exist, BAS availability keys must
refer to BAS nodes and hold booleans, and every evaluated INH must have a
corresponding defense. Invalid or missing data raises an error.

## 7. Defense configuration workflow

### Enumerating configurations

`enumerate_configurations(root, defenses, budget=None, bas_available=None)`
evaluates every on/off selection of the supplied defenses. With `n` defenses,
this exhaustive method evaluates up to `2ⁿ` selections. When a budget is
provided, configurations whose summed κ_D exceeds it are excluded.

The budget must be finite and nonnegative. Defense IDs must be unique. An
active defense is charged its deployment cost even when its mode is μ=0.

### Ranking configurations

`rank_configurations(configurations, criterion="min_lower")` accepts
`min_lower` or `min_upper`. For a nonempty result, the score is the smallest
selected bound among its intervals:

- `min_lower`: smallest interval lower bound.
- `min_upper`: smallest interval upper bound.

The function ranks by maximizing that score. An empty interval set is assigned
positive infinity by the current implementation. It therefore ranks above
finite scores; with `min_upper`, it can tie a nonempty result whose upper bound
is also infinite. If scores tie, lower deployment cost is preferred; the
active-defense tuple resolves any remaining tie.

This is a simple residual-cost ranking policy. It is not the paper's
exploitability-weighted AttackRank or a portfolio-dominance implementation.

### `analyze_tree`

`analyze_tree(root, defenses, budget, criterion="min_lower")` performs the
standard evaluator workflow:

1. Enumerate defense selections within the supplied budget.
2. Rank feasible selections.
3. Trace the priority BAS IDs for the top-ranked selection.
4. Return a `TreeAnalysis`.

`analyze_tree` does not accept `bas_available`; callers that need availability
filtering can use `evaluate_tree` or `enumerate_configurations` directly.

## 8. Priority attack path

The engine traces the path associated with the selected ranking criterion and
active defenses:

- At an OR node, all branches tied for the minimum bound are included.
- At an AND node, all required children contribute their minimum paths.
- At an INH node, the selected μ=1 defense's corresponding β_D bound is added
  to the path cost.

The resulting BAS IDs explain the residual attack path; they do not represent
a separate defense-selection objective. The compiler maps these IDs back to
source labels for display.

## 9. Imported-tree mapping boundary

The evaluator accepts only its own `TreeNode` and `Defense` model. It does not
interpret XML attributes, source labels, or `switchRole`. Those belong to
Absorb and Compiler:

- Absorb reconstructs the imported source tree and gathers model inputs.
- Compiler determines which source nodes are BAS or defense options and maps
  refinements to evaluator nodes.
- Thinker evaluates the resulting model without depending on the source format.

The current importer mapping turns Attacker `conjunctive`/`disjunctive`
refinements into AND/OR, and represents selected defense options with INH nodes.
That mapping is a separate implementation convention and should be checked
against the paper's examples before being treated as general ADTree semantics.

## 10. Running the focused tests

From the `mylab/SCP/MCF` directory:

```bash
PYTHONPATH="../../../:Absorb:Compiler:Thinker" \
python -m unittest -v test_thinker
```

The tests cover interval validation and minimization, interval-set operations,
BAS/OR/AND/INH evaluation, μ=0 behavior, unavailable BAS handling, budget
filtering, configuration ranking, source-tree integration, and priority BAS
tracing.

## 11. Current limits

- Defense selection is exhaustive, so runtime grows exponentially with the
  number of defense options.
- The imported XML workflow uses μ=1 and treats defense options as independent.
- μ=0 follows the equation interpretation described above; the paper's prose
  also describes blocking, so its worked examples should be checked before
  finalizing that interpretation.
- AttackRank weighted by exploitability and portfolio dominance are not
  implemented.
- Thinker returns results in memory; persistence and report-file generation
  are outside its responsibility.
