# Diagram UML MCF

Diagram berikut dibuat berdasarkan implementasi dan dokumentasi MCF saat ini. Berkas `.puml` memakai sintaks PlantUML; render dengan PlantUML atau ekstensi PlantUML di editor.

## Berkas

- [`use_case.puml`](./use_case.puml) — aktor dan layanan utama MCF.
- [`class.puml`](./class.puml) — model data serta relasi antarkelas Absorb, Compiler, dan Thinker.
- [`activity.puml`](./activity.puml) — alur impor XML sampai laporan hasil.

Catatan: opsi pertahanan independen dan memakai `μ=1` pada alur XML saat ini. Pemilihan konfigurasi dilakukan secara exhaustive, disaring dengan budget `B`, kemudian diurutkan dengan kriteria `min_lower` (default). Diagram ini menggambarkan perilaku yang ada, bukan fitur yang direncanakan.
