# Aset Gambar — Shrimp Huzz

Taruh file gambar udang & UI di folder ini. Nama file HARUS persis seperti di bawah
(loader mencari nama ini). Kalau file tidak ada, simulator otomatis memakai gambar
prototipe programatik (tidak crash).

## 4 STATE UDANG

Simulator mendukung 4 kondisi udang. Tiap state bisa berupa:

### A. Satu gambar diam (paling gampang)
```
shrimp_happy.png     -> udang senang   (kualitas air Good)
shrimp_mid.png       -> udang biasa    (kualitas air Medium)
shrimp_mad.png       -> udang marah    (kualitas air Bad)
shrimp_dead.png      -> udang mati     (kualitas air Very Bad)
```

### B. Animasi frame PNG berurutan (GIF yang sudah dipecah)
```
shrimp_happy_0.png, shrimp_happy_1.png, shrimp_happy_2.png, ...
shrimp_mid_0.png,   shrimp_mid_1.png,   ...
shrimp_mad_0.png,   ...
shrimp_dead_0.png,  ...
```
Loader memuat berurutan mulai dari `_0` sampai file berikutnya tidak ada.

### C. Sprite sheet (strip horizontal, N frame berdampingan)
```
shrimp_happy_sheet.png
shrimp_mid_sheet.png
shrimp_mad_sheet.png
shrimp_dead_sheet.png
```
Tiap frame diasumsikan persegi setinggi gambar (lebar total = N x tinggi).

> Prioritas loader: frame berurutan (B) > sprite sheet (C) > gambar diam (A) > prototipe.

## CARA PECAH GIF JADI PNG (sekali saja, di luar game)

Pakai Pillow:
```python
from PIL import Image
im = Image.open("udang_happy.gif")
for i in range(im.n_frames):
    im.seek(i)
    im.convert("RGBA").save(f"shrimp_happy_{i}.png")
```
Atau pakai situs seperti ezgif.com/split.

## ASET UI LAIN (opsional)
```
bg_aquarium.png      -> latar akuarium (560x470)
tablet_panel.png     -> panel tablet input (520x470)
button_normal.png    -> tombol normal (360x64)
button_hover.png     -> tombol saat hover (360x64)
pinata.png           -> pinata selebrasi (90x90)
```

## UKURAN
Udang di-scale otomatis ke 52x52 px (lihat SHRIMP_SIZE di simulator/app.py).
Gambar persegi (mis. 128x128) paling aman agar tidak gepeng.
