# S5 — Ketahanan Noise dan Sensitivitas Desain

## Status

Eksperimen S5 sudah dijalankan dari awal sampai akhir pada data QC resmi. Notebook S5 berhasil dieksekusi semua sel; tabel hasil memuat 78 baris dan ketiga grafik wajib sudah dibuat.

## Rancangan eksperimen

- Data: 287 record lolos QC dari 6 sesi.
- Noise: 20 perturbasi per record, seed 42; Gaussian dengan skala akurasi sensor dan varian DO uniform ±0,5.
- Sistem: crisp, 3 metode FIS paper, dan 3 metode FIS yang diperbaiki.
- Metrik: flip rate kelas, rata-rata |Δ indeks|, persentase lonjakan ≥20 poin, coverage, serta CI bootstrap per sesi.
- Sensitivitas: lebar transisi `mult` = 0/0,5/1/2/3; lima kombinasi pergeseran cut point; dua alternatif sisi output; defuzzify-threshold vs class_argmax pada data QC dan grid 194.481 titik.

## Hasil utama — noise Gaussian

| Sistem | Flip rate | Mean |Δ indeks| | Coverage |
|---|---:|---:|---:|
| Crisp | 15,10% | 3,78 | 100% |
| FIS diperbaiki — Mamdani | 14,72% | 3,48 | 100% |
| FIS diperbaiki — Sugeno | 12,06% | 3,24 | 100% |
| FIS diperbaiki — Tsukamoto | 10,54% | 3,86 | 100% |
| FIS paper — Mamdani | 4,44% | 2,37 | 18,12% |
| FIS paper — Sugeno | 4,63% | 2,45 | 18,12% |
| FIS paper — Tsukamoto | 4,93% | 2,64 | 18,12% |

Flip rate FIS paper tidak boleh dibaca sebagai bukti ketahanan lebih baik: model hanya menghasilkan output pada 18,12% data QC. Untuk FIS paper, perubahan indeks dihitung hanya pada pasangan prediksi yang menghasilkan output sebelum dan sesudah noise. Coverage dan jumlah pasangan valid ikut dicatat.

CI 95% dihitung dengan bootstrap per sesi (1.000 resample, seed 42). Contohnya, CI flip rate crisp adalah 2,11–20,42%; lebar interval mencerminkan hanya ada enam sesi pengukuran.

## Sensitivitas desain

- Pada `mult=0`, ketiga FIS yang diperbaiki kembali ke aturan crisp: kesesuaian label 100% dan flip rate sekitar 15,10%. Ini menegaskan bahwa label standar bukan label independen untuk tuning.
- Pada `mult=3`, flip rate fixed FIS adalah 14,72% (Mamdani), 12,06% (Sugeno), dan 10,54% (Tsukamoto). Mengubah cut point ±5 dapat mengubah urutan metode di keluarga fixed maupun paper.
- Mengubah asumsi sisi output mengubah hasil: flip rate Sugeno-centroid 12,04%; Tsukamoto dengan arah Bad/Medium dibalik 14,22%, dibandingkan 12,06% dan 10,54% pada konfigurasi baku masing-masing.
- Persetujuan defuzzify-threshold vs class_argmax pada fixed FIS di data QC: 96,86% (Mamdani), 89,90% (Sugeno), dan 88,85% (Tsukamoto). Pada grid, persetujuannya 89,60%, 94,45%, dan 84,65%. FIS paper dibandingkan hanya pada area yang keduanya menghasilkan output; jumlah titik valid dan coverage dilaporkan.

## Interpretasi dan batasan

Pada data QC ini, ketiga fixed FIS memiliki flip rate lebih rendah daripada crisp; Tsukamoto paling rendah, tetapi mean |Δ indeks|-nya bukan yang terkecil. Pilihan metode terbaik bergantung pada metrik, lebar transisi, dan asumsi sisi output. Hasil ini mengukur respons terhadap noise simulasi sesuai asumsi akurasi sensor, bukan gangguan sensor aktual, dan kesesuaian label bukan validasi terhadap label pakar independen.

## Artefak

- Notebook tereksekusi: `notebooks/S5_noise_sensitivitas.ipynb`
- Tabel D11: `results/results_s5.csv`
- Grafik: `results/figures/s5_flip_rate.png`, `s5_trade_off_lebar.png`, `s5_sensitivitas_cut.png`
