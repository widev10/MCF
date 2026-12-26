# Panduan `compiler.py`

## 1. Tanggung jawab

`compiler.py` menjadi API jembatan antara tree sumber dari `absorb.py` dan
model evaluator di `thinker.py`. Implementasi pemetaan berada di
`compiler_mapping.py`.

```text
absorb.py -> compiler.py -> thinker.py
 sumber       adapter       matematika
```

- `absorb.py` menangani format file, struktur node sumber, role, dan input
  pengguna.
- `compiler.py` memahami kontrak tree sumber dan memetakannya menjadi node
  evaluator serta data pertahanan melalui `compiler_mapping.py`.
- `thinker.py` hanya menerima model evaluator generik. Modul ini tidak
  mengimpor XML atau kelas dari `absorb.py`.

Jika format input berubah, importer dapat diganti selama hasilnya memenuhi
kontrak tree sumber yang dijelaskan di bawah. Perubahan rumus interval berada di `thinker_intervals.py`; evaluasi tree ada
di `thinker_engine.py`; enumerasi dan ranking ada di `thinker.py`. Perubahan
aturan pemetaan antara tree sumber dan model evaluator dilakukan di
`compiler_mapping.py`.

## 2. Kontrak tree sumber

Compiler menerima sebuah root dan node turunannya yang menyediakan:

- `label`: nama node untuk laporan.
- `refinement`: `conjunctive` atau `disjunctive`.
- `role`: `Attacker` atau `Defender`.
- `interval`: tuple `(lower, upper)` atau `None`.
- `deployment_cost`: κ_D atau `None`.
- `children`: urutan node anak.

Kontrak ini dinyatakan oleh `SourceNode` (`Protocol`) di
`compiler_mapping.py` tanpa mengimpor implementasi node dari `absorb.py`.
Dengan demikian compiler dapat menerima tree dari importer lain yang
menyediakan atribut yang sama.

## 3. Kebutuhan input

`input_requirements(root)` menelusuri tree sumber dan mengembalikan
`InputRequirement` yang berisi:

- `path`: indeks anak dari root, sehingga label duplikat tetap dapat dibedakan.
- `label`: label untuk ditampilkan saat meminta input.
- `role`: role yang menentukan β_A atau β_D.
- `is_defense`: penanda bahwa node membutuhkan κ_D setelah intervalnya.

Aturan saat ini:

- Attacker tanpa anak Attacker efektif diperlakukan sebagai attack BAS.
- Defender tanpa anak Defender diperlakukan sebagai opsi pertahanan.
- Root harus memiliki role Attacker.

`absorb.py` memakai path ini untuk meminta nilai dan mengisi objek tree sumber.

## 4. Kompilasi model

`compiler.compile_tree(root)` mengubah tree sumber menjadi `CompiledTree`.
API tersebut mendelegasikan pemetaan ke `compiler_mapping.py`. Hasilnya memuat:

- `root`: tree evaluator dari `thinker.TreeNode`.
- `defenses`: objek pertahanan yang memuat ID, β_D, κ_D, dan μ.
- `defense_labels`: pemetaan ID pertahanan ke label sumber.
- `attack_bas_labels`: pemetaan ID BAS evaluator ke label sumber.

Pemetaan sekarang:

1. Attacker internal dengan refinement conjunctive menjadi AND.
2. Attacker internal dengan refinement disjunctive menjadi OR.
3. Attacker tanpa anak Attacker efektif menjadi BAS dengan β_A.
4. Opsi Defender menjadi pertahanan independen dengan μ=1.
5. Opsi tersebut dilekatkan sebagai INH pada ancestor Attacker terdekat.
6. Subtree Attacker di cabang Defender diangkat ke ancestor Attacker itu
   dengan refinement serangannya tetap dipertahankan.

Pemetaan Defender ini merupakan konvensi MCF yang disederhanakan. Refinement
cabang Defender belum digunakan untuk membuat batasan saling-eksklusif.

## 5. Menjalankan analisis dan laporan

`analyze_imported_tree(root, budget, criterion)` mengompilasi tree sumber,
memanggil `thinker.analyze_tree()`, lalu mengembalikan hasil dengan label
sumber untuk node prioritas dan pertahanan.

`print_analysis(analysis, budget)` memformat hasil dalam bahasa laporan CLI,
termasuk konfigurasi feasible, nilai S_δ, node BAS prioritas, dan sisa budget.
`format_interval_set()` dari `thinker_intervals.py` memformat himpunan
interval, termasuk simbol `∅` dan `∞`. `run_analysis(root, budget)`
menjalankan kompilasi, evaluasi, dan pelaporan.

Compiler tidak menghitung operasi interval sendiri. Penjumlahan, minimisasi,
evaluasi gate, enumerasi konfigurasi, penyaringan budget, ranking, dan
penelusuran jalur dilakukan oleh `thinker.py`.

## 6. Batas saat mengubah format input

Importer baru dapat menggantikan parsing ADTool tanpa mengubah compiler jika
ia tetap menghasilkan tree dengan kontrak yang sama dan semantik role serta
refinement yang ekuivalen. Jika format baru memiliki konsep yang berbeda,
normalisasikan konsep itu di importer atau ubah aturan pemetaan di compiler
secara eksplisit. Jangan memindahkan rumus evaluasi ke compiler.

## 7. Pengujian

Integrasi compiler dengan importer dan evaluator diuji melalui:

```bash
python -m unittest -v test_absorb test_thinker
```
