# Proposal Final Project

## 1. Judul, Anggota, dan Dataset

- **Judul** : Fuzzy Implementation in Shrimp Pond Water
- **Anggota** :

1. Maria Putu Evelyne Corena Puryatma - 5054251011
2. Rafa Rizki Aira Swala - 5054251017
3. Dinnetza Araafya Yudetti - 5054251018
4. A. Toriq azhar - 5054251047
5. Kadek Nathania Gavrila Astika - 5054251050

- **Dataset** : Data sensor kualitas air tambak udang dari program pengabdian masyarakat (Pengmas) 2024, file `data/Data Sampling Pengmas 2024_bulan 5-12 - Sheet1.csv`. Berisi 994 record dengan 4 parameter (DO, pH, suhu, salinitas) dan timestamp. Jumlah record sama dengan dataset paper (994), tetapi periode di file adalah 9 Mei sampai 7 Desember 2024, sedangkan paper menulis Desember 2024 sampai April 2025, sehingga asal data perlu dikonfirmasi ke pemberi data. Project ini hanya memakai data asli ini, tanpa data sintetis.
- **Dataset eksternal (validasi)** : Data kualitas air 4 tambak udang vannamei intensif di Lombok Utara, Juni sampai Oktober 2025 (64 record, sampling mingguan, DO, pH, suhu, salinitas), file `data/raw/Zenodo 24384619 Lombok vannamei_water_quality.csv`. Sumber: Wahyu dkk. (2026), Zenodo, [https://zenodo.org/records/24384619](https://zenodo.org/records/24384619) (doi:10.5281/zenodo.24384619), lisensi CC BY 4.0.

## 2. Latar Belakang Singkat

Indonesia adalah salah satu produsen udang terbesar, dan udang vaname menjadi komoditas utama budidaya tambak. Masalah terbesar dalam pengelolaan tambak adalah kualitas air yang terus berubah: oksigen terlarut (DO) dan pH naik-turun setiap hari mengikuti fotosintesis fitoplankton, sedangkan hujan menurunkan suhu dan salinitas. Batas antara air "baik" dan "buruk" juga tidak tegas, sehingga fuzzy logic cocok dipakai untuk menilai kualitas air secara linguistik dan mudah dipahami petambak.

Paper acuan (Santi dkk., 2026) membandingkan FIS Mamdani, Sugeno, dan Tsukamoto untuk klasifikasi kualitas air tambak udang dan menyimpulkan Mamdani paling konsisten (akurasi 0,800). Hasil review kritis kami menemukan bahwa model yang dipublikasikan bertentangan dengan standar paper itu sendiri: kolam yang ideal menurut Tabel 1 diklasifikasikan "Bad", kolam berbahaya diklasifikasikan "Good", rule base hanya mencakup 68 dari 256 kombinasi, Tabel 4 tidak dapat direproduksi, dan evaluasinya bersifat sirkular karena label "pakar" dibuat dari ambang batas yang sama. Karena itu, project ini me-re-implementasi paper tersebut pada data tambak asli dengan mempertahankan kelebihannya dan memperbaiki kelemahannya.

Optimasi parameter dengan algoritma evolusioner (GA, DE, PSO) tidak dipakai. Label referensi dibuat dari ambang batas yang sama dengan rule base, sehingga tuning terhadap label itu hanya menyempitkan transisi fuzzy sampai model kembali menjadi aturan crisp (lihat Bagian 5).

| Kelemahan paper                                                              | Perbaikan                                                                                                                                                          |
| ---------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| MF "semakin tinggi semakin baik"; himpunan Good berada di luar rentang ideal | MF dua sisi dari ambang batas standar; titik silang μ = 0,5 tepat di ambang; partisi Ruspini                                                                       |
| Transisi lebih sempit dari akurasi sensor (pH 7,4-7,5)                       | Lebar transisi 3 × akurasi sensor, dibatasi jarak ke ambang tetangga (minimal 2 × akurasi)                                                                         |
| Rule base 68/256, salinitas hanya Medium/Good, banyak input tanpa output     | Rule base lengkap 256 aturan (logika worst-case), dicek kelengkapan, konsistensi, dan monotonisitas                                                                |
| Sisi output (himpunan output, konstanta, cut point) tidak dipublikasikan     | Semua parameter output Mamdani, Sugeno, dan Tsukamoto ditulis eksplisit; rumus Tsukamoto dan interpolasi diperbaiki                                                |
| Nilai tidak masuk akal (pH 2,8; suhu 0,5 °C) tetap diklasifikasikan          | Quality control: cek plausibilitas dan sensor macet; nilai rusak tidak diklasifikasikan                                                                            |
| Salinitas 0 diisi dengan interpolasi                                         | Salinitas 0 sepanjang sesi dianggap tidak terukur, bukan diinterpolasi; interpolasi hanya untuk celah pendek dalam satu sesi                                       |
| Evaluasi terhadap label ambang batas (sirkular), metrik weighted             | Evaluasi sifat model: coverage, kasus kewajaran, metrik per kelas dan macro, kesepakatan antarmetode, McNemar, CI block bootstrap per sesi, ketahanan noise sensor |

Yang dipertahankan dari paper: 4 input dan 4 kelas yang sama, ambang pakar (Section 2.3) setelah diperbaiki, perbandingan ketiga metode pada MF dan rule base yang identik, serta interpretabilitas (setiap output disertai derajat keanggotaan dan aturan yang aktif).

## 3. Deskripsi Singkat Dataset

| Variabel         | Satuan | Rentang di data                  | Rentang "Good" (standar) | Akurasi / resolusi sensor                   |
| ---------------- | ------ | -------------------------------- | ------------------------ | ------------------------------------------- |
| Oksigen terlarut | mg/L   | 4 - 7 (hanya bilangan bulat)     | ≥ 5                      | Resolusi data 1 mg/L; akurasi ±0,3 (asumsi) |
| pH               | -      | 0,78 - 10,62                     | 7,5 - 8,5                | ±0,1 (DFRobot pH sensor)                    |
| Suhu             | °C     | 16,0 - 34,6                      | 28 - 32                  | ±0,5 (DS18B20)                              |
| Salinitas        | ppt    | 0 - 44,3 (627 record bernilai 0) | 15 - 30                  | ±1,0 (asumsi)                               |

- **Kelas** : Very Bad, Bad, Medium, Good
- **Struktur data** : 19 sesi pengukuran pada 18 hari (WIB), sekitar 1 pembacaan per menit di dalam sesi. Tidak ada kolom kolam. Timestamp tercatat dalam UTC dan dikonversi ke WIB. Desimal memakai koma dan ada 5 kolom kosong di akhir.
- **Quality control** (aturan default, difinalkan di notebook data):
  1. Plausibilitas: pH di luar 4-11, suhu di luar 15-40 °C, atau DO di luar 0-20 mg/L ditolak. Hasilnya 153 record ditolak, semuanya pH < 4, termasuk pH 1,042 yang terbaca sama 31 kali berturut-turut dan pH 3,137 sebanyak 22 kali.
  2. Sensor macet: 10 atau lebih nilai pH identik berturut-turut dalam satu sesi ditolak.
  3. Salinitas 0: diinterpolasi linear hanya jika celahnya ≤ 3 pembacaan di dalam satu sesi. Selain itu salinitas dianggap tidak terukur (554 record; 10 dari 19 sesi bernilai 0 dari awal sampai akhir sesi).
  - Hasil: 287 record lolos QC (dari 6 sesi), 0 diimputasi, 554 tanpa salinitas, 153 ditolak.
- **Label standar** : kelas terburuk (worst-case) dari keempat parameter menurut ambang Section 2.3 yang sudah diperbaiki: tumpang-tindih pH 7,0-7,5 dipecah di 7,2, celah pH 9,5-10 menjadi Very Bad, dan DO Good menjadi ≥ 5 mg/L.
- **Split** : tidak ada data latih. FIS disusun dari pengetahuan pakar dan tidak di-fit ke data, sehingga seluruh record yang lolos QC menjadi data uji. Confidence interval dihitung dengan block bootstrap per sesi.

| Kelas    | Semua record (994) | Lolos QC (287) |
| -------- | ------------------ | -------------- |
| Very Bad | 857 (86,2%)        | 150 (52,3%)    |
| Bad      | 137 (13,8%)        | 137 (47,7%)    |
| Medium   | 0                  | 0              |
| Good     | 0                  | 0              |

Data asli tidak memuat kelas Medium dan Good menurut standar paper sendiri. Kelas Medium dan Good diuji lewat kasus kewajaran dan grid pemeriksaan model (bukan dataset). Kelas Medium juga muncul di dataset eksternal (Bagian 3.1).

### 3.1 Dataset Eksternal (Validasi)

Menanggapi masukan bahwa data lolos QC sedikit, ditambahkan satu dataset publik sebagai validasi eksternal. Pencarian di Kaggle, Mendeley Data, Zenodo, Data in Brief, dan GitHub hanya menemukan satu dataset tambak udang asli (bukan sintetis) yang memuat keempat parameter.

- **Sumber** : Wahyu, D. A. S. Utami, M. D. Suwarsini, H. Albasri, M. H. Abualreesh, S. Triharyuni (2026). _Data and R code for: Genus-level Chlorophyta succession in intensive Penaeus vannamei ponds_. Zenodo. [https://zenodo.org/records/24384619](https://zenodo.org/records/24384619), doi:10.5281/zenodo.24384619. Lisensi data CC BY 4.0.
- **File** : `data/raw/Zenodo 24384619 Lombok vannamei_water_quality.csv` (dipakai kolom suhu, salinitas, DO, pH pagi, dan pH sore). Hasil QC: `data/processed/lombok_qc.csv`, dibuat dengan `build_lombok_qc()` di `src/data_qc.py`.
- **Struktur data** : 4 tambak vannamei intensif komersial di Lombok Utara (A11-A14), Juni sampai Oktober 2025, sampling mingguan (16 minggu per kolam), 64 record. Suhu, salinitas, dan DO diukur in situ dengan YSI ProDSS.
- **pH** : file memuat pH pagi (07:30-08:00) dan sore (17:00-18:00), sedangkan DO dan suhu hanya diukur sekali per minggu. Dipakai rata-rata pH pagi dan sore sebagai pH harian representatif; pH pagi dan sore saja dipakai sebagai uji sensitivitas. Record tidak dipecah menjadi dua.
- **Quality control** : hanya cek plausibilitas (aturan 1 di atas). Cek sensor macet dan imputasi salinitas tidak dipakai karena data bukan deret sensor per menit dan tidak ada salinitas 0. Hasil: 64/64 record lolos QC.
- **Session** : diisi ID kolam, sehingga confidence interval dihitung dengan block bootstrap per kolam.
- **Ambang D3 tidak diubah.**

| Variabel         | Satuan | Rentang di data Lombok    | Rentang "Good" (standar) |
| ---------------- | ------ | ------------------------- | ------------------------ |
| Oksigen terlarut | mg/L   | 3,29 - 4,82               | ≥ 5                      |
| pH (rata-rata)   | -      | 7,4 - 8,8                 | 7,5 - 8,5                |
| Suhu             | °C     | 27,8 - 31,8               | 28 - 32                  |
| Salinitas        | ppt    | 33 - 38                   | 15 - 30                  |

| Kelas    | pH rata-rata (default) | pH pagi | pH sore |
| -------- | ---------------------- | ------- | ------- |
| Very Bad | 0                      | 0       | 0       |
| Bad      | 47 (73,4%)             | 47      | 50      |
| Medium   | 17 (26,6%)             | 17      | 14      |
| Good     | 0                      | 0       | 0       |

Catatan: dataset ini menambah variasi kelas (Medium), bukan volume. Kelas Good tetap kosong karena DO selalu < 5 mg/L dan salinitas > 30 ppt. Salinitas 33-38 ppt membuat sebagian besar record berlabel Bad, padahal tambak ini adalah tambak komersial berbasis air laut yang berproduksi; hal ini menjadi bahan pembahasan tentang ketatnya ambang salinitas paper.

## 4. Rencana Metode

### 4.1 Model yang Dicoba

Model dipilih berdasarkan paper _Web-Based Smart Aquaculture: Comparative Analysis of Mamdani, Sugeno, and Tsukamoto Fuzzy Inference Systems for Shrimp Pond Water Quality Assessment_:

1. FIS Mamdani (AND = min, implikasi min, agregasi max, defuzzifikasi centroid)
2. FIS Sugeno orde nol (konsekuen = titik tengah kelas 12,5 / 37,5 / 62,5 / 87,5, rata-rata berbobot)
3. FIS Tsukamoto (fungsi keanggotaan output monoton, z = μ⁻¹(α), rata-rata berbobot)

Ketiganya memakai MF dan rule base 256 aturan yang sama, dengan output berupa indeks kualitas air 0-100 yang dipotong menjadi 4 kelas (cut point 25 / 50 / 75), disertai derajat keanggotaan dan aturan yang aktif.

Pembanding:

4. FIS versi paper (MF Gambar 2-5 dan 68 aturan Tabel 2), dengan sisi output yang sama supaya perbedaan hanya berasal dari MF dan rule base
5. Crisp standard rule (ambang batas tanpa fuzzy)

Tidak dipakai: optimasi evolusioner (GA, DE, PSO) dan data sintetis. Decision Tree dan Logistic Regression hanya ditambahkan jika label pakar independen berhasil diperoleh, karena jika dilatih pada label standar keduanya hanya meniru ambang batas.

### 4.2 Desain Sistem (for Flowchart)

```text
Data asli (994 record: timestamp, DO, pH, suhu, salinitas)
    -> Load & seleksi atribut (desimal koma, buang kolom kosong, UTC -> WIB, ID sesi)
    -> Quality control (plausibilitas, sensor macet, salinitas 0 -> tidak terukur)
    -> Pelabelan standar (ambang Section 2.3 yang diperbaiki, worst-case)
    -> 1. Fuzzifikasi (MF dua sisi, partisi Ruspini, μ = 0,5 tepat di ambang)
    -> 2. Evaluasi aturan (256 aturan worst-case, AND = min -> kekuatan α tiap aturan)
    -> 3. Implikasi (Mamdani: potong himpunan output di α | Sugeno: konstanta | Tsukamoto: z = μ⁻¹(α))
    -> 4. Agregasi (Mamdani: max | Sugeno & Tsukamoto: kumpulan pasangan (α, z))
    -> 5. Defuzzifikasi (Mamdani: centroid | Sugeno & Tsukamoto: Σ α·z / Σ α)
    -> 6. Klasifikasi (indeks 0-100 -> cut point 25/50/75 -> kelas + derajat keanggotaan + aturan aktif)
    -> Evaluasi (coverage, kasus kewajaran, metrik per kelas, McNemar, CI bootstrap per sesi, noise sensor)
    -> Perbandingan metode, export model (JSON) untuk dashboard, kesimpulan
```

[Gambar Flowchart]

### 4.3 Skenario Uji Coba

| Skenario | Deskripsi                                                                                                                     |
| -------- | ----------------------------------------------------------------------------------------------------------------------------- |
| 1        | Audit dan reproduksi FIS versi paper: pemeriksaan rule base, kasus kewajaran, reproduksi Tabel 4, coverage pada data asli     |
| 2        | Audit data dan quality control: kecocokan data dengan deskripsi paper, perbandingan interpolasi ala paper dengan QC kami      |
| 3        | FIS yang diperbaiki (Mamdani, Sugeno, Tsukamoto) dan pemeriksaan otomatis rule base                                           |
| 4        | Evaluasi dan perbandingan: FIS diperbaiki vs FIS paper vs crisp rule, antarmetode, uji McNemar, CI                            |
| 5        | Ketahanan terhadap noise sensor dan sensitivitas desain (lebar transisi, cut point, defuzzifikasi vs kelas dengan α terbesar) |

### 4.4 Metrik Evaluasi

- Coverage (persentase input yang menghasilkan output)
- Kesesuaian dengan label standar: akurasi, precision, recall, dan F1 per kelas dan macro (untuk kelas yang ada di data)
- Confusion matrix
- Kesepakatan antarmetode (persentase record dengan kelas sama) dan uji McNemar
- 95% confidence interval dengan block bootstrap per sesi
- Ketahanan terhadap noise: class flip rate, rata-rata |Δ indeks|, dan persentase lonjakan indeks ≥ 20 poin
- Pemeriksaan rule base: kombinasi yang tercakup, pelanggaran monotonisitas, persentase titik grid tanpa output, dan kasus kewajaran (sanity cases)

## 5. Hasil Uji Coba Awal (Data Asli)

Angka di bawah berasal dari skrip pengecekan awal yang belum masuk repo. Setiap angka harus direproduksi oleh notebook skenario terkait.

| Pemeriksaan                                                       | FIS paper | FIS diperbaiki |
| ----------------------------------------------------------------- | --------- | -------------- |
| Kombinasi aturan yang tercakup                                    | 68/256    | 256/256        |
| Pelanggaran monotonisitas                                         | 4         | 0              |
| Titik grid tanpa output (21 titik per variabel, 194.481 titik)    | 47,6%     | 0%             |
| Kasus kewajaran yang lolos (7 kasus)                              | 2/7       | 7/7            |
| Data asli: record tanpa aturan aktif (semua 994 record, tanpa QC) | 93,0%     | 0%             |
| Data lolos QC (287): coverage                                     | 18,1%     | 100%           |

Grid pemeriksaan: DO 2-10 mg/L, pH 6,5-9,5, suhu 24-34 °C, salinitas 0-35 ppt.

| Sistem (287 record lolos QC)            | Coverage | Kesesuaian dengan label standar | Prediksi                                        |
| --------------------------------------- | -------- | ------------------------------- | ----------------------------------------------- |
| FIS versi paper (ketiga metode identik) | 18,1%    | 9,8%                            | 21 Very Bad, 22 Bad, 9 Medium, 235 tanpa output |
| FIS diperbaiki - Mamdani                | 100%     | 96,9%                           | 141 Very Bad, 146 Bad                           |
| FIS diperbaiki - Sugeno                 | 100%     | 89,9%                           | 179 Very Bad, 108 Bad                           |
| FIS diperbaiki - Tsukamoto              | 100%     | 88,9%                           | 118 Very Bad, 169 Bad                           |

- Semua ketidaksesuaian FIS diperbaiki dengan label standar (Mamdani 9, Sugeno 29, Tsukamoto 32 record) terjadi pada record yang salah satu inputnya berada di pita transisi fuzzy. Jika lebar transisi dibuat 0, kesesuaian Mamdani menjadi 100% karena model kembali menjadi crisp rule. Inilah alasan optimasi terhadap label standar tidak dipakai.
- Kesepakatan antarmetode FIS diperbaiki: Mamdani-Sugeno 86,8%, Mamdani-Tsukamoto 92,0%, Sugeno-Tsukamoto 78,7%. Di paper, Sugeno dan Tsukamoto memberi metrik identik tanpa penjelasan.
- DO tercatat sebagai bilangan bulat, sehingga 60,6% record lolos QC bernilai tepat 4 atau 5 mg/L, yaitu tepat di ambang (μ = 0,5).
- Catatan: data asli setelah QC hanya berisi kelas Very Bad dan Bad dari 6 sesi, sehingga angka di atas belum menjadi bukti performa untuk kelas Medium dan Good.

# Source

- Dataset : Data sensor kualitas air tambak udang program Pengmas 2024 (994 record), `data/Data Sampling Pengmas 2024_bulan 5-12 - Sheet1.csv`. Asal dan periode data perlu dikonfirmasi karena berbeda dengan deskripsi paper.
- Dataset eksternal (validasi) : Data kualitas air 4 tambak vannamei intensif, Lombok Utara, Juni-Oktober 2025 (64 record), Wahyu dkk. (2026), Zenodo, [https://zenodo.org/records/24384619](https://zenodo.org/records/24384619), doi:10.5281/zenodo.24384619, CC BY 4.0.

- Paper :

1. Web-Based Smart Aquaculture: Comparative Analysis of Mamdani, Sugeno, and Tsukamoto Fuzzy Inference Systems for Shrimp Pond Water Quality Assessment (Santi, A. Fariza, A. I. Gunawan, J-TIT Vol. 13 No. 1, 2026)
   10.25047/jtit.v13i1.493
2. Peraturan Menteri Kelautan dan Perikanan No. 75/PERMEN-KP/2016 tentang Pedoman Umum Pembesaran Udang Windu dan Udang Vaname
   https://peraturan.bpk.go.id/Download/151147/Permen%20KKP%20Nomor%2075%20Tahun%202016.pdf
3. The Concentration and Isotopic Fractionation of Oxygen Dissolved in Freshwater and Seawater in Equilibrium with the Atmosphere (Benson & Krause, Limnology and Oceanography, 1984)
   10.4319/lo.1984.29.3.0620
