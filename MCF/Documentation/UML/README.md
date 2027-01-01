# Diagram UML MCF

Diagram dibuat berdasarkan implementasi dan dokumentasi MCF saat ini. Berkas `.puml` memakai sintaks PlantUML; render dengan PlantUML atau ekstensi PlantUML di editor.

## Use Case dan Class

- [`use_case.puml`](./use_case.puml) — use case dengan aktor Analis, dikelompokkan menjadi persiapan input, analisis pertahanan, dan hasil. Tata letak monokrom dirancang agar terbaca saat dicetak.
- [`class.puml`](./class.puml) — model data serta relasi antarkelas Absorb, Compiler, dan Thinker.

## Activity — lima proses

Alur activity utama dipecah menjadi lima diagram agar tiap tahap lebih mudah direview:

1. [`activity_01_import_xml.puml`](./activity_01_import_xml.puml) — memilih, memvalidasi, dan mem-parsing XML serta role node.
2. [`activity_02_collect_inputs.puml`](./activity_02_collect_inputs.puml) — menentukan kebutuhan lalu mengumpulkan β_A, β_D, κ_D, dan budget B.
3. [`activity_03_compile_tree.puml`](./activity_03_compile_tree.puml) — memetakan tree sumber menjadi BAS, OR, AND, INH, dan Defense.
4. [`activity_04_evaluate_configurations.puml`](./activity_04_evaluate_configurations.puml) — mengenumerasi konfigurasi, memeriksa budget, dan menghitung S_δ.
5. [`activity_05_rank_and_report.puml`](./activity_05_rank_and_report.puml) — mengurutkan hasil, melacak BAS prioritas, dan menampilkan laporan.

[`activity.puml`](./activity.puml) tetap tersedia sebagai gambaran end-to-end keseluruhan alur.

Catatan: opsi pertahanan independen dan memakai `μ=1` pada alur XML saat ini. Pemilihan konfigurasi dilakukan secara exhaustive, disaring dengan budget `B`, kemudian diurutkan dengan kriteria `min_lower` (default). Diagram menggambarkan perilaku yang ada, bukan fitur yang direncanakan.
