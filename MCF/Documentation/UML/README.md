# Diagram UML MCF

Diagram menggambarkan implementasi MCF saat ini. Setiap diagram tersedia dalam dua bahasa: akhiran `.id.puml` untuk keterangan bahasa Indonesia dan `.en.puml` untuk bahasa Inggris. Berkas memakai sintaks PlantUML dan dapat dirender dengan PlantUML atau ekstensi PlantUML di editor.

## Use Case dan Class

| Diagram | Indonesia | English |
| --- | --- | --- |
| Use Case | [`use_case.id.puml`](./use_case.id.puml) | [`use_case.en.puml`](./use_case.en.puml) |
| Class | [`class.id.puml`](./class.id.puml) | [`class.en.puml`](./class.en.puml) |

## Activity — alur lengkap dan lima proses

| Diagram | Indonesia | English |
| --- | --- | --- |
| Alur lengkap | [`activity.id.puml`](./activity.id.puml) | [`activity.en.puml`](./activity.en.puml) |
| 1. Impor XML | [`activity_01_import_xml.id.puml`](./activity_01_import_xml.id.puml) | [`activity_01_import_xml.en.puml`](./activity_01_import_xml.en.puml) |
| 2. Kumpulkan input | [`activity_02_collect_inputs.id.puml`](./activity_02_collect_inputs.id.puml) | [`activity_02_collect_inputs.en.puml`](./activity_02_collect_inputs.en.puml) |
| 3. Kompilasi tree | [`activity_03_compile_tree.id.puml`](./activity_03_compile_tree.id.puml) | [`activity_03_compile_tree.en.puml`](./activity_03_compile_tree.en.puml) |
| 4. Evaluasi konfigurasi | [`activity_04_evaluate_configurations.id.puml`](./activity_04_evaluate_configurations.id.puml) | [`activity_04_evaluate_configurations.en.puml`](./activity_04_evaluate_configurations.en.puml) |
| 5. Ranking dan laporan | [`activity_05_rank_and_report.id.puml`](./activity_05_rank_and_report.id.puml) | [`activity_05_rank_and_report.en.puml`](./activity_05_rank_and_report.en.puml) |

Opsi pertahanan independen memakai `μ=1` pada alur XML saat ini. Pemilihan konfigurasi dilakukan secara exhaustive, disaring dengan budget `B`, lalu diurutkan menggunakan kriteria default `min_lower`. Diagram menggambarkan perilaku yang ada, bukan fitur yang direncanakan.
