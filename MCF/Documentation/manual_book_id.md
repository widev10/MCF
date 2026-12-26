# Manual Penggunaan MCF

## 1. Tujuan manual

Manual ini menjelaskan cara menjalankan MCF untuk mengimpor Attack-Defense
Tree dari ADTool, memasukkan nilai interval dan biaya, lalu membaca hasil
evaluasi. Manual ini juga menjelaskan alur berpikir kedua program:

- `absorb.py` mengurus file XML, input pengguna, dan laporan terminal.
- `thinker.py` mengubah tree menjadi model evaluasi, menghitung interval,
  memeriksa budget, dan mengurutkan pilihan pertahanan.

Program menggunakan standard library Python dan class Python biasa. Nilai
interval serta hasil analisis hanya hidup selama program berjalan; program
belum menyimpan skenario atau laporan ke file.

## 2. Ringkasan alur

```text
File XML ADTool
      |
      v
absorb.py: memilih file, memeriksa struktur, membaca peran node
      |
      v
absorb.py + thinker.py: menentukan node yang perlu diberi input
      |
      v
Pengguna memasukkan β_A, β_D, κ_D, dan budget B
      |
      v
thinker.py: mengompilasi tree dan membuat pilihan pertahanan
      |
      v
thinker.py: mengevaluasi S_δ, menyaring budget, dan mengurutkan hasil
      |
      v
absorb.py: menampilkan konfigurasi, biaya, prioritas, dan S_δ
```

`absorb.py` menyerahkan objek tree yang sama langsung ke `thinker.py`. Tidak
ada file perantara yang dibuat di antara kedua tahap.

## 3. Istilah dan nilai yang dimasukkan

| Simbol | Arti dalam program |
|---|---|
| β_A | Interval biaya untuk satu langkah dasar serangan (Attack BAS). |
| β_D | Interval penalti biaya serangan yang ditambahkan ketika pertahanan aktif. |
| κ_D | Biaya implementasi/deployment satu opsi pertahanan. |
| B | Total budget pertahanan yang tersedia. |
| δ | Satu pilihan kombinasi pertahanan yang aktif. |
| S_δ | Himpunan interval biaya serangan residual setelah tree dievaluasi untuk δ. |

Interval ditulis sebagai `[batas bawah, batas atas]`. Misalnya, `[2, 5]`
menyatakan biaya yang berada di antara 2 dan 5. `S_δ` bukan budget pertahanan:
`S_δ` adalah hasil kalkulasi biaya serangan, sedangkan budget diperiksa dengan
menjumlahkan κ_D.

Aturan input:

- Semua nilai biaya harus tidak negatif.
- Batas bawah interval harus finite.
- Batas atas β_A boleh berupa angka atau `inf`.
- Batas atas β_D harus finite dan tidak boleh lebih kecil dari batas bawah.
- κ_D dan B harus finite.

## 4. Persyaratan file XML

File yang diimpor harus berupa XML ADTool dengan:

1. Elemen terluar `<adtree>`.
2. Tepat satu node tingkat atas `<node>`.
3. Setiap node mempunyai elemen `<label>`.
4. Setiap node mempunyai atribut `refinement="conjunctive"` atau
   `refinement="disjunctive"`.
5. Jika atribut `switchRole` digunakan, nilainya harus `yes` atau `no`.

Peran root dimulai sebagai `Attacker`. Peran diwariskan ke anak-anaknya.
`switchRole="yes"` membalik peran pada node tersebut dan keturunannya; switch
berikutnya membaliknya lagi. Penulisan nilai atribut tidak peka kapitalisasi.

### Cara refinement dipakai

- Refinement `conjunctive` pada node Attacker internal menjadi gate **AND**:
  semua anak serangan diperlukan.
- Refinement `disjunctive` pada node Attacker internal menjadi gate **OR**:
  salah satu jalur serangan dapat dipilih.
- Refinement node Defender tidak digunakan untuk membatasi kombinasi opsi.
  Dalam model saat ini, opsi pertahanan dianggap independen.

Pemetaan Defender ke evaluator adalah konvensi sederhana MCF, bukan
transformasi umum yang sudah dibuktikan untuk semua bentuk ADTool. Detailnya
dijelaskan pada bagian 10.

## 5. Menjalankan program

Gunakan Python 3.10 atau lebih baru. Tidak diperlukan paket pihak ketiga.

Dari folder MCF, jalankan tanpa argumen untuk mencoba dialog pemilih file:

```bash
python absorb.py
```

Atau berikan path XML secara langsung:

```bash
python absorb.py "/path/ke/BankAccount.xml"
```

Tampilkan bantuan:

```bash
python absorb.py --help
```

Jika Tkinter atau tampilan grafis tidak tersedia, program meminta path melalui
terminal. Jika dialog dibatalkan, program juga beralih ke input path manual.
Path tanpa ekstensi akan diberi ekstensi `.xml`; file harus benar-benar ada.

Perbedaan dua cara menjalankan:

- **Tanpa argumen:** kesalahan file dapat diperbaiki dengan memilih atau
  memasukkan file lain.
- **Dengan argumen path:** path atau XML yang tidak valid akan menampilkan
  pesan kesalahan command line dan menghentikan proses.

## 6. Langkah penggunaan

### Langkah 1 — Pilih atau masukkan file

Pilih file XML melalui dialog, atau masukkan path pada terminal. Program
memeriksa ekstensi, keberadaan file, sintaks XML, elemen root, dan jumlah node
root.

### Langkah 2 — Periksa struktur dan peran

Setelah XML berhasil dimuat, program menghitung peran Attacker/Defender dan
menentukan node mana yang membutuhkan input. Gate internal tidak meminta
interval karena nilainya dihitung dari anak-anaknya.

**Node leaf XML tidak selalu berarti BAS.** Yang dilihat adalah apakah node
Attacker memiliki anak Attacker yang efektif. Contohnya, node Attacker
`Find Note` yang hanya memiliki anak Defender tetap diperlakukan sebagai BAS.

Opsi pertahanan adalah node Defender yang tidak mempunyai anak Defender.
Node seperti ini dapat tetap memiliki keturunan Attacker; subtree serangan
tersebut diproses terpisah sesuai konvensi pemetaan MCF.

### Langkah 3 — Masukkan input node

Untuk setiap Attack BAS, masukkan β_A:

```text
Batas bawah β_A (nama node):
Batas atas β_A (nama node), angka atau 'inf':
```

Untuk setiap opsi pertahanan, masukkan β_D dan κ_D:

```text
Batas bawah β_D (nama node):
Batas atas β_D (nama node):
Biaya implementasi κ_D (nama node):
```

Program mengulang prompt jika nilai bukan angka yang valid, negatif, tidak
finite pada tempat yang dilarang, atau batas atas lebih kecil dari batas
bawah. Untuk batas atas β_A tak terbatas, masukkan `inf`.

### Langkah 4 — Masukkan budget

Masukkan total budget pertahanan B. Nilai 0 diperbolehkan; budget ini membuat
hanya kombinasi dengan total biaya implementasi 0 yang feasible.

### Langkah 5 — Tinjau tree dan hasil

Program menampilkan tree dengan role, refinement, interval yang telah
dimasukkan, dan κ_D pada opsi pertahanan. Setelah itu program menampilkan
konfigurasi feasible dan konfigurasi dengan peringkat tertinggi.

## 7. Bagaimana `absorb.py` bekerja

`absorb.py` adalah lapisan impor dan interaksi pengguna. Urutan utamanya:

1. `main()` membaca argumen command line menggunakan `argparse`.
2. `input_xml_path()` atau argumen langsung menyediakan path yang sudah
   dinormalisasi.
3. `load_adt_xml()` memvalidasi format file lalu memulai parsing.
4. `parse_node()` membaca label, refinement, komentar, anak, serta peran
   rekursif berdasarkan `switchRole`.
5. `collect_analysis_inputs()` meminta daftar kebutuhan input dari
   `thinker.input_requirements()`.
6. `_node_at_path()` menemukan node berdasarkan jalur indeks anak. Cara ini
   mencegah label yang sama pada dua node membuat input tertukar.
7. `read_interval()`, `read_deployment_cost()`, dan `read_budget()` memvalidasi
   serta membaca β_A, β_D, κ_D, dan B.
8. `format_tree()` menampilkan struktur dan nilai input agar dapat diperiksa.
9. `analyze_imported_tree()` menerima root yang sama dan menjalankan evaluasi.
10. `absorb.py` mencetak ranking, node serangan prioritas, dan konfigurasi
    terbaik ke terminal.

`collect_leaf_intervals()` tersedia sebagai helper yang meminta interval pada
semua leaf XML, tetapi **bukan** fungsi yang dipakai dalam alur utama. Alur
utama memakai `collect_analysis_inputs()` agar node yang diminta sesuai dengan
aturan evaluator.

## 8. Bagaimana `thinker.py` menghitung tree

`thinker.py` bekerja dari node dasar menuju root.

### 8.1 Interval dan himpunan interval

`Interval` menyimpan satu pasangan batas bawah dan atas. Penjumlahan interval
menggunakan:

```text
[a, b] + [c, d] = [a + c, b + d]
```

`IntervalSet` menyimpan beberapa kemungkinan biaya dan menghapus interval
dominan. `[a,b]` mendominasi `[c,d]` jika `a <= c` dan `b <= d`. Artinya,
interval yang tidak lebih rendah pada kedua batas tidak perlu dipertahankan
sebagai alternatif yang lebih baik.

Dua identitas yang digunakan:

- `∅` adalah hasil kosong.
- `{[0, 0]}` adalah interval biaya nol yang tidak mengubah biaya saat
  dikombinasikan.

### 8.2 Arti jenis node

| Jenis | Operasi evaluator |
|---|---|
| BAS | Menghasilkan `{β_A}`. |
| OR | Menggabungkan hasil alternatif, lalu menghapus interval dominan. |
| AND | Menjumlahkan semua pasangan interval dari komponen yang diperlukan. |
| INH | Menambahkan β_D jika pertahanan aktif dan μ=1. Jika tidak aktif, memakai biaya identitas `[0,0]`. |

### 8.3 Kompilasi XML ke model evaluasi

`compile_imported_tree()` mengubah struktur impor menjadi node BAS, OR, AND,
dan INH:

- Refinement Attacker `conjunctive` menjadi AND.
- Refinement Attacker `disjunctive` menjadi OR.
- Attack node tanpa anak Attacker efektif menjadi BAS dan harus memiliki β_A.
- Opsi Defender menjadi data `Defense` dengan β_D, κ_D, dan μ=1.
- Setiap opsi pertahanan dilampirkan sebagai INH ke ancestor Attacker
  terdekat.
- Subtree Attacker di dalam cabang Defender diangkat ke ancestor Attacker
  tersebut dengan refinement serangannya tetap dipakai.

Compiler menolak data input yang belum lengkap atau bentuk node evaluator yang
tidak sesuai, alih-alih menghitung dengan nilai pengganti.

### 8.4 Enumerasi dan pemeriksaan budget

`enumerate_configurations()` mencoba setiap kombinasi pertahanan aktif/tidak
aktif. Untuk `n` opsi pertahanan, jumlah kombinasi maksimum adalah `2^n`.
Untuk setiap pilihan δ, program:

1. Menjumlahkan κ_D semua pertahanan aktif.
2. Membuang pilihan dengan biaya lebih besar daripada B.
3. Mengevaluasi tree untuk pilihan yang tersisa.
4. Menyimpan pilihan, biaya deployment, dan hasil S_δ.

Dengan demikian, suatu pilihan feasible jika:

```text
Σ κ_D untuk pertahanan aktif <= B
```

### 8.5 Ranking dan node prioritas

`rank_configurations()` menggunakan kriteria default `min_lower`. Skor satu
konfigurasi adalah batas bawah terkecil di antara interval dalam S_δ.
Konfigurasi diurutkan dengan skor terbesar di depan. Jika skornya sama,
deployment cost yang lebih rendah dipilih.

Ini adalah kebijakan ranking sederhana MCF. Kode belum menerapkan keseluruhan
AttackRank berbobot exploitability atau relasi portfolio-dominance dari
paper. API evaluator mengenal `min_upper`, tetapi antarmuka `absorb.py`
menggunakan `min_lower`.

Setelah konfigurasi terbaik dipilih, `_minimum_attack_path_bas_ids()`
menelusuri jalur berdasarkan batas yang dipakai:

- Pada OR, jalur dengan biaya minimum dipilih; semua jalur yang seri
  dilaporkan.
- Pada AND, jalur termurah dari setiap komponen wajib disertakan.
- Pada INH, penalti β_D dihitung untuk pertahanan aktif dengan μ=1.

Node yang ditampilkan sebagai prioritas adalah Attack BAS pada jalur residual
termurah tersebut. Ini merupakan penjelasan jalur hasil, bukan ranking
pertahanan tambahan.

## 9. Contoh membaca operasi interval

Misalkan satu serangan OR mempunyai dua jalur:

```text
Jalur A: [2, 4]
Jalur B: [5, 8]
```

Hasil OR sebelum minimisasi adalah kedua alternatif tersebut. Karena `[2,4]`
mempunyai batas bawah dan batas atas yang tidak lebih besar daripada `[5,8]`,
interval kedua didominasi. Hasilnya:

```text
S = {[2, 4]}
```

Jika serangan membutuhkan dua langkah AND, misalnya `[2,4]` dan `[1,3]`,
hasilnya:

```text
S = {[2, 4] + [1, 3]} = {[3, 7]}
```

Jika pertahanan aktif dengan β_D `[2,5]` diterapkan melalui INH, biaya serangan
yang dievaluasi bertambah sesuai interval penalti:

```text
[3, 7] + [2, 5] = [5, 12]
```

Contoh ini menjelaskan operasi interval; hasil aktual bergantung pada bentuk
XML, semua input, pemetaan Defender, serta budget yang dimasukkan.

## 10. Membaca laporan terminal

Laporan menampilkan bagian-bagian berikut.

### Daftar konfigurasi feasible

```text
Konfigurasi feasible (B=...)
1. Pertahanan: ...; κ_D=...; S_δ=...
```

Setiap baris adalah satu kombinasi pertahanan yang biaya totalnya tidak
melebihi B. Baris pertama memiliki ranking tertinggi. `Tidak ada` berarti
kombinasi pada baris tersebut tidak mengaktifkan opsi pertahanan.

### Kriteria pemilihan

Untuk alur utama, peringkat tertinggi memaksimalkan `min_lower` pada S_δ.
Jika nilai itu seri, program memilih biaya deployment yang lebih rendah.
Karena itu, konfigurasi tanpa pertahanan dapat berada di urutan pertama jika
hasilnya seri dengan konfigurasi lain dan biayanya lebih rendah. Itu tidak
berarti program menyimpulkan bahwa pertahanan tidak pernah dibutuhkan.

### Node serangan prioritas

Daftar ini menunjukkan BAS pada jalur residual paling murah untuk konfigurasi
peringkat pertama. Jika OR memiliki beberapa jalur termurah dengan nilai sama,
semuanya dapat muncul. Pada AND, jalur dari tiap komponen yang diwajibkan
ditampilkan.

### S_δ dan sisa budget

- `S_δ` adalah biaya serangan residual setelah pilihan pertahanan diterapkan.
- `κ_D` adalah total biaya deployment pilihan tersebut.
- `sisa` adalah `B - κ_D`.

Nilai `S_δ` tidak dapat dibaca sebagai jumlah uang yang harus dibelanjakan.
Budget feasibility selalu ditentukan dari κ_D.

## 11. Penanganan masalah umum

| Pesan/kondisi | Yang perlu diperiksa |
|---|---|
| File tidak ditemukan | Pastikan path benar; path yang mengandung spasi harus diapit tanda kutip saat diberikan sebagai argumen. |
| Ekstensi bukan XML | Gunakan file `.xml`. |
| XML tidak valid atau root bukan `<adtree>` | Ekspor ulang atau perbaiki format XML ADTool. |
| Node tidak memiliki label/refinement yang valid | Pastikan semua node mempunyai `<label>` dan refinement yang didukung. |
| Prompt terus meminta nilai ulang | Masukkan angka nonnegatif; pastikan batas atas tidak lebih kecil dari batas bawah. |
| Dialog file tidak muncul | Masukkan path file ketika diminta di terminal. |
| Hasil tidak ditemukan sebagai file | Hasil saat ini hanya dicetak ke terminal dan tidak disimpan otomatis. |
| Pertahanan “Tidak ada” muncul pertama | Tinjau nilai β_A, β_D, κ_D, B, serta aturan ranking; peringkat pertama mengikuti data dan kriteria yang dimasukkan. |

## 12. Batasan model yang perlu diingat

1. Pemetaan ADTool ke INH adalah konvensi sederhana: setiap opsi Defender
   dikaitkan ke ancestor Attacker terdekat.
2. Opsi pertahanan dipilih independen. Refinement pada cabang Defender belum
   membatasi pilihan menjadi saling eksklusif.
3. Pertahanan dari XML memakai μ=1. Pada API evaluator, μ=0 saat ini memberi
   biaya serangan identitas `[0,0]`; jika dipilih, κ_D tetap dihitung dalam
   budget. Perbedaan interpretasi μ=0 ini perlu diperiksa terhadap contoh
   hitung paper sebelum dianggap final.
4. Ranking CLI memakai `min_lower`, bukan keseluruhan prosedur ranking paper.
5. Enumerasi semua kombinasi bertambah eksponensial saat opsi pertahanan
   bertambah.
6. β_A, β_D, κ_D, dan B dimasukkan manual pada setiap proses. Tidak ada
   koneksi data ancaman langsung maupun pemuatan skenario tersimpan.

## 13. Menjalankan pengujian

Dari folder MCF:

```bash
python -m unittest -v test_absorb test_thinker
```

Test tersebut mencakup parsing dan pewarisan peran, validasi input, operasi
interval, evaluasi BAS/OR/AND/INH, μ=0, penyaringan budget, ranking, dan
pelacakan node prioritas.

## 14. Ringkasan tugas tiap file

| File | Tanggung jawab |
|---|---|
| `absorb.py` | Memilih/membaca XML, menentukan kebutuhan input, meminta nilai, dan menampilkan laporan. |
| `thinker.py` | Menyediakan tipe interval, mengompilasi tree evaluator, menghitung S_δ, memeriksa budget, dan mengurutkan konfigurasi. |
| `test_absorb.py` | Menguji alur impor, input, dan keluaran `absorb.py`. |
| `test_thinker.py` | Menguji operasi interval, tree, konfigurasi, dan ranking `thinker.py`. |
