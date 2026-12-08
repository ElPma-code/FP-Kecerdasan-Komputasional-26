# 🦐 FP Kecerdasan Komputasional — Guidebook & Roadmap Tim (Kelompok 1)

## 0. TL;DR

- **Tugas:** klasifikasi kualitas air tambak udang ke 4 kelas (Very Bad, Bad, Medium, Good) dari DO, pH, suhu, salinitas dengan FIS **Mamdani, Sugeno, Tsukamoto**.
- **Dataset:** data sensor Pengmas 2024, **994 record**, 19 sesi pengukuran. Setelah quality control tinggal **287 record (6 sesi)**, dan menurut standar paper sendiri isinya **hanya Very Bad dan Bad**.
- **Paper acuan:** Santi dkk. (2026), J-TIT 13(1). Klaim: Mamdani paling konsisten, akurasi 0,800.
- **Inovasi kita:** model paper **tidak menjalankan standarnya sendiri**. Pada data asli, FIS paper tidak memberi output untuk **93,0%** record dan hanya cocok **9,8%** dengan label standar (data lolos QC). Kita membangun ulang FIS dari standar (MF dua sisi, 256 aturan, sisi output eksplisit), membuktikan bahwa perbedaan ketiga metode hanya terjadi di pita transisi, lalu mengukur sifat yang tidak dimiliki aturan crisp (coverage, ketahanan noise, interpretabilitas) **tanpa tuning yang sirkular**.

---

## 1. Konteks Proyek

| Item        | Isi                                                                                                                                                                                                                                  |
| ----------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Mata kuliah | Kecerdasan Komputasional (Computational Intelligence), ITS — Final Project                                                                                                                                                           |
| Judul       | Penilaian Kualitas Air Tambak Udang Menggunakan FIS (Mamdani, Sugeno, Tsukamoto): Re-implementasi, Audit, dan Perbaikan pada Data Tambak Asli                                                                                        |
| Anggota     | Elyne (Maria Putu Evelyne Corena Puryatma, 5054251011), Aira (Rafa Rizki Aira Swala, 5054251017), Arfy (Dinnetza Araafya Yudetti, 5054251018), Toriq (A. Toriq Azhar, 5054251047), Gabby (Kadek Nathania Gavrila Astika, 5054251050) |
| Repo        | https://github.com/ElPma-code/Kecerdasan-Komputasional-FP-2026                                                                                                                                                                       |
| Status      | ✅ Review kritis paper · ✅ Slide review · ✅ Dataset asli di repo · ✅ README diperbarui (8 Des: data asli, tanpa optimizer) · ⏳ Notebook S1–S5 · ⏳ Laporan & slide hasil                                                         |

---

## 2. Struktur Repo

```
Kecerdasan-Komputasional-FP-2026/
├── README.md                       ← proposal (sudah diperbarui 8 Des)
├── requirements.txt                ← numpy, pandas, scipy, scikit-learn, matplotlib (catat versi)
├── .gitignore                      ← minimal: .DS_Store, __pycache__/, .ipynb_checkpoints/
├── Source/
│   ├── document.pdf                ← paper acuan
│   └── FP KK SEM 3_...pdf          ← slide review (Canva)
├── data/
│   ├── raw/Data Sampling Pengmas 2024_bulan 5-12 - Sheet1.csv   ← JANGAN diubah (pindahkan dari data/)
│   └── processed/real_qc.csv       ← output S2 (Toriq)
├── src/                            ← kode bersama: 1 file = 1 pemilik, yang lain hanya import
│   ├── data_qc.py      (Toriq)     load(), qc(), label_standard()
│   ├── fis_fixed.py    (Elyne)     fuzzify(), RULES, infer(), assess(), to_json()
│   ├── fis_paper.py    (Arfy)      MF Gambar 2–5, 68 aturan Tabel 2, infer_paper()
│   ├── evaluate.py     (Gabby)     score(), mcnemar(), session_bootstrap_ci(), save_results()
│   └── robustness.py   (Aira)      perturb(), flip_rate(), sweep()
├── notebooks/
│   ├── S1_audit_paper.ipynb        ← Arfy
│   ├── S2_data_qc.ipynb            ← Toriq
│   ├── S3_fis_diperbaiki.ipynb     ← Elyne
│   ├── S4_evaluasi.ipynb           ← Gabby
│   └── S5_noise_sensitivitas.ipynb ← Aira
├── results/
│   ├── results_s1.csv … results_s5.csv   ← 1 CSV per skenario, kolom sama (RESULT_COLS, §8 D11)
│   ├── preds/<experiment_id>.csv
│   ├── models/<experiment_id>.json       ← FIS lengkap (MF, aturan, sisi output, cut point)
│   └── figures/s{n}_<isi>.png
├── dashboard/                      ← opsional (Arfy), membaca JSON yang sama dengan yang dievaluasi
└── report/
```

> **Kenapa `src/` + notebook?** Mesin FIS dipanggil oleh S1, S4, dan S5. Kalau tiap orang menyalin fungsi ke notebooknya,
> hasilnya pasti beda. Jadi fungsi bersama ditulis sekali di `src/` oleh pemiliknya, notebook hanya `import`.
> **Kenapa 1 CSV per skenario?** Supaya tidak ada konflik saat merge (sama seperti FP ML). Di tahap integrasi:
> `pd.concat([pd.read_csv(f) for f in sorted(Path('results').glob('results_s*.csv'))], ignore_index=True)`.
>
> `notebook.ipynb` (0 byte) di root dihapus. `.DS_Store` jangan di-commit.

---

## 3. Dataset — Fakta yang Sudah Terverifikasi

### 3.1 Ringkasan

| Fakta                 | Nilai                                                                                                                             |
| --------------------- | --------------------------------------------------------------------------------------------------------------------------------- |
| Record                | 994                                                                                                                               |
| Kolom di file         | `Tanggal format, Suhu, Oksigen, Salinitas, pH` + 5 kolom kosong                                                                   |
| Periode               | 9 Mei 2024 21:56 WIB – 7 Des 2024 17:58 WIB                                                                                       |
| Struktur              | **19 sesi** (jeda > 2 jam = sesi baru) pada 18 hari (WIB; 16 hari jika memakai tanggal UTC), ±1 pembacaan per menit di dalam sesi |
| Kolom kolam           | Tidak ada → dianggap 1 lokasi                                                                                                     |
| DO                    | Hanya **4, 5, 6, 7** mg/L (bilangan bulat): 354 / 230 / 149 / 261 record                                                          |
| pH                    | 0,78 – 10,62; **153 record (15,4%) di bawah 4**                                                                                   |
| Suhu                  | 16,0 – 34,6 °C, median 25,7; hanya 8,4% di rentang ideal 28–32 °C                                                                 |
| Salinitas             | 0 – 44,3 ppt; **627 record (63,1%) bernilai 0**                                                                                   |
| Setelah QC (§8 D2)    | 287 lolos (6 sesi), 0 diimputasi, 554 tanpa salinitas, 153 ditolak                                                                |
| Label standar (§8 D3) | Semua record: Very Bad 857, Bad 137. Lolos QC: **Very Bad 150 (52,3%), Bad 137 (47,7%), Medium 0, Good 0**                        |

### 3.2 ⚠️ Temuan struktural PENTING

1. **data tidak dijelaskan explicit.** Jumlah record sama (994), tetapi periodenya beda, 15 sampel Tabel 4 paper **tidak ada** di file (DO di file hanya bilangan bulat 4–7, sedangkan Tabel 4 berisi DO 0,5; 1; 2; 3; 3,8; 7,5; 8; 8,5), dan paper menyebut salinitas nol hanya "a few entries" padahal di file 63,1%.
2. **Bukan pemantauan kontinu.** Data berupa 19 sesi pendek dengan ±1 pembacaan per menit. Baris yang berdekatan hampir identik, jadi **unit independen = sesi**, bukan baris. Jangan pernah split acak per baris.
3. **Salinitas 0 bukan dropout.** 10 dari 19 sesi bernilai 0 dari awal sampai akhir sesi. Interpolasi ala paper (lintas waktu) mengisi 627 nilai dengan angka buatan yang datar per sesi, misalnya sesi 18 Sep (189 record) menjadi 13,3 ppt dan sesi 6–7 Okt menjadi 15,0 ppt, yang ditarik dari garis antara Juli dan Desember. **Jangan diinterpolasi lintas sesi.**
4. **pH rusak.** 153 record pH < 4, termasuk pH 1,042 yang terbaca sama **31 kali** berturut-turut (7 Des) dan pH 3,137 sebanyak **22 kali** (21–23 Juni). Ini kerusakan sensor, bukan air tambak.
5. **DO bulat tepat di ambang.** 60,6% record lolos QC bernilai tepat 4 atau 5 mg/L, yaitu tepat di ambang Bad/Medium dan Medium/Good. Di FIS, nilai ini punya μ = 0,5 pada dua label. Perlu keputusan tim (T4).
6. **Kelas Medium dan Good tidak ada di data asli.** Menurut ambang paper sendiri, pH < 7 (Very Bad) dan suhu 24–26 °C (Bad) mendominasi. Akibatnya **evaluasi 4 kelas tidak mungkin dilakukan di data asli**. Medium dan Good hanya bisa diuji lewat kasus kewajaran dan grid pemeriksaan model (§8 D9, D10).
7. **Gotcha teknis:** desimal memakai koma (`decimal=','`), ada 5 kolom kosong, timestamp dalam UTC (`...Z`), dan **urutan kolom di file adalah Suhu, Oksigen, Salinitas, pH**, berbeda dengan urutan baku kita (`do, ph, temp, sal`). Selalu rename eksplisit (template §7.3).

---

## 4. Paper Acuan — Ringkasan & Kelemahan

**Setup paper:** 994 record → seleksi atribut → interpolasi linear (nilai hilang dan nol) → label "pakar" dari ambang Tabel 1 / Section 2.3 → 4 MF trapesium per variabel (Gambar 2–5) → 68 aturan (Tabel 2) → Mamdani, Sugeno, Tsukamoto → akurasi, precision, recall, F1 terhadap label ambang → Mamdani dipasang di dashboard web (Next.js, Express, MongoDB).

| Metode    | Accuracy | Precision | Recall | F1    |
| --------- | -------- | --------- | ------ | ----- |
| Mamdani   | 0,800    | 0,825     | 0,800  | 0,797 |
| Sugeno    | 0,700    | 0,880     | 0,700  | 0,728 |
| Tsukamoto | 0,700    | 0,880     | 0,700  | 0,728 |

**Kelemahan (= celah inovasi kita).** Kolom bukti sudah dicek ulang dengan kode.

| #   | Kelemahan paper                                                                                                                                                             | Bukti dari cek kita                                                                                                                                 |
| --- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------- |
| K1  | MF "makin tinggi makin baik": himpunan Good berada di luar rentang Good paper sendiri (DO Good mulai 10 mg/L, pH Good penuh dari 8,5 sampai 10, suhu Good penuh dari 35 °C) | Kolam ideal (DO 6, pH 8,0, 30 °C, 20 ppt) → **Bad**. Di seluruh kotak ideal (14.641 titik): Bad 72,1%, Medium 27,3%, tanpa output 0,5%, **Good 0%** |
| K2  | Transisi lebih sempit dari akurasi sensor (pH Bad→Medium 7,4–7,5 = 0,1 = akurasi sensor)                                                                                    | Kelas bisa berubah hanya karena noise sensor                                                                                                        |
| K3  | Rule base 68/256 (26,6%), salinitas hanya dipakai sebagai Medium/Good                                                                                                       | Tidak ada aturan aktif untuk salinitas < 10 ppt. Grid realistis: **47,6%** titik tanpa output. Data asli: **93,0%** record (924/994) tanpa output   |
| K4  | Rule base tidak konsisten secara logika                                                                                                                                     | **4** pasang pelanggaran monotonisitas; **15** aturan memberi kelas lebih baik dari input terburuknya                                               |
| K5  | Sisi output tidak dipublikasikan; rumus Tsukamoto dan interpolasi salah tulis                                                                                               | Sugeno dan Tsukamoto identik sampai 3 desimal tanpa penjelasan; hasil tidak bisa diulang                                                            |
| K6  | Ambang label tumpang-tindih dan bolong                                                                                                                                      | pH 7,0–7,5 = Bad sekaligus Medium; pH 8,5–8,8 juga; pH 9,5–10 dan DO > 8 tidak punya kelas; cara menggabung 4 parameter tidak disebut               |
| K7  | Evaluasi sirkular dan tanpa statistik                                                                                                                                       | Label dibuat dari ambang → crisp rule otomatis 100%. Metrik weighted, tanpa CI, tanpa McNemar, "test dataset" tanpa split                           |
| K8  | Tabel 4 tidak bisa direproduksi                                                                                                                                             | Urutan kolom tercetak: **7** sampel tanpa aturan aktif, **4** mengarah ke kelas lain, 4 cocok. Kolom suhu/salinitas ditukar: 8 / 2 / 5              |
| K9  | Data kotor tetap diklasifikasikan                                                                                                                                           | Tabel 4 memuat pH 2,8 dan suhu 0,5 °C; salinitas nol diinterpolasi                                                                                  |
| K10 | Dashboard menjalankan logika lain                                                                                                                                           | Label per parameter ("normal"), derajat keanggotaan tidak cocok dengan Gambar 2–5, DO konstan 30 mg/L                                               |

> **Hasil cek review kita:** angka K1, K3, K4, dan K8 di review kritis direproduksi **persis** (grid 47,6% / 55,1%;
> kotak ideal 72,1 / 27,3 / 0,5; Tabel 4 7-4-4 dan 8-2-5). Ada dua angka di dokumen kita sendiri yang **tidak konsisten**
> dan sudah diganti di README:
>
> - "56,5% titik grid tanpa output" (README lama) → pakai **47,6%** dengan grid baku §8 D10.
> - "Kasus kewajaran FIS paper lolos 1/7" → dengan daftar K1–K7 baku (§8 D9) hasilnya **2/7** (K3 dan K4 lolos kebetulan karena kolam memang buruk).

---

## 5. Gap Penelitian → Kekuatan Pendekatan Kita

Inti argumen untuk laporan dan slide: **paper membandingkan tiga metode di atas model yang rusak, jadi perbandingannya tidak bermakna.** Kita memperbaiki fondasinya dulu, baru membandingkan, dan hanya mengklaim apa yang bisa dibuktikan.

| #   | Gap di paper                                               | Pendekatan kita                                                                                   | Kenapa lebih kuat                                                                                                                                       | Bukti / target                                                                                             | Skenario |
| --- | ---------------------------------------------------------- | ------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------- | -------- |
| G1  | Desain fuzzy tidak diturunkan dari standar                 | MF dua sisi dari ambang standar, μ = 0,5 tepat di ambang, partisi Ruspini                         | Model dan label "bicara hal yang sama". Selisih dengan label hanya terjadi di pita transisi dan bisa dijelaskan                                         | Kesesuaian dengan label standar **9,8% → 96,9%** (Mamdani); kasus kewajaran **2/7 → 7/7**                  | S1, S3   |
| G2  | Rule base tidak lengkap dan tidak diuji                    | 256 aturan worst-case + tes otomatis (kelengkapan, konsistensi, monotonisitas)                    | Tidak ada input yang dibiarkan tanpa keputusan                                                                                                          | Coverage data asli **18,1% → 100%**; grid tanpa output **47,6% → 0%**; pelanggaran monotonisitas **4 → 0** | S1, S3   |
| G3  | Perbandingan 3 metode tidak terspesifikasi                 | Sisi output eksplisit dan sama untuk ketiga metode, diekspor ke JSON                              | Bisa diulang siapa pun; perbedaan antarmetode punya penyebab yang jelas                                                                                 | Kesepakatan antarmetode 78,7–92,0% (bukan identik tanpa alasan seperti di paper)                           | S3, S4   |
| G4  | Data rusak ikut diklasifikasikan                           | Quality control: tolak nilai mustahil (bukan di-clip), salinitas 0 sepanjang sesi = tidak terukur | Keputusan hanya diambil dari pembacaan yang valid                                                                                                       | 153 record ditolak, 554 tanpa salinitas, tidak ada nilai buatan                                            | S2       |
| G5  | Evaluasi sirkular, tanpa uji statistik                     | Metrik per kelas, kesepakatan antarmetode, McNemar, CI bootstrap per sesi                         | Klaim "metode A lebih baik" hanya jika signifikan                                                                                                       | Target S4                                                                                                  | S4       |
| G6  | Tidak ada uji ketahanan terhadap sensor                    | Perturbasi sesuai akurasi sensor, bandingkan dengan crisp rule                                    | Di sinilah nilai tambah fuzzy dibanding ambang crisp bisa dibuktikan                                                                                    | Target S5                                                                                                  | S5       |
| G7  | Tuning tanpa label independen (termasuk rencana lama kita) | **Tidak melakukan tuning.** Diganti analisis sensitivitas                                         | Menghindari klaim palsu: jika lebar transisi dibuat 0, kesesuaian langsung **100%** karena model menjadi crisp rule. Optimizer hanya akan menemukan itu | Sudah terbukti di cek awal; diperdalam di S5                                                               | S5       |

**Satu kalimat inovasi (pakai di slide):**

> Kami menunjukkan bahwa FIS yang dipublikasikan tidak menjalankan standar kualitas airnya sendiri, membangun ulang Mamdani,
> Sugeno, dan Tsukamoto dari standar tersebut dengan rule base lengkap dan sisi output yang eksplisit, lalu mengevaluasinya
> pada data tambak asli dengan quality control, uji statistik, dan uji ketahanan sensor, tanpa tuning yang sirkular.

**Yang TIDAK boleh kita klaim:**

- Akurasi lapangan (label kita tetap turunan ambang, bukan kondisi tambak yang diamati pakar).
- Performa untuk Medium dan Good dari data asli (kelasnya tidak ada di data).
- "Metode X paling baik" jika CI tumpang-tindih dan McNemar p ≥ 0,05.

---

## 6. Langkah-langkah FIS (WAJIB dipahami semua anggota)

FIS mengubah 4 angka sensor menjadi satu kelas. Ada **6 langkah**. Langkah 1–2 sama untuk ketiga metode; perbedaan Mamdani, Sugeno, dan Tsukamoto **hanya** ada di langkah 3–5.

### 6.1 Ringkasan

| Langkah            | Pertanyaan yang dijawab                                   | Mamdani                             | Sugeno (orde nol)                | Tsukamoto                         | Paper                                                        | Kita                                                                             |
| ------------------ | --------------------------------------------------------- | ----------------------------------- | -------------------------------- | --------------------------------- | ------------------------------------------------------------ | -------------------------------------------------------------------------------- |
| 0. Input + QC      | Apakah bacaan sensor valid?                               | sama                                | sama                             | sama                              | Tidak ada QC; penanganan nilai di luar semesta tidak disebut | Tolak nilai mustahil; salinitas 0 sepanjang sesi = tidak terukur                 |
| 1. Fuzzifikasi     | Seberapa "Good / Medium / Bad / Very Bad" tiap parameter? | sama                                | sama                             | sama                              | 4 trapesium satu sisi, Good di luar rentang ideal            | MF dua sisi, μ = 0,5 tepat di ambang, jumlah μ = 1                               |
| 2. Evaluasi aturan | Seberapa kuat tiap aturan menyala?                        | α = min(μ)                          | α = min(μ)                       | α = min(μ)                        | 68 aturan, operator tidak disebut                            | 256 aturan worst-case, AND = min                                                 |
| 3. Implikasi       | Apa output tiap aturan?                                   | Himpunan output dipotong setinggi α | Konstanta z (titik tengah kelas) | z = μ⁻¹(α) dari MF output monoton | Tidak disebut                                                | Ditulis eksplisit (§8 D6)                                                        |
| 4. Agregasi        | Bagaimana output semua aturan digabung?                   | Gabungan himpunan dengan max        | Kumpulan pasangan (α, z)         | Kumpulan pasangan (α, z)          | Tidak disebut                                                | Ditulis eksplisit                                                                |
| 5. Defuzzifikasi   | Berapa satu angka akhirnya?                               | Centroid ∫μ(z)·z dz / ∫μ(z) dz      | Σ α·z / Σ α                      | Σ α·z / Σ α                       | Rumus Tsukamoto salah tulis                                  | Rumus benar, indeks 0–100                                                        |
| 6. Klasifikasi     | Kelas apa?                                                | sama                                | sama                             | sama                              | Cut point tidak disebut                                      | Cut point 25 / 50 / 75 + derajat keanggotaan + aturan aktif; NoOutput dilaporkan |

### 6.2 Contoh hitung lengkap

Input: **DO 5,2 mg/L · pH 7,45 · suhu 29 °C · salinitas 20 ppt**. Label crisp: DO Good, pH Medium (7,2–7,5), suhu Good, salinitas Good → **Medium** (worst-case).

**Langkah 0 — Input + QC.** Semua nilai dalam rentang wajar dan salinitas ≠ 0, jadi lolos.

**Langkah 1 — Fuzzifikasi.** Setiap ambang t punya pita transisi selebar w (§8 D4), dari t − w/2 sampai t + w/2. Di dalam pita:

```
μ_sisi_atas(x) = (x − (t − w/2)) / w        μ_sisi_bawah(x) = 1 − μ_sisi_atas(x)
```

| Parameter    | Ambang terdekat  | Pita transisi | Hitungan                   | Very Bad | Bad | Medium | Good  |
| ------------ | ---------------- | ------------- | -------------------------- | -------- | --- | ------ | ----- |
| DO 5,2       | 5 (w = 0,9)      | 4,55 – 5,45   | μ_Good = (5,2 − 4,55)/0,9  | 0        | 0   | 0,278  | 0,722 |
| pH 7,45      | 7,5 (w = 0,3)    | 7,35 – 7,65   | μ_Good = (7,45 − 7,35)/0,3 | 0        | 0   | 0,667  | 0,333 |
| Suhu 29      | — (di inti Good) | —             | —                          | 0        | 0   | 0      | 1     |
| Salinitas 20 | — (di inti Good) | —             | —                          | 0        | 0   | 0      | 1     |

Setiap baris berjumlah 1 (partisi Ruspini). Untuk pH, suhu, dan salinitas, label Medium/Bad/Very Bad punya dua sisi (terlalu rendah dan terlalu tinggi), lalu digabung: μ_Medium = μ_Medium_rendah + μ_Medium_tinggi.

**Langkah 2 — Evaluasi aturan (AND = min).** Dari 256 aturan, hanya aturan yang semua antesedennya punya μ > 0 yang menyala. Konsekuen = kelas terburuk dari antesedennya.

| Aturan | DO     | pH     | Suhu | Sal  | → Kelas | α = min(μ)                          |
| ------ | ------ | ------ | ---- | ---- | ------- | ----------------------------------- |
| R1     | Good   | Good   | Good | Good | Good    | min(0,722; 0,333; 1; 1) = **0,333** |
| R2     | Good   | Medium | Good | Good | Medium  | min(0,722; 0,667; 1; 1) = **0,667** |
| R3     | Medium | Good   | Good | Good | Medium  | min(0,278; 0,333; 1; 1) = **0,278** |
| R4     | Medium | Medium | Good | Good | Medium  | min(0,278; 0,667; 1; 1) = **0,278** |

**Langkah 3 — Implikasi (di sini metode mulai berbeda).**

| Aturan      | α     | Mamdani: himpunan output dipotong | Sugeno: z | Tsukamoto: z = μ⁻¹(α)     |
| ----------- | ----- | --------------------------------- | --------- | ------------------------- |
| R1 → Good   | 0,333 | Good dipotong di 0,333            | 87,5      | 75 + 12,5 × 0,333 = 79,17 |
| R2 → Medium | 0,667 | Medium dipotong di 0,667          | 62,5      | 50 + 12,5 × 0,667 = 58,33 |
| R3 → Medium | 0,278 | Medium dipotong di 0,278          | 62,5      | 50 + 12,5 × 0,278 = 53,47 |
| R4 → Medium | 0,278 | Medium dipotong di 0,278          | 62,5      | 50 + 12,5 × 0,278 = 53,47 |

**Langkah 4 — Agregasi.**

- **Mamdani:** ambil max per kelas → Medium 0,667, Good 0,333. Himpunan gabungan = max(Medium terpotong 0,667, Good terpotong 0,333). R3 dan R4 "tertutup" oleh R2.
- **Sugeno dan Tsukamoto:** tidak ada himpunan yang digabung. Keempat pasangan (α, z) dibawa ke langkah 5, jadi R3 dan R4 tetap ikut berbobot.

**Langkah 5 — Defuzzifikasi.**

- **Mamdani (centroid):** ∫μ(z)·z dz / ∫μ(z) dz ≈ **69,97** (semesta 0–100, langkah 0,5; nilai eksak 69,87).
- **Sugeno:** (0,3333 × 87,5 + 0,6667 × 62,5 + 0,2778 × 62,5 + 0,2778 × 62,5) / (0,3333 + 0,6667 + 0,2778 + 0,2778) = 105,556 / 1,5556 = **67,86**.
- **Tsukamoto:** (0,3333 × 79,17 + 0,6667 × 58,33 + 0,2778 × 53,47 + 0,2778 × 53,47) / 1,5556 = 94,985 / 1,5556 = **61,06**.
- (α di tabel dibulatkan 3 desimal; hitungan memakai 4 desimal supaya hasilnya sama dengan kode.)

**Langkah 6 — Klasifikasi.** Cut point: indeks < 25 Very Bad, 25–50 Bad, 50–75 Medium, ≥ 75 Good. Ketiganya → **Medium**, sama dengan label crisp. Output untuk petambak: _"Medium, karena pH 7,45 sedikit di bawah batas ideal 7,5 (μ_Good pH = 0,33); aturan terkuat R2 (α 0,667)."_

**Kenapa angkanya beda?** Mamdani hanya memakai aturan terkuat per kelas (max), jadi R3 dan R4 tidak berpengaruh. Sugeno menjumlahkan semua aturan, jadi dua aturan Medium yang lemah menambah bobot ke 62,5. Tsukamoto membuat z bergantung pada α, sehingga aturan lemah menarik z ke arah 50. Inilah sumber perbedaan ketiga metode di S4, dan semuanya hanya terjadi ketika input berada di pita transisi.

---

## 7. Alur Kerja (Pipeline)

### 7.1 Alur lengkap

```
data/raw/*.csv (994 record)
  → [S2 Toriq] load(): desimal koma, buang 5 kolom kosong, rename kolom, UTC → WIB, ID sesi
  → [S2 Toriq] qc(): plausibilitas → sensor macet → salinitas 0 (imputasi hanya celah ≤ 3 dalam sesi)
       qc_flag ∈ {ok, imputed, sal_missing, rejected_implausible, rejected_stuck}
  → [S2 Toriq] label_standard(): ambang D3, worst-case            → data/processed/real_qc.csv
  → [S3 Elyne / S1 Arfy] FIS (diperbaiki / versi paper), metode Mamdani | Sugeno | Tsukamoto
       1 Fuzzifikasi → 2 Evaluasi aturan → 3 Implikasi → 4 Agregasi → 5 Defuzzifikasi → 6 Klasifikasi
       → results/preds/<experiment_id>.csv, results/models/<experiment_id>.json
  → [S4 Gabby] evaluasi: coverage, per kelas + macro, confusion matrix, kesepakatan antarmetode,
       McNemar, CI bootstrap per sesi
  → [S5 Aira] ketahanan noise + sensitivitas desain (lebar transisi, cut point, defuzzifikasi vs kelas terkuat)
  → [Elyne] integrasi results_s*.csv → laporan, slide, (dashboard JSON — Arfy, opsional)
```

### 7.2 Beda alur kita dengan Figure 1 paper

Flowchart visualnya ada di chat (tidak di repo). Ringkasan perbedaannya:

| Tahap (Figure 1 paper) | Paper                                                       | Kita                                                                                     |
| ---------------------- | ----------------------------------------------------------- | ---------------------------------------------------------------------------------------- |
| Data                   | 994 record, sumber dan periode tidak konsisten              | 994 record, struktur sesi dicatat, asal data dikonfirmasi (T1)                           |
| Preprocessing          | Attribute selection → Cleaning (interpolasi)                | Seleksi atribut → **Quality control** (tolak, bukan clip; tidak interpolasi lintas sesi) |
| Labelling ground truth | Ambang tumpang-tindih dan bolong, agregasi tidak disebut    | Ambang D3 tanpa tumpang-tindih/celah, worst-case eksplisit                               |
| Fuzzy process          | Fuzzification → Rule evaluation → Defuzzification (3 kotak) | 6 langkah eksplisit, termasuk implikasi, agregasi, dan klasifikasi                       |
| Result                 | Kelas                                                       | Indeks 0–100 + kelas + derajat keanggotaan + aturan aktif; NoOutput dihitung             |
| Evaluasi               | Akurasi/precision/recall/F1 weighted                        | Coverage, per kelas, McNemar, CI per sesi, ketahanan noise, sensitivitas                 |
| Visualisasi            | Dashboard dengan logika berbeda                             | JSON model yang sama dengan yang dievaluasi (dashboard opsional)                         |

### 7.3 Template kode inti (taruh di `src/fis_fixed.py`, pemilik Elyne)

Kode ini sudah diuji: mereproduksi contoh §6.2 (69,97 / 67,86 / 61,06), lolos 7/7 kasus kewajaran, dan memberi kesesuaian 96,9% / 89,9% / 88,9% pada 287 record lolos QC. Pemilik boleh merapikan, tetapi **angka harus tetap sama**.

```python
import numpy as np
import pandas as pd

CL = ['Very Bad', 'Bad', 'Medium', 'Good']      # urutan kelas baku (indeks 0..3)
VB, B, M, G = range(4)
FEAT = ['do', 'ph', 'temp', 'sal']              # urutan fitur baku

def load(path):
    """Urutan kolom di file: Tanggal format, Suhu, Oksigen, Salinitas, pH, lalu 5 kolom kosong."""
    df = pd.read_csv(path, decimal=',').iloc[:, :5]
    df.columns = ['timestamp', 'temp', 'do', 'sal', 'ph']
    df['timestamp'] = pd.to_datetime(df['timestamp'], utc=True).dt.tz_convert('Asia/Jakarta')
    df = df.sort_values('timestamp').reset_index(drop=True)
    df['session'] = (df['timestamp'].diff().dt.total_seconds().fillna(np.inf) > 2 * 3600).cumsum()
    return df

# D3: ambang (urut naik) dan kelas tiap wilayah di antara ambang
D3 = {
    'do':   ([2.5, 4.0, 5.0],                [VB, B, M, G]),
    'ph':   ([7.0, 7.2, 7.5, 8.5, 8.8, 9.5], [VB, B, M, G, M, B, VB]),
    'temp': ([24, 26, 28, 32, 33, 35],       [VB, B, M, G, M, B, VB]),
    'sal':  ([5, 10, 15, 30, 35, 40],        [VB, B, M, G, M, B, VB]),
}
ACC = {'do': 0.3, 'ph': 0.1, 'temp': 0.5, 'sal': 1.0}   # akurasi sensor (DO & salinitas: asumsi)

def widths(var, mult=3.0):
    """D4: lebar transisi = min(mult x akurasi, jarak ke ambang kiri, jarak ke ambang kanan)."""
    gaps = np.diff(D3[var][0])
    return np.minimum(mult * ACC[var], np.minimum(np.r_[np.inf, gaps], np.r_[gaps, np.inf]))

def fuzzify(var, x, mult=3.0):
    """Langkah 1. x: (n,) -> mu: (n, 4) untuk Very Bad, Bad, Medium, Good. Tiap baris berjumlah 1 (Ruspini)."""
    t, regions = D3[var]
    x = np.asarray(x, float)
    # up[:, k] = derajat x 'sudah melewati' ambang k: 0 di t_k - w/2, 0,5 di t_k, 1 di t_k + w/2
    up = np.stack([np.clip((x - (tk - wk / 2)) / wk, 0, 1) if wk > 0 else (x >= tk).astype(float)
                   for tk, wk in zip(t, widths(var, mult))], 1)
    up = np.c_[np.ones(len(x)), up, np.zeros(len(x))]
    mu_region = up[:, :-1] - up[:, 1:]                   # wilayah j terletak di antara ambang j-1 dan j
    mu = np.zeros((len(x), 4))
    for j, c in enumerate(regions):                      # sisi rendah + sisi tinggi digabung jadi 1 label
        mu[:, c] += mu_region[:, j]
    return mu

# Rule base lengkap 4^4 = 256 aturan, konsekuen = kelas terburuk dari anteseden (worst-case)
RULES = np.array([(a, b, c, d, min(a, b, c, d))
                  for a in range(4) for b in range(4) for c in range(4) for d in range(4)])

def trap(z, a, b, c, d):
    left = (z - a) / (b - a) if b > a else np.ones_like(z)
    right = (d - z) / (d - c) if d > c else np.ones_like(z)
    return np.clip(np.minimum(left, right), 0, 1)

Z = np.arange(0, 100.5, 0.5)                                         # semesta output 0-100
OUT_SETS = np.stack([trap(Z, 0, 0, 20, 30), trap(Z, 20, 30, 45, 55),  # himpunan output Mamdani
                     trap(Z, 45, 55, 70, 80), trap(Z, 70, 80, 100, 100)])
SUGENO_Z = np.array([12.5, 37.5, 62.5, 87.5])                        # konstanta Sugeno orde nol
CUTS = np.array([25.0, 50.0, 75.0])                                  # cut point indeks -> kelas

def tsukamoto_z(cls, alpha):
    """z = mu^-1(alpha). alpha = 1 -> titik tengah kelas; VB & Bad turun, Medium & Good naik."""
    return np.select([cls == VB, cls == B, cls == M],
                     [25 - 12.5 * alpha, 50 - 12.5 * alpha, 50 + 12.5 * alpha], 75 + 12.5 * alpha)

def infer(X, method, mult=3.0):
    """X: (n, 4) urut FEAT. Return (indeks 0-100 atau NaN, kelas 0..3 atau -1 = NoOutput, alpha per aturan)."""
    MU = np.stack([fuzzify(v, X[:, i], mult) for i, v in enumerate(FEAT)], 1)    # Langkah 1: (n, 4 fitur, 4 label)
    alpha = np.min(np.stack([MU[:, i, RULES[:, i]] for i in range(4)]), 0)      # Langkah 2: AND = min
    cons, total = RULES[:, 4], alpha.sum(1)
    with np.errstate(invalid='ignore', divide='ignore'):
        if method == 'mamdani':
            strength = np.stack([alpha[:, cons == c].max(1) for c in range(4)], 1)   # kekuatan tiap kelas
            agg = np.max(np.minimum(strength[:, :, None], OUT_SETS[None]), 1)        # Langkah 3-4: potong (min), gabung (max)
            index = (agg * Z).sum(1) / agg.sum(1)                                     # Langkah 5: centroid
        else:
            z = SUGENO_Z[cons][None, :] if method == 'sugeno' else tsukamoto_z(cons[None, :], alpha)  # Langkah 3
            index = (alpha * z).sum(1) / total                                       # Langkah 4-5: rata-rata berbobot
    index = np.where(total > 0, index, np.nan)
    cls = np.where(np.isnan(index), -1, np.searchsorted(CUTS, np.nan_to_num(index), side='right'))  # Langkah 6
    return index, cls, alpha
```

Cek cepat setelah menyalin (taruh di sel pertama `S3_fis_diperbaiki.ipynb`):

```python
x = np.array([[5.2, 7.45, 29, 20]])
for m in ['mamdani', 'sugeno', 'tsukamoto']:
    idx, cls, _ = infer(x, m)
    print(m, round(idx[0], 2), CL[cls[0]])   # harus: 69.97 / 67.86 / 61.06, semuanya Medium
```

### 7.4 Aturan wajib (do / don't)

| ✅ DO                                                                            | ❌ DON'T                                                             |
| -------------------------------------------------------------------------------- | -------------------------------------------------------------------- |
| Import fungsi dari `src/`                                                        | Menyalin fungsi FIS/QC ke notebook sendiri lalu mengubahnya          |
| Path relatif dari root repo (`data/raw/...`)                                     | Path laptop pribadi                                                  |
| Urutan kelas `CL` dan fitur `FEAT` baku (§7.3)                                   | Urutan kolom file mentah (Suhu, Oksigen, Salinitas, pH)              |
| Record `rejected_*` tidak diklasifikasikan; `sal_missing` mengikuti keputusan T2 | Clip nilai mustahil ke tepi semesta (meniru scikit-fuzzy)            |
| Salinitas 0 diimputasi **hanya** untuk celah ≤ 3 pembacaan di dalam satu sesi    | Interpolasi salinitas lintas sesi/hari (cara paper)                  |
| `NoOutput` dihitung salah dan coverage dilaporkan terpisah                       | Diam-diam mengganti NoOutput dengan kelas tertentu                   |
| Unit independen = sesi (bootstrap per sesi)                                      | Split acak per baris                                                 |
| Laporkan per kelas + macro; sebutkan kelas yang tidak ada di data                | Klaim performa Medium/Good dari data asli                            |
| Tulis "setara" jika CI tumpang-tindih dan McNemar p ≥ 0,05                       | Menulis "lebih baik" tanpa uji                                       |
| Angka di laporan harus ada di `results_s*.csv`                                   | Mengutip angka dari README tanpa mereproduksinya                     |
| scikit-fuzzy hanya untuk cek silang                                              | scikit-fuzzy di pipeline utama (tidak ada Tsukamoto, clip diam-diam) |
| Restart & Run All sebelum push                                                   | Tuning parameter ke label standar (sirkular, §5 G7)                  |

---

## 8. Definisi Baku (WAJIB sama di semua notebook)

**D1 — Kolom data olahan** (`data/processed/real_qc.csv`): `row_id, timestamp (WIB), session, do, ph, temp, sal, sal_raw, qc_flag, label_std`. Kelas ditulis sebagai teks persis `CL`.

**D2 — Quality control** (default; perubahan harus disepakati di grup):

1. Plausibilitas: pH di luar 4–11, suhu di luar 15–40 °C, DO di luar 0–20 mg/L → `rejected_implausible`.
2. Sensor macet: ≥ 10 nilai pH identik berturut-turut dalam satu sesi → `rejected_stuck`. (DO dan suhu tidak dicek: DO memang bulat, suhu beresolusi 0,0625 °C.)
3. Salinitas 0: jika celahnya ≤ 3 pembacaan **di dalam satu sesi** dan diapit nilai > 0 → interpolasi linear, `imputed`. Selain itu → `sal = NaN`, `sal_missing`.
4. Target hasil: rejected 153, sal_missing 554, ok 287, imputed 0.

**D3 — Ambang standar yang diperbaiki** (dari Section 2.3 paper). Kelas akhir `label_std` = kelas terburuk dari keempat parameter.

| Parameter            | Very Bad | Bad         | Medium      | **Good**      | Medium      | Bad         | Very Bad |
| -------------------- | -------- | ----------- | ----------- | ------------- | ----------- | ----------- | -------- |
| DO (mg/L, satu sisi) | < 2,5    | 2,5 – < 4   | 4 – < 5     | **≥ 5**       |             |             |          |
| pH                   | < 7,0    | 7,0 – < 7,2 | 7,2 – < 7,5 | **7,5 – 8,5** | > 8,5 – 8,8 | > 8,8 – 9,5 | > 9,5    |
| Suhu (°C)            | < 24     | 24 – < 26   | 26 – < 28   | **28 – 32**   | > 32 – 33   | > 33 – 35   | > 35     |
| Salinitas (ppt)      | < 5      | 5 – < 10    | 10 – < 15   | **15 – 30**   | > 30 – 35   | > 35 – 40   | > 40     |

Perbaikan terhadap paper (sebutkan di laporan): DO Good ≥ 5 (sesuai definisi kelas Good, bukan ≥ 4 dari Tabel 1); tumpang-tindih pH 7,0–7,5 dipecah di **7,2** (keputusan kita, bukan dari paper); celah pH 9,5–10 menjadi Very Bad; DO > 8 menjadi Good.

**D4 — Fungsi keanggotaan.** Setiap ambang punya pita transisi linear yang berpusat di ambang (μ = 0,5 tepat di ambang). Lebar pita = **min(3 × akurasi sensor, jarak ke ambang kiri, jarak ke ambang kanan)**, supaya pita tidak saling tumpang-tindih dan partisi tetap Ruspini.

| Parameter (akurasi)      | Ambang → lebar pita                                                           |
| ------------------------ | ----------------------------------------------------------------------------- |
| DO (±0,3, asumsi)        | 2,5 → 0,9 · 4 → 0,9 · 5 → 0,9                                                 |
| pH (±0,1)                | 7,0 → **0,2** · 7,2 → **0,2** · 7,5 → 0,3 · 8,5 → 0,3 · 8,8 → 0,3 · 9,5 → 0,3 |
| Suhu (±0,5)              | 24 → 1,5 · 26 → 1,5 · 28 → 1,5 · 32 → **1,0** · 33 → **1,0** · 35 → 1,5       |
| Salinitas (±1,0, asumsi) | semua ambang → 3,0                                                            |

Pita yang **dicetak tebal** hanya 2 × akurasi karena jarak antarambangnya sempit (pH 7,0–7,2 hanya 0,2; suhu 32–33 hanya 1). Ini mengoreksi aturan lama "minimal 3 × akurasi" yang tidak mungkin dipenuhi di sana. Tulis sebagai keterbatasan.

**D5 — Rule base.** 256 aturan (4⁴), konsekuen = kelas terburuk dari antesedennya, AND = min, tanpa bobot aturan.

**D6 — Sisi output** (sama untuk FIS paper dan FIS diperbaiki, karena sisi output paper tidak dipublikasikan):

- Semesta 0–100, langkah 0,5.
- Mamdani: himpunan output trapesium VB (0, 0, 20, 30), Bad (20, 30, 45, 55), Medium (45, 55, 70, 80), Good (70, 80, 100, 100); implikasi min, agregasi max, centroid.
- Sugeno orde nol: z = 12,5 / 37,5 / 62,5 / 87,5.
- Tsukamoto: VB z = 25 − 12,5α; Bad z = 50 − 12,5α; Medium z = 50 + 12,5α; Good z = 75 + 12,5α. α = 1 → titik tengah kelas.
- ⚠️ Rumus roadmap lama (z = batas ± 25α) membuat aturan Medium dengan α = 1 menghasilkan z = 75, yang jatuh ke kelas **Good**, dan aturan Bad dengan α = 1 jatuh tepat di batas 25. Jangan dipakai.

**D7 — Klasifikasi.** Indeks < 25 Very Bad; 25 ≤ indeks < 50 Bad; 50 ≤ indeks < 75 Medium; ≥ 75 Good. Jika Σα = 0 → `NoOutput` (dihitung salah, coverage dilaporkan). Simpan juga `class_argmax` (kelas dengan kekuatan aturan terbesar) untuk S5.

**D8 — FIS versi paper (S1).** MF dibaca dari Gambar 2–5 sebagai trapesium (a, b, c, d); "−∞/∞" = bahu. Input di-clip ke semesta yang digambar (meniru scikit-fuzzy, supaya perilaku paper tereproduksi). Rule base = 68 aturan Tabel 2. Sisi output = D6.

| Variabel  | Very Bad           | Bad                  | Medium               | Good             | Semesta |
| --------- | ------------------ | -------------------- | -------------------- | ---------------- | ------- |
| DO        | (−∞, −∞, 2, 5)     | (4, 5, 6, 8)         | (7, 8, 9, 11)        | (10, 12, ∞, ∞)   | 0–14    |
| pH        | (−∞, −∞, 6,8, 7,0) | (6,8, 7,0, 7,4, 7,5) | (7,4, 7,5, 8,0, 8,5) | (8,0, 8,5, ∞, ∞) | 6–10    |
| Suhu      | (−∞, −∞, 18, 20)   | (18, 20, 25, 28)     | (25, 28, 32, 35)     | (32, 35, ∞, ∞)   | 18–40   |
| Salinitas | (−∞, −∞, 2, 5)     | (4, 5, 10, 15)       | (10, 15, 25, 30)     | (25, 30, ∞, ∞)   | 0–40    |

**D9 — Kasus kewajaran** (DO, pH, suhu, salinitas → kelas yang diharapkan):

| #   | Input               | Harapan  |     | #   | Input               | Harapan  |
| --- | ------------------- | -------- | --- | --- | ------------------- | -------- |
| K1  | 6,0 · 8,0 · 30 · 25 | Good     |     | K5  | 6,0 · 6,5 · 30 · 25 | Very Bad |
| K2  | 4,5 · 8,0 · 30 · 25 | Medium   |     | K6  | 6,0 · 8,0 · 20 · 25 | Very Bad |
| K3  | 6,0 · 8,0 · 25 · 25 | Bad      |     | K7  | 6,0 · 8,0 · 30 · 2  | Very Bad |
| K4  | 1,5 · 8,0 · 30 · 25 | Very Bad |     |     |                     |          |

Tambahan dari review (bukan dihitung lolos/gagal, tapi dilaporkan): 12 · 9,8 · 37 · 35 (berbahaya, tidak boleh Good); 6 · 8,0 · 30 · 5 (salinitas rendah, harus ada output); 12 · 6,0 · 35 · 30 (pH mematikan, harus ada output).

**D10 — Grid pemeriksaan model** (bukan dataset): 21 titik per variabel pada DO 2–10, pH 6,5–9,5, suhu 24–34, salinitas 0–35 (194.481 titik). Kotak ideal: 11 titik per variabel pada DO 5–8, pH 7,5–8,5, suhu 28–32, salinitas 15–30 (14.641 titik).

**D11 — Skema `results/results_s{n}.csv`:**

```python
RESULT_COLS = ['scenario', 'experiment_id', 'system', 'method', 'data', 'n', 'coverage',
               'accuracy', 'precision_macro', 'recall_macro', 'f1_macro', 'f1_weighted',
               'ci_low', 'ci_high', 'flip_rate', 'mean_abs_delta_index', 'owner', 'notes']
```

| Kolom                       | Nilai yang dipakai                                                                                                |
| --------------------------- | ----------------------------------------------------------------------------------------------------------------- |
| `scenario`                  | `'S1'` … `'S5'`                                                                                                   |
| `experiment_id`             | unik, contoh `'S3-fixed-mamdani'`, `'S5-width0.5-sugeno'`; dipakai juga untuk nama file di `preds/` dan `models/` |
| `system`                    | `'paper_fis'`, `'fixed_fis'`, `'crisp'`                                                                           |
| `method`                    | `'mamdani'`, `'sugeno'`, `'tsukamoto'`, `'-'`                                                                     |
| `data`                      | `'real_qc'` (287), `'real_raw'` (994), `'grid'`, `'ideal_box'`, `'sanity'`, `'noise'`                             |
| `precision/recall/f1_macro` | macro atas kelas yang **ada** di label (di data asli: Very Bad dan Bad); tulis di `notes`                         |
| `ci_low, ci_high`           | 95% CI block bootstrap per sesi untuk akurasi, 1.000 resample, seed 42                                            |

**D12 — Noise sensor (S5):** 20 perturbasi Gaussian per record, σ = akurasi sensor (DO 0,3; pH 0,1; suhu 0,5; salinitas 1,0), seed 42. Varian DO kedua: seragam ±0,5 (resolusi data 1 mg/L).

**D13 — Seed:** 42 di semua tempat yang acak.

---

## 9. Skenario Eksperimen (Final)

| #      | Nama                                  | PIC   | Pertanyaan                                                                                                             | Angka acuan (wajib tereproduksi)                                                                                                                                                                                                |
| ------ | ------------------------------------- | ----- | ---------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **S1** | Audit & reproduksi FIS paper          | Arfy  | Apakah FIS paper bisa direproduksi dan konsisten dengan standarnya sendiri?                                            | 68/256; 4 pelanggaran; 15 aturan lebih longgar; grid 47,6% tanpa output (55,1% α maks < 0,2); kotak ideal Good 0%; kewajaran 2/7; Tabel 4 7-4-4 / 8-2-5; data asli 93,0% tanpa output; lolos QC coverage 18,1%, kesesuaian 9,8% |
| **S2** | Audit data & quality control          | Toriq | Apakah data cocok dengan klaim paper, dan apa dampak preprocessing ala paper?                                          | 19 sesi; QC 153 / 554 / 287 / 0; label lolos QC VB 150, Bad 137; interpolasi ala paper mengisi 627 nilai                                                                                                                        |
| **S3** | FIS diperbaiki                        | Elyne | Apakah FIS yang diturunkan dari standar lengkap, konsisten, dan benar pada kasus kewajaran?                            | 256/256; 0 pelanggaran; grid 0%; kewajaran 7/7; contoh §6.2 69,97 / 67,86 / 61,06; coverage 100%                                                                                                                                |
| **S4** | Evaluasi & perbandingan metode        | Gabby | Seberapa berbeda Mamdani, Sugeno, Tsukamoto, dan apakah perbedaannya signifikan?                                       | Kesesuaian 96,9 / 89,9 / 88,9%; kesepakatan M–S 86,8%, M–T 92,0%, S–T 78,7%; semua ketidaksesuaian (9 / 29 / 32) di pita transisi                                                                                               |
| **S5** | Ketahanan noise & sensitivitas desain | Aira  | Apakah fuzzy lebih stabil dari crisp terhadap noise sensor, dan apakah peringkat metode tahan terhadap pilihan desain? | Lebar transisi 0 → kesesuaian 100% (= crisp)                                                                                                                                                                                    |

### S1 · Audit & reproduksi FIS paper (Arfy) → `src/fis_paper.py`, `S1_audit_paper.ipynb`

1. Masukkan MF D8 dan 68 aturan Tabel 2. Cek: 68 anteseden unik, salinitas hanya Medium/Good.
2. Pemeriksaan rule base: kombinasi tercakup, pelanggaran monotonisitas (pasangan aturan yang beda satu level di satu input), aturan yang lebih longgar dari input terburuk.
3. Grid D10 dan kotak ideal: persentase tanpa output, sebaran kelas.
4. Kasus kewajaran D9 untuk ketiga metode.
5. Reproduksi Tabel 4: urutan kolom tercetak dan kolom suhu/salinitas ditukar; tambahkan kolom "label menurut Section 2.3".
6. Jalankan pada data asli (semua 994 dan 287 lolos QC): coverage, sebaran prediksi, kesesuaian dengan `label_std`.
7. **Output wajib:** tabel audit "Paper vs Re-implementasi", `s1_mf_paper_vs_fixed.png` (MF paper vs MF D4 dengan pita Good standar diarsir), `s1_grid_kosong.png`, `s1_tabel4.csv`, `results_s1.csv`.
8. Tambahan: export JSON FIS paper; dashboard demo opsional (membaca JSON dari `results/models/`).

### S2 · Audit data & quality control (Toriq) → `src/data_qc.py`, `S2_data_qc.ipynb`

1. `load()` (template §7.3), ID sesi, ringkasan per sesi (mulai, jumlah record, median tiap variabel, porsi salinitas 0).
2. EDA: distribusi tiap variabel, deret waktu per sesi, nilai nol dan rusak. Dokumentasikan semua poin §3.2.
3. Tabel "Klaim paper vs isi file": periode, jumlah record, porsi salinitas 0, apakah sampel Tabel 4 ada di file (cari tetangga terdekat).
4. `qc()` sesuai D2 dan `label_standard()` sesuai D3 → `data/processed/real_qc.csv`.
5. Bandingkan dengan preprocessing ala paper (interpolasi semua salinitas 0 terhadap waktu, tanpa QC): nilai salinitas buatan per sesi dan sebaran label (Very Bad 724, Bad 264, Medium 6) vs QC kita.
6. Bahan keputusan T2: untuk 554 record `sal_missing`, kelas worst-case dari 3 parameter lain adalah **batas atas** kelas sebenarnya (salinitas hanya bisa memperburuk). Hasil cek awal: Very Bad 421, Bad 127, Medium 6. Artinya 421 record tetap pasti Very Bad tanpa salinitas.
7. **Output wajib:** `real_qc.csv`, `s2_timeline_sesi.png` (sesi × waktu, warna = qc_flag), tabel ringkasan QC, `results_s2.csv`.

### S3 · FIS diperbaiki (Elyne) → `src/fis_fixed.py`, `S3_fis_diperbaiki.ipynb`

1. Implementasi D3–D7 (template §7.3) + `assess(x)` yang mengembalikan `{index, class, class_argmax, memberships, fired_rules}` + `to_json()/from_json()`.
2. Uji unit: Ruspini (jumlah μ = 1 di seluruh grid), 256/256, 0 pelanggaran monotonisitas, 0% grid tanpa output, kewajaran 7/7, contoh §6.2.
3. Jalankan pada `real_qc` untuk ketiga metode → `results/preds/S3-fixed-<metode>.csv`.
4. Plot MF tiap variabel dengan pita Good standar diarsir (`s3_mf.png`), plot indeks vs kelas.
5. Tulis bagian laporan "Langkah FIS" dari §6 (sudah siap pakai).
6. Keputusan T4 (DO bulat di ambang) diterapkan di sini.

### S4 · Evaluasi & perbandingan (Gabby) → `src/evaluate.py`, `S4_evaluasi.ipynb`

1. `score()` (per kelas + macro atas kelas yang ada, coverage), `mcnemar()` (binomial eksak jika kasus diskordan < 25), `session_bootstrap_ci()`, `save_results()`. Selesaikan **minggu pertama** dan uji dengan prediksi dummy karena dipakai semua skenario.
2. Tabel gabungan pada `real_qc`: FIS paper ×3, FIS diperbaiki ×3, crisp (= label, 100% sebagai acuan).
3. Confusion matrix (urutan `CL`), matriks kesepakatan antarmetode, McNemar berpasangan.
4. Analisis ketidaksesuaian: berapa yang berada di pita transisi, parameter mana yang menyebabkannya (cek awal Mamdani: DO 8, pH 9, suhu 8, salinitas 2 record; satu record bisa lebih dari satu), hasil per sesi.
5. Jelaskan mengapa Sugeno dan Tsukamoto berbeda dari Mamdani (lihat §6.2 "Kenapa angkanya beda?").
6. Catatan: hanya 6 sesi lolos QC, jadi CI per sesi akan lebar. Laporkan juga hasil per sesi.
7. Opsional (hanya jika T3 berhasil): evaluasi terhadap label pakar + Decision Tree / Logistic Regression dengan leave-one-session-out.
8. **Output wajib:** `s4_confusion.png`, `s4_kesepakatan.png`, `results_s4.csv`.

### S5 · Ketahanan noise & sensitivitas desain (Aira) → `src/robustness.py`, `S5_noise_sensitivitas.ipynb`

1. Noise (D12) pada `real_qc`: class flip rate, rata-rata |Δ indeks|, persentase lonjakan indeks ≥ 20 poin untuk crisp, FIS paper ×3, FIS diperbaiki ×3. Untuk crisp, anggap indeks = titik tengah kelas (setiap perubahan kelas = lonjakan 25 poin).
2. Flip rate per jarak ke ambang terdekat (record dekat ambang diperkirakan paling sering berubah).
3. **Sweep lebar transisi** (pengganti optimasi): `mult` = 0; 0,5; 1; 2; 3 → plot kesesuaian dengan label vs flip rate dan |Δ indeks|. Pesan: makin sempit makin "akurat" terhadap label ambang, tapi makin tidak stabil. Lebar 0 = crisp rule.
4. Sensitivitas cut point (25/50/75 digeser ±5) dan sisi output (Sugeno pada centroid himpunan Mamdani; arah monoton Tsukamoto dibalik untuk Bad/Medium): apakah peringkat ketiga metode berubah?
5. Defuzzify-then-threshold vs `class_argmax`: seberapa sering berbeda di data asli dan di grid.
6. **Output wajib:** `s5_flip_rate.png`, `s5_trade_off_lebar.png`, `s5_sensitivitas_cut.png`, `results_s5.csv`.

---

## 10. Metrik Evaluasi

| Metrik                                                                              | Dipakai di | Catatan                                                                                                                                         |
| ----------------------------------------------------------------------------------- | ---------- | ----------------------------------------------------------------------------------------------------------------------------------------------- |
| Coverage                                                                            | S1, S3, S4 | % input dengan minimal satu aturan aktif                                                                                                        |
| Akurasi, precision/recall/F1 per kelas dan macro                                    | S1, S3, S4 | Terhadap `label_std`; macro hanya atas kelas yang ada (data asli: Very Bad, Bad). Disebut **kesesuaian dengan standar**, bukan akurasi lapangan |
| F1 weighted                                                                         | S4         | Hanya sebagai pembanding angka paper                                                                                                            |
| Confusion matrix                                                                    | S4         | Urutan `CL`                                                                                                                                     |
| Kesepakatan antarmetode                                                             | S4         | % record dengan kelas sama                                                                                                                      |
| McNemar                                                                             | S4, S5     | Binomial eksak jika diskordan < 25                                                                                                              |
| 95% CI block bootstrap per sesi                                                     | S4         | 1.000 resample, seed 42                                                                                                                         |
| Flip rate, rata-rata \|Δ indeks\|, % lonjakan ≥ 20                                  | S5         | Ketahanan noise                                                                                                                                 |
| Kombinasi tercakup, pelanggaran monotonisitas, % grid tanpa output, kasus kewajaran | S1, S3     | Pemeriksaan rule base                                                                                                                           |

---

## 11. Visualisasi Wajib untuk Laporan/Slide

1. Flowchart alur sistem: paper vs kita (versi chat, digambar ulang di Canva untuk slide) — Elyne
2. Timeline sesi data asli dengan warna qc_flag (`s2_timeline_sesi.png`) — Toriq
3. MF paper vs MF diperbaiki dengan pita Good standar diarsir (`s1_mf_paper_vs_fixed.png`) — Arfy
4. Peta grid tanpa output FIS paper (`s1_grid_kosong.png`) — Arfy
5. Diagram 6 langkah FIS dengan contoh §6.2 (untuk slide metodologi) — Elyne
6. MF diperbaiki per variabel (`s3_mf.png`) — Elyne
7. Confusion matrix 6 sistem dan matriks kesepakatan antarmetode (`s4_*.png`) — Gabby
8. Flip rate per sistem dan trade-off lebar transisi (`s5_*.png`) — Aira

Nama file: `results/figures/s{n}_<isi>.png`, judul dan label sumbu dalam Bahasa Indonesia.

---

## 12. Pembagian Tugas (USULAN, sahkan saat kickoff)

Prinsip: satu orang memegang satu modul `src/` sampai akhir, dan setiap modul punya satu reviewer silang.

| Panggilan | Modul (pemilik)                                         | Skenario                    | Inovasi yang dibuktikan                                                | Reviewer untuk |
| --------- | ------------------------------------------------------- | --------------------------- | ---------------------------------------------------------------------- | -------------- |
| **Toriq** | `src/data_qc.py`                                        | S2 Audit data & QC          | G4 data rusak tidak diklasifikasikan; temuan asal data                 | Aira (S5)      |
| **Elyne** | `src/fis_fixed.py` + koordinasi + integrasi             | S3 FIS diperbaiki           | G1, G2, G3: FIS dari standar, rule base lengkap, sisi output eksplisit | Arfy (S1)      |
| **Arfy**  | `src/fis_paper.py` + export JSON + dashboard (opsional) | S1 Audit & reproduksi paper | K1–K10: bukti bahwa model paper rusak                                  | Elyne (S3)     |
| **Gabby** | `src/evaluate.py`                                       | S4 Evaluasi & perbandingan  | G5: perbandingan metode yang terspesifikasi dan teruji statistik       | Toriq (S2)     |
| **Aira**  | `src/robustness.py`                                     | S5 Noise & sensitivitas     | G6, G7: nilai tambah fuzzy vs crisp; kenapa tanpa optimizer            | Gabby (S4)     |

> Silakan tukar nama, yang penting setiap modul punya satu pemilik dan satu reviewer.

### Tugas bersama

| Kode | Tugas                                                                                                                                                     | PIC                       | Minggu      |
| ---- | --------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------- | ----------- |
| T1   | Konfirmasi asal dan periode data ke tim Pengmas / corresponding author paper                                                                              | Arfy + Toriq              | 1           |
| T2   | Keputusan `sal_missing` (554 record): (a) tidak diklasifikasikan, atau (b) penilaian 3 parameter sebagai batas atas kelas                                 | Toriq + Elyne             | 1           |
| T3   | (Opsional) Label pakar independen: dosen / tim Pengmas melabeli ±100 record bertingkat per sesi tanpa melihat output model; laporkan Cohen's κ            | Elyne + Gabby             | 1–3         |
| T4   | Keputusan DO bulat tepat di ambang 4 dan 5: (a) biarkan μ = 0,5 (jujur terhadap resolusi), atau (b) geser ambang DO setengah resolusi. Laporkan dampaknya | Elyne + Toriq             | 1           |
| T5   | Cek silang: reviewer menjalankan ulang notebook pemilik sebelum milestone                                                                                 | Semua                     | 2–4         |
| T6   | Rapat progres mingguan 15–30 menit                                                                                                                        | Semua                     | tiap minggu |
| T7   | Slide dan laporan akhir (2–3 slide per orang dari skenarionya)                                                                                            | Semua, dikoordinasi Elyne | 5           |

### Timeline (deadline diasumsikan minggu ke-2 Januari 2027; sesuaikan)

| Minggu | Tanggal                  | Milestone                                                                                                                                                        |
| ------ | ------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1      | 8 – 14 Des 2026          | **M1:** struktur repo, `requirements.txt`, `.gitignore`; keputusan T1/T2/T4; `load()`/`qc()` draf; `evaluate.py` dengan dummy                                    |
| 2      | 15 – 21 Des 2026         | **M2:** `real_qc.csv` final (Toriq, paling lambat Rabu 16 Des); `fis_fixed.py` + uji unit (Elyne); `fis_paper.py` + S1 bagian 1–5 (Arfy); `robustness.py` (Aira) |
| 3      | 22 – 28 Des 2026         | **M3:** S1 selesai, S3 dan S4 di data asli, S5 bagian noise                                                                                                      |
| 4      | 29 Des 2026 – 4 Jan 2027 | **M4:** S5 sweep & sensitivitas, cek silang (T5), export JSON, findings tiap skenario                                                                            |
| 5      | 5 – 11 Jan 2027          | **M5:** laporan, slide, latihan presentasi, pengumpulan                                                                                                          |

```
Minggu        1              2                  3                  4                    5
Toriq   [load+EDA+QC   ][real_qc.csv (Rab) ][bantu S4 per sesi][review S5          ][Laporan: Data & QC]
Elyne   [kickoff+T2/T4 ][fis_fixed + tes   ][S3 di data asli  ][integrasi results  ][Laporan final]
Arfy    [MF+68 aturan  ][S1 grid/K1-K7/Tb4 ][S1 data asli+JSON][dashboard (opsional)][Laporan: Audit]
Gabby   [evaluate.py   ][uji dgn dummy     ][S4 penuh         ][McNemar + CI final ][Laporan: Evaluasi]
Aira    [desain noise  ][robustness.py     ][S5 noise         ][S5 sweep + sensitiv][Laporan: Ketahanan]
```

**Jalur kritis:** Toriq (`real_qc.csv`) → Elyne (`fis_fixed.py`) → Gabby (S4) dan Aira (S5) → Elyne (integrasi).
Supaya tidak saling menunggu: semua boleh memakai template §7.3 + aturan QC D2 sebagai versi sementara sebelum modul resmi di-push; Gabby menguji metrik dengan prediksi dummy; Arfy tidak bergantung pada siapa pun di minggu 1–2.

---

## 13. Git Workflow

- Sebelum mulai kerja: `git checkout main && git pull`, lalu buat branch baru dari situ.
- Nama branch: `nama/skenario` (contoh `toriq/s2-qc`, `elyne/s3-fis`), lalu buka **Pull Request ke `main`**. Reviewer silang (§12) yang approve.
- `git pull` saat berada di branch sendiri **tidak** meng-update `main`. Selalu cek `git branch --show-current`.
- Jangan edit file `src/`, notebook, atau CSV milik orang lain. Temukan bug → beri tahu pemiliknya.
- Notebook harus lolos **Restart & Run All** sebelum PR.

---

## 14. Checklist Sebelum Submit

- [ ] Semua notebook S1–S5 jalan dari atas sampai bawah tanpa error (Restart & Run All)
- [ ] Path relatif; data mentah di `data/raw/` tidak berubah
- [ ] Semua angka acuan §9 tereproduksi (atau perbedaannya dijelaskan)
- [ ] Semua angka di laporan/slide ada di `results/results_s*.csv`
- [ ] Tidak ada interpolasi salinitas lintas sesi, tidak ada clip nilai mustahil
- [ ] NoOutput dihitung salah dan coverage dilaporkan
- [ ] Macro metrik menyebut kelas yang dipakai (data asli: Very Bad, Bad)
- [ ] Tidak ada klaim "lebih baik" tanpa CI + McNemar
- [ ] Keputusan T1, T2, T4 (dan T3 jika ada) ditulis di laporan
- [ ] Model final ada di `results/models/*.json` dan bisa dimuat ulang dengan hasil sama
- [ ] Keterbatasan ditulis: data hanya 6 sesi lolos QC, hanya kelas Very Bad/Bad, label turunan ambang, asal data belum pasti, lebar transisi pH 7,0–7,2 dan suhu 32–33 hanya 2 × akurasi, akurasi sensor DO & salinitas asumsi
- [ ] Revisi slide review: periode data, kewajaran 1/7 → 2/7, ganti angka Macro-F1 0,282 → 0,670 (data sintetis) dengan angka data asli (§5), hapus GA/PSO/DE dari slide Kontribusi

---

## 15. Referensi

1. Santi, A. Fariza, A. I. Gunawan, "Web-Based Smart Aquaculture: Comparative Analysis of Mamdani, Sugeno, and Tsukamoto Fuzzy Inference Systems for Shrimp Pond Water Quality Assessment," _J-TIT_, vol. 13, no. 1, pp. 80–89, 2026. doi:10.25047/jtit.v13i1.493
2. Peraturan Menteri Kelautan dan Perikanan No. 75/PERMEN-KP/2016 tentang Pedoman Umum Pembesaran Udang Windu dan Udang Vaname. https://peraturan.bpk.go.id/Download/151147/Permen%20KKP%20Nomor%2075%20Tahun%202016.pdf
3. B. B. Benson, D. Krause, "The concentration and isotopic fractionation of oxygen dissolved in freshwater and seawater in equilibrium with the atmosphere," _Limnology and Oceanography_, 29(3), 620–632, 1984. doi:10.4319/lo.1984.29.3.0620
4. Q. McNemar, "Note on the sampling error of the difference between correlated proportions or percentages," _Psychometrika_, 12(2), 153–157, 1947.
5. Review kritis kelompok: "Critical Review: Comparative Analysis of Mamdani, Sugeno, and Tsukamoto Fuzzy Inference Systems for Shrimp Pond Water Quality Assessment," 27 Nov 2026.
