# Dokumentasi folder `Absorb`

Folder `Absorb` menangani impor Attack-Defense Tree dari XML ADTool, meminta
parameter yang diperlukan untuk analisis, lalu menyerahkan tree ke compiler.
Folder ini tidak menjalankan rumus evaluasi interval dan tidak menyimpan hasil
analisis ke file.

## 1. Isi folder dan tanggung jawab modul

| File | Tanggung jawab |
|---|---|
| [`absorb.py`](./absorb.py) | Entry point CLI, untuk mengatur urutan pemilihan file, pemuatan tree, input pengguna, tampilan tree, dan pemanggilan compiler. |
| [`absorb_xml.py`](./absorb_xml.py) | Memvalidasi path dan struktur XML, membentuk `ADTNode`, menghitung role dari `switchRole`, serta memformat tree untuk terminal. |
| [`absorb_inputs.py`](./absorb_inputs.py) | Menentukan kebutuhan input melalui compiler dan meminta interval, biaya deployment pertahanan, serta budget. |
| `absorb_documentation.md` | Dokumentasi alur dan batas tanggung jawab folder ini. |

Alur antarmodul dan batas sistem:

```text
ADTool XML
   │
   ▼
Absorb/absorb.py
   ├── Absorb/absorb_xml.py       Memuat dan membentuk tree sumber
   ├── Absorb/absorb_inputs.py    Mengumpulkan input model
   └── Compiler/compiler.py       Menjalankan proses compile dan analisis
          ├── Compiler/compiler_mapping.py  Memetakan tree sumber
          └── Thinker/thinker.py            Mengevaluasi model
```

`absorb.py` adalah pengatur proses, bukan implementasi parser XML maupun
formula. Perubahan format sumber sebaiknya ditangani di bagian impor selama
hasilnya tetap memenuhi kontrak node sumber yang digunakan compiler.

## 2. Alur kerja dari awal sampai laporan

1. **Mulai program.** `main(argv)` menyiapkan argumen CLI. Path XML dapat
   diberikan sebagai argumen posisi; jika tidak, program mencoba membuka
   dialog file dan kemudian menyediakan input path manual.
2. **Periksa path.** Path tanpa ekstensi diberi ekstensi `.xml`. File harus
   sudah ada dan ekstensi lain ditolak.
3. **Baca XML.** XML harus memiliki elemen root `<adtree>` dengan tepat satu
   anak root `<node>`. Setiap node harus memiliki label dan refinement yang
   valid.
4. **Bentuk tree sumber.** `parse_node` mengubah node XML menjadi objek
   `ADTNode`, menyimpan label, refinement, komentar, anak, dan role.
   `switchRole="yes"` membalik role dari parent; jika tidak ada pergantian,
   role diwariskan.
5. **Tentukan kebutuhan input.** `collect_analysis_inputs` meminta daftar
   kebutuhan dari `compiler.input_requirements`. Dengan demikian, input
   ditentukan berdasarkan struktur yang akan dievaluasi, bukan dengan
   menganggap bahwa semua leaf XML selalu merupakan input analisis.
6. **Minta parameter.** Program meminta interval untuk langkah dasar serangan
   dan opsi pertahanan. Untuk opsi pertahanan, program juga meminta biaya
   deployment κ_D. Setelah itu program meminta budget pertahanan B.
7. **Tampilkan tree.** `format_tree` menampilkan role, refinement, label,
   interval, dan biaya pertahanan yang sudah dimasukkan.
8. **Teruskan untuk analisis.** `run_analysis(root, budget)` menyerahkan tree
   sumber ke compiler. Compiler memetakannya ke model evaluator dan meminta
   thinker mengevaluasi konfigurasi pertahanan.
9. **Tampilkan laporan.** Compiler mencetak konfigurasi feasible, urutan
   konfigurasi, node serangan prioritas, dan konfigurasi terbaik. Hasil
   ditampilkan di terminal; Absorb tidak membuat file output.

## 3. Menjalankan program

Jalankan dari root proyek `Python Project` dengan environment Python proyek.
Path berikut menambahkan direktori modul yang dipakai oleh impor Absorb,
Compiler, dan Thinker:

```bash
PYTHONPATH=".:mylab/SCP/MCF/Absorb:mylab/SCP/MCF/Compiler:mylab/SCP/MCF/Thinker" \
python -m mylab.SCP.MCF.Absorb.absorb
```

Untuk langsung membuka file tertentu:

```bash
PYTHONPATH=".:mylab/SCP/MCF/Absorb:mylab/SCP/MCF/Compiler:mylab/SCP/MCF/Thinker" \
python -m mylab.SCP.MCF.Absorb.absorb "mylab/SCP/MCF/path/to/tree.xml"
```

Path juga boleh berupa lokasi absolut. Gunakan tanda kutip jika path berisi
spasi. Bantuan argumen tersedia dengan menambahkan `--help`.

## 4. Pemilihan dan validasi file

`absorb.py` menerima satu argumen posisi, `xml_file`.

- Jika diberikan, `Path.expanduser()` diterapkan, lalu path divalidasi dan XML
  dimuat. Kesalahan path atau format dilaporkan sebagai error CLI.
- Jika tidak diberikan, `input_xml_path()` terlebih dahulu mencoba dialog
  Tkinter. Jika dialog tidak tersedia, dibatalkan, atau file pilihannya tidak
  valid, pengguna dapat memasukkan path secara manual.
- Dalam alur interaktif, file yang tidak dapat dibaca atau XML yang tidak valid
  menghasilkan pesan dan program mengulang pemilihan file.
- Path tanpa suffix memperoleh `.xml`; suffix lain ditolak.

Validasi struktur XML dilakukan di `load_adt_xml` dan `parse_node`:

- elemen terluar bernama `<adtree>`;
- terdapat tepat satu anak root `<node>`;
- setiap `<node>` memiliki `<label>` yang tidak kosong;
- atribut `refinement` adalah `conjunctive` atau `disjunctive`;
- atribut `switchRole`, jika ada, adalah `yes` atau `no`.

Elemen `<comment>` disimpan pada `ADTNode.comment`, tetapi tidak ditafsirkan
sebagai nilai interval atau biaya oleh proses impor.

## 5. Data tree sumber: `ADTNode`

`ADTNode` adalah representasi node XML yang dipakai oleh tahap Absorb dan
diteruskan ke compiler. Atribut utamanya:

| Atribut | Makna |
|---|---|
| `label` | Label node dari XML. |
| `refinement` | Jenis gate sumber: `conjunctive` atau `disjunctive`. |
| `comment` | Komentar XML, jika tersedia. |
| `switch_role` | Apakah node XML memiliki `switchRole="yes"`. |
| `role` | `Attacker` atau `Defender`, dihitung saat parsing. |
| `children` | Anak-anak dalam urutan XML. |
| `interval` | Interval yang dimasukkan pengguna; belum terisi setelah parsing. |
| `deployment_cost` | Biaya κ_D untuk opsi pertahanan; belum terisi setelah parsing. |

Parsing dimulai dengan role root `Attacker`. Role anak mewarisi role parent,
kecuali node tersebut mengaktifkan `switchRole`, yang membalik role untuk node
itu dan keturunannya. Refinement dan role disimpan terpisah: compiler memakai
role untuk membedakan serangan dan pertahanan, serta refinement untuk
memetakan gate serangan.

## 6. Input model dan validasinya

### Interval

`read_interval(label, role)` meminta batas bawah dan batas atas:

- Nilai harus berupa angka nonnegatif.
- Batas bawah harus finite.
- Batas atas harus lebih besar dari atau sama dengan batas bawah.
- Untuk role `Attacker`, batas atas boleh ditulis `inf`.
- Untuk role `Defender`, batas atas harus finite.

Interval Attacker menjadi β_A. Interval Defender menjadi β_D. Input ini
ditempatkan pada node yang ditunjuk oleh `input_requirements`, bukan otomatis
pada semua node.

### Opsi pertahanan dan budget

- Untuk setiap opsi pertahanan yang diminta compiler, Absorb meminta interval
  β_D dan biaya deployment κ_D.
- κ_D dan budget B harus finite serta nonnegatif.
- Workflow XML saat ini menganggap opsi pertahanan independen dan memakai
  μ=1; hal ini juga diinformasikan di awal input.

### Node yang diminta compiler

`input_requirements(root)` menentukan kebutuhan berdasarkan role dan struktur
tree. Secara umum:

- Node Attacker tanpa anak Attacker efektif menjadi langkah dasar serangan
  (BAS) dan memerlukan β_A. Node ini tidak harus merupakan leaf XML; misalnya
  node dapat mempunyai cabang pertahanan tanpa mempunyai kelanjutan serangan.
- Node Defender yang tidak memiliki anak Defender efektif menjadi opsi
  pertahanan dan memerlukan β_D serta κ_D.
- Posisi node dilacak menggunakan indeks jalur anak, bukan label, sehingga
  label yang sama pada cabang berbeda tetap dapat dibedakan.

`collect_leaf_intervals(root)` tersedia sebagai helper untuk meminta interval
setiap leaf XML. Alur analisis utama menggunakan `collect_analysis_inputs`
karena daftar kebutuhannya mengikuti model compiler.

## 7. Serah terima ke Compiler dan Thinker

Absorb memberikan objek tree sumber yang telah terisi beserta budget kepada
`Compiler/compiler.py`. Compiler memiliki dua tahap utama:

1. `input_requirements` mengidentifikasi node yang perlu diisi sebelum
   evaluasi; fungsi ini dipakai oleh `absorb_inputs.py`.
2. `compiler_mapping.py` memetakan tree sumber menjadi model evaluator:
   `conjunctive` menjadi gate AND, `disjunctive` menjadi gate OR, langkah
   dasar serangan menjadi BAS, dan opsi pertahanan menjadi defense/INH.

Compiler lalu memanggil API di `Thinker/thinker.py`. Thinker menangani evaluasi
interval, enumerasi konfigurasi pertahanan yang tidak melampaui B, dan
pemeringkatan hasil. Karena itu, perubahan formula evaluasi berada di Thinker;
perubahan aturan pemetaan dari tree sumber ke model evaluator berada di
Compiler, bukan di Absorb.

Aturan pemetaan pertahanan pada workflow ini merupakan konvensi implementasi
saat ini: opsi Defender terminal diperlakukan sebagai pertahanan yang dapat
dipilih, sedangkan bagian Attacker di cabang Defender dikaitkan kembali ke
konteks Attacker saat compiler membentuk model. Perilaku tersebut perlu
diverifikasi terhadap contoh paper sebelum dianggap sebagai aturan umum untuk
semua variasi ADTree.

## 8. Membaca hasil

Compiler mencetak konfigurasi feasible berdasarkan budget B dan mengurutkannya
menurut `min_lower` residual. Konfigurasi terbaik memaksimalkan nilai tersebut;
jika nilainya seri, biaya deployment yang lebih rendah dipilih.

- **Pertahanan**: opsi pertahanan yang aktif pada konfigurasi.
- **κ_D**: total biaya deployment konfigurasi.
- **S_δ**: himpunan interval biaya serangan residual setelah konfigurasi
  diterapkan; ini bukan nilai budget defender.
- **Node serangan prioritas**: BAS pada jalur residual paling murah menurut
  kriteria `min_lower`.
- **Sisa budget**: B dikurangi biaya deployment konfigurasi.

Jika tidak ada konfigurasi feasible, atau tidak ada jalur serangan feasible,
laporan menampilkan keadaan tersebut. Absorb tidak menyimpan laporan secara
otomatis.

## 9. Hubungan dengan `conv.py`

[`conv.py`](../conv.py) berada di luar folder `Absorb` dan bukan bagian dari
alur yang dipanggil oleh `absorb.py`. Fungsinya mengekspor struktur ADTerm
menjadi dokumen XML berbentuk ADTool; ia tidak memanggil compiler atau thinker.

Hasil `conv.py` dapat dicoba sebagai input Absorb jika file memenuhi struktur
XML yang diterima dan memakai suffix `.xml`. Nama output bawaan `conv.py`
adalah `output_tree.adt`, sementara Absorb menerima suffix `.xml`. Selain itu,
nilai interval dan biaya yang ditulis `conv.py` ke komentar XML tidak diimpor
sebagai input model; Absorb akan meminta nilai-nilai tersebut lagi.

## 10. Batas dan hal yang belum dilakukan

- Input dan hasil hanya berada di memori selama proses berjalan; tidak ada
  penyimpanan sesi atau laporan otomatis.
- Komentar XML dipertahankan, tetapi tidak dipakai untuk mengisi β_A, β_D,
  κ_D, atau B.
- Transformasi ADTool ke model INH mengikuti aturan pemetaan saat ini dan
  belum membuktikan kesesuaian untuk semua variasi ADTree dalam paper.
- Opsi pertahanan pada alur XML menggunakan μ=1.
- Fitur AttackRank berbobot exploitability dan portfolio dominance belum
  termasuk dalam alur ini.

## 11. Ringkasan tanggung jawab

| Pertanyaan | Modul |
|---|---|
| Dari mana file XML dipilih dan kapan proses berjalan? | `Absorb/absorb.py` |
| Bagaimana XML dibaca dan node sumber dibentuk? | `Absorb/absorb_xml.py` |
| Input interval, biaya, dan budget dikumpulkan bagaimana? | `Absorb/absorb_inputs.py` |
| Bagaimana tree sumber dipetakan untuk evaluator? | `Compiler/compiler_mapping.py` |
| Bagaimana konfigurasi dan interval dievaluasi? | `Thinker/thinker.py` dan modul pendukungnya |
| Apakah hasil disimpan otomatis? | Tidak; laporan dicetak ke terminal. |
