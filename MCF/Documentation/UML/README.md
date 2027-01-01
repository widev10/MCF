# MCF UML Diagrams

These diagrams describe the current MCF implementation. They use PlantUML
syntax and can be rendered with PlantUML or a PlantUML editor extension.

## Use Case and Class

| Diagram | File |
| --- | --- |
| Use case | [`use_case.en.puml`](./use_case.en.puml) |
| Class | [`class.en.puml`](./class.en.puml) |

## Activity diagrams

| Diagram | File |
| --- | --- |
| Complete workflow | [`activity.en.puml`](./activity.en.puml) |
| 1. Import XML | [`activity_01_import_xml.en.puml`](./activity_01_import_xml.en.puml) |
| 2. Collect inputs | [`activity_02_collect_inputs.en.puml`](./activity_02_collect_inputs.en.puml) |
| 3. Compile tree | [`activity_03_compile_tree.en.puml`](./activity_03_compile_tree.en.puml) |
| 4. Evaluate configurations | [`activity_04_evaluate_configurations.en.puml`](./activity_04_evaluate_configurations.en.puml) |
| 5. Rank and report | [`activity_05_rank_and_report.en.puml`](./activity_05_rank_and_report.en.puml) |

The current XML workflow treats defense options as independent and uses
`μ=1`. Configurations are exhaustively enumerated, filtered by budget `B`, and
ranked using the default `min_lower` criterion. The diagrams describe current
behavior, not planned features.
