# Proposal Final Project

## 1. Judul, Anggota, dan Dataset

- **Judul** : Penilaian Kualitas Air Tambak Udang Menggunakan Fuzzy Inference System (Mamdani, Sugeno, Tsukamoto): Re-implementasi, Perbaikan, dan Optimasi dengan Algoritma Evolusioner
- **Anggota** :

1. Maria Putu Evelyne Corena Puryatma - 5054251011
2. Rafa Rizki Aira Swala - 5054251017
3. Dinnetza Araafya Yudetti - 5054251018
4. A. Toriq azhar - 5054251047
5. Kadek Nathania Gavrila Astika - 5054251050

- **Dataset** : Data kualitas air tambak udang dengan 4 parameter (DO, pH, suhu, salinitas). Data asli paper (994 record dari tambak Keputih, Sukolilo, Surabaya, Desember 2024 - April 2025) tidak dipublikasikan, sehingga uji coba awal memakai **data sintetis** dari simulator tambak (5.400 record) yang meniru kondisi pada paper. Data asli dapat dipakai jika diperoleh dari penulis.

## 2. Latar Belakang Singkat

Indonesia adalah salah satu produsen udang terbesar, dan udang vaname menjadi komoditas utama budidaya tambak. Masalah terbesar dalam pengelolaan tambak adalah kualitas air yang terus berubah: oksigen terlarut (DO) dan pH naik-turun setiap hari mengikuti fotosintesis fitoplankton, sedangkan hujan menurunkan suhu dan salinitas. Batas antara air "baik" dan "buruk" juga tidak tegas, sehingga fuzzy logic cocok dipakai untuk menilai kualitas air secara linguistik dan mudah dipahami petambak.

Paper acuan (Santi dkk., 2026) membandingkan FIS Mamdani, Sugeno, dan Tsukamoto untuk klasifikasi kualitas air tambak udang dan menyimpulkan Mamdani paling konsisten (akurasi 0,800). Hasil review kritis kami menemukan bahwa model yang dipublikasikan bertentangan dengan standar paper itu sendiri: kolam yang ideal menurut Tabel 1 diklasifikasikan "Bad", kolam berbahaya diklasifikasikan "Good", rule base hanya mencakup 68 dari 256 kombinasi, Tabel 4 tidak dapat direproduksi, dan evaluasinya bersifat sirkular karena label "pakar" dibuat dari ambang batas yang sama. Karena itu, project ini me-re-implementasi paper tersebut dengan mempertahankan kelebihannya, memperbaiki kelemahannya, dan menguji apakah optimasi diperlukan.

| Kelemahan paper                                                              | Perbaikan                                                                                           |
| ---------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------- |
| MF "semakin tinggi semakin baik"; himpunan Good berada di luar rentang ideal | MF dua sisi dari ambang batas standar; titik silang μ = 0,5 tepat di ambang; partisi Ruspini        |
| Transisi lebih sempit dari akurasi sensor (pH 7,4-7,5)                       | Lebar transisi minimal 3 × akurasi sensor                                                           |
| Rule base 68/256, salinitas hanya Medium/Good, banyak input tanpa output     | Rule base lengkap 256 aturan (logika worst-case), dicek kelengkapan, konsistensi, dan monotonisitas |
| Sisi output (himpunan output, konstanta, cut point) tidak dipublikasikan     | Semua parameter output Mamdani, Sugeno, dan Tsukamoto ditulis eksplisit                             |
| Nilai tidak masuk akal (pH 2,8; suhu 0,5 °C) tetap diklasifikasikan          | Quality control: cek plausibilitas, sensor macet, dan dropout; nilai rusak tidak diklasifikasikan   |
| Evaluasi terhadap label ambang batas (sirkular), metrik weighted             | Label independen, metrik macro, confusion matrix, uji McNemar, confidence interval block bootstrap  |

Yang dipertahankan dari paper: 4 input dan 4 kelas yang sama, ambang batas pakar (Section 2.3), perbandingan ketiga metode pada MF dan rule base yang identik, serta interpretabilitas (setiap output disertai derajat keanggotaan dan aturan yang aktif).

## 3. Deskripsi Singkat Dataset

| Variabel         | Satuan | Rentang "Good" (standar) | Akurasi sensor           |
| ---------------- | ------ | ------------------------ | ------------------------ |
| Oksigen terlarut | mg/L   | ≥ 5                      | ±0,3 (asumsi)            |
| pH               | -      | 7,5 - 8,5                | ±0,1 (DFRobot pH sensor) |
| Suhu             | °C     | 28 - 32                  | ±0,5 (DS18B20)           |
| Salinitas        | ppt    | 15 - 30                  | ±1,0 (asumsi)            |

- **Kelas** : Very Bad, Bad, Medium, Good
- **Data sintetis** : 6 kolam × 150 hari × 6 pembacaan per hari (setiap 4 jam) = 5.400 record. Simulator meniru siklus harian DO dan pH, aerasi malam, hujan, kematian massal alga (algal crash), sensor noise, serta kerusakan sensor seperti pada paper (salinitas terbaca 0, DO macet di 30 mg/L, pH 2,8, suhu 0,5 °C).
- **Preprocessing** : 43 dropout salinitas diimputasi dengan interpolasi linear, 17 record rusak dikeluarkan, sehingga 5.383 record dipakai.
- **Split** : berdasarkan waktu per kolam, train = hari 0-104 (3.764 record), test = hari 105-149 (1.619 record).
- **Label** :
  1. Label standar: kelas worst-case dari ambang batas Section 2.3 (sudah diperbaiki).
  2. Label panel pakar (simulasi): 3 pakar dengan rentang toleransi masing-masing, Fleiss' κ = 0,639. Kesesuaian dengan label standar 71,9%.

| Kelas    | Label standar | Label panel pakar |
| -------- | ------------- | ----------------- |
| Very Bad | 6,7%          | 9,9%              |
| Bad      | 20,0%         | 14,7%             |
| Medium   | 40,0%         | 25,2%             |
| Good     | 33,3%         | 50,2%             |

## 4. Rencana Metode

### 4.1 Model yang Dicoba

Model dipilih berdasarkan paper _Web-Based Smart Aquaculture: Comparative Analysis of Mamdani, Sugeno, and Tsukamoto Fuzzy Inference Systems for Shrimp Pond Water Quality Assessment_:

1. FIS Mamdani (implikasi min, agregasi max, defuzzifikasi centroid)
2. FIS Sugeno orde nol (output tiap aturan = titik tengah kelas)
3. FIS Tsukamoto (fungsi keanggotaan output monoton)

Ketiganya memakai MF dan rule base yang sama, dengan output berupa indeks kualitas air 0-100 yang dipotong menjadi 4 kelas.

Pembanding:

4. FIS versi paper (MF Gambar 2-5 dan 68 aturan Tabel 2)
5. Crisp standard rule (ambang batas tanpa fuzzy)
6. Decision Tree (baseline)
7. Logistic Regression (baseline)

Algoritma optimasi yang dibandingkan: Genetic Algorithm (GA), Differential Evolution (DE), Particle Swarm Optimization (PSO), dan Random Search sebagai batas bawah.

### 4.2 Desain Sistem (for Flowchart)

```text
Data kualitas air (DO, pH, suhu, salinitas)
    -> Quality control (plausibilitas, sensor macet, dropout salinitas)
    -> Imputasi dropout (interpolasi linear)
    -> Pelabelan (label standar dan label panel pakar)
    -> Split data berdasarkan waktu (train : test = [70 : 30])
    -> Fuzzifikasi (MF dua sisi, partisi Ruspini)
    -> Rule base lengkap (256 aturan) + cek kelengkapan, konsistensi, monotonisitas
    -> Inferensi (Mamdani, Sugeno, Tsukamoto) -> indeks 0-100 -> kelas
    -> Optimasi (Tahap 1: ambang batas, Tahap 2: lebar transisi dan cut point) dengan GA / DE / PSO
    -> Evaluasi pada data test
    -> Perbandingan metode, export model (JSON) untuk dashboard, kesimpulan
```

[Gambar Flowchart]

### 4.3 Skenario Uji Coba

| Skenario | Deskripsi                                                                                          |
| -------- | -------------------------------------------------------------------------------------------------- |
| 1        | Reproduksi FIS versi paper (MF Gambar 2-5, 68 aturan Tabel 2) dan uji kasus kewajaran              |
| 2        | FIS yang diperbaiki tanpa tuning, dievaluasi terhadap label standar dan label panel pakar          |
| 3        | Tuning terhadap label standar (untuk membuktikan evaluasi sirkular)                                |
| 4        | Tahap 1: tuning 21 ambang batas, perbandingan GA / DE / PSO / Random Search (budget 2.500, 5 seed) |
| 5        | Tahap 2: tuning lebar transisi dan cut point untuk masing-masing metode                            |
| 6        | Perbandingan dengan crisp rule, Decision Tree, dan Logistic Regression                             |
| 7        | Uji ketahanan terhadap noise sensor (20 kali perturbasi per data)                                  |

### 4.4 Metrik Evaluasi

- Macro precision, macro recall, macro F1, dan akurasi
- Coverage (persentase input yang menghasilkan output)
- Confusion matrix
- Uji McNemar (perbandingan berpasangan antar metode)
- 95% confidence interval dengan block bootstrap per kolam-hari
- Fleiss' κ (kesepakatan antar pakar)
- Ketahanan terhadap noise: class flip rate, rata-rata |Δ indeks|, dan persentase lonjakan ≥ 20 poin
- Pemeriksaan rule base: kombinasi yang tercakup, pelanggaran monotonisitas, dan kasus kewajaran (sanity cases)

## 5. Hasil Uji Coba Awal (Data Sintetis)

| Pemeriksaan                    | Paper (as published) | Re-implementasi |
| ------------------------------ | -------------------- | --------------- |
| Kombinasi aturan yang tercakup | 68/256               | 256/256         |
| Pelanggaran monotonisitas      | 4                    | 0               |
| Titik grid tanpa output        | 56,5%                | 0%              |
| Kasus kewajaran yang lolos     | 1/7                  | 7/7             |

| Sistem (data test, label panel pakar)   | Macro F1 | 95% CI         |
| --------------------------------------- | -------- | -------------- |
| FIS versi paper - Mamdani               | 0,282    | [0,264; 0,297] |
| Crisp standard rule                     | 0,699    | [0,669; 0,722] |
| FIS diperbaiki tanpa tuning - Mamdani   | 0,670    | [0,639; 0,694] |
| FIS diperbaiki tanpa tuning - Sugeno    | 0,693    | [0,666; 0,716] |
| FIS diperbaiki tanpa tuning - Tsukamoto | 0,611    | [0,586; 0,636] |
| FIS tuned - Mamdani                     | 0,908    | [0,894; 0,922] |
| FIS tuned - Sugeno                      | 0,904    | [0,888; 0,920] |
| FIS tuned - Tsukamoto                   | 0,906    | [0,891; 0,922] |
| Decision Tree                           | 0,900    | [0,883; 0,916] |
| Logistic Regression                     | 0,872    | [0,852; 0,891] |

- Tuning terhadap label standar menghasilkan F1 = 1,000, artinya model hanya kembali menjadi crisp rule. Optimasi baru bermakna jika ada label independen.
- Perbandingan optimizer (macro F1 data test, rata-rata 5 seed): GA 0,912, DE 0,907, PSO 0,903, Random Search 0,855. Ketiga algoritma evolusioner hanya berbeda sekitar 1 poin.
- Ambang batas hasil tuning mendekati batas tersembunyi para pakar simulasi, misalnya batas DO Medium/Good 5,15 mg/L (pakar 5,08) dan batas salinitas Medium/Good 11,8 ppt (pakar 11,5).
- Setelah tuning, Mamdani, Sugeno, dan Tsukamoto tidak berbeda signifikan (uji McNemar p ≥ 0,76).
- Catatan: data dan panel pakar masih simulasi, sehingga angka di atas menunjukkan bahwa pipeline bekerja, belum menjadi bukti untuk tambak nyata.

# Source

- Dataset : Data sintetis dari simulator tambak (dibuat dalam notebook project). Data asli paper (994 record, tambak Keputih, Surabaya) tidak tersedia secara publik.

- Paper :

1. Web-Based Smart Aquaculture: Comparative Analysis of Mamdani, Sugeno, and Tsukamoto Fuzzy Inference Systems for Shrimp Pond Water Quality Assessment (Santi, A. Fariza, A. I. Gunawan, J-TIT Vol. 13 No. 1, 2026)
   10.25047/jtit.v13i1.493
2. Peraturan Menteri Kelautan dan Perikanan No. 75/PERMEN-KP/2016 tentang Pedoman Umum Pembesaran Udang Windu dan Udang Vaname
   https://peraturan.bpk.go.id/Download/151147/Permen%20KKP%20Nomor%2075%20Tahun%202016.pdf
3. The Concentration and Isotopic Fractionation of Oxygen Dissolved in Freshwater and Seawater in Equilibrium with the Atmosphere (Benson & Krause, Limnology and Oceanography, 1984)
   10.4319/lo.1984.29.3.0620
