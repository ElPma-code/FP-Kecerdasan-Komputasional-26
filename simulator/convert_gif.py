"""Konversi GIF udang -> frame PNG untuk simulator Shrimp Huzz.

Pygame TIDAK bisa memutar GIF langsung (pygame.image.load hanya membaca frame pertama).
Skrip ini memecah setiap GIF di simulator/assets/ menjadi frame PNG berurutan yang
dibaca oleh simulator.animation.load_frame_sequence().

PEMAKAIAN
---------
1. Taruh GIF udangmu di simulator/assets/ dengan nama sesuai state:
       shrimp_happy.gif
       shrimp_mid.gif
       shrimp_mad.gif
       shrimp_dead.gif
   (nama file HARUS diawali 'shrimp_' lalu salah satu state: happy/mid/mad/dead)

2. Jalankan dari root repo:
       python -m simulator.convert_gif
   atau:
       python simulator/convert_gif.py

3. Skrip menghasilkan:
       simulator/assets/shrimp_happy_0.png
       simulator/assets/shrimp_happy_1.png
       ...
   GIF aslinya TIDAK dihapus (boleh disimpan sebagai sumber).

OPSI
----
    python -m simulator.convert_gif --dir <folder>     # folder aset lain
    python -m simulator.convert_gif --max-frames 12    # batasi jumlah frame
    python -m simulator.convert_gif --overwrite        # timpa PNG yang sudah ada
    python -m simulator.convert_gif --delete-gif       # hapus GIF setelah konversi

Butuh Pillow:  pip install pillow
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

# State udang yang valid (harus sinkron dengan simulator/main.py SHRIMP_STATES).
VALID_STATES = ('happy', 'mid', 'mad', 'dead')

# Folder aset default (relatif terhadap file ini).
DEFAULT_ASSETS_DIR = Path(__file__).resolve().parent / "assets"


def _import_pillow():
    """Import Pillow dengan pesan error yang jelas bila belum terpasang."""
    try:
        from PIL import Image  # noqa: F401
        return Image
    except ImportError:
        sys.exit(
            "ERROR: Pillow belum terpasang.\n"
            "Pasang dulu dengan:  pip install pillow\n"
            "lalu jalankan ulang skrip ini."
        )


def parse_state(gif_path):
    """Ambil state dari nama file GIF.

    Nama harus 'shrimp_<state>.gif' dengan <state> salah satu dari VALID_STATES.
    Return state (str) atau None bila nama tidak valid.
    """
    stem = gif_path.stem.lower()  # mis. 'shrimp_happy'
    if not stem.startswith('shrimp_'):
        return None
    state = stem[len('shrimp_'):]
    return state if state in VALID_STATES else None


def convert_gif(gif_path, assets_dir, max_frames=None, overwrite=False):
    """Pecah satu GIF menjadi frame PNG berurutan.

    Output: {assets_dir}/shrimp_<state>_0.png, _1.png, ...

    Return (state, n_frames_written) atau None bila nama tidak valid / dilewati.
    """
    Image = _import_pillow()

    state = parse_state(gif_path)
    if state is None:
        print(f"  [lewati] {gif_path.name}: nama harus 'shrimp_<state>.gif' "
              f"dengan state salah satu dari {VALID_STATES}")
        return None

    try:
        im = Image.open(gif_path)
    except Exception as exc:  # noqa: BLE001
        print(f"  [gagal] {gif_path.name}: tidak bisa dibuka ({exc})")
        return None

    n_total = getattr(im, 'n_frames', 1)
    n = n_total if max_frames is None else min(n_total, max_frames)

    written = 0
    for i in range(n):
        out_path = assets_dir / f"shrimp_{state}_{i}.png"
        if out_path.exists() and not overwrite:
            print(f"  [ada] {out_path.name} sudah ada (pakai --overwrite untuk menimpa)")
            written += 1
            continue
        try:
            im.seek(i)
            frame = im.convert("RGBA")
            frame.save(out_path)
            written += 1
        except Exception as exc:  # noqa: BLE001
            print(f"  [gagal] frame {i} dari {gif_path.name}: {exc}")
            break

    print(f"  [ok] {gif_path.name} -> {written} frame PNG (state='{state}')")
    return state, written


def convert_all(assets_dir=None, max_frames=None, overwrite=False, delete_gif=False):
    """Konversi semua *.gif di assets_dir. Return dict {state: n_frames}."""
    assets_dir = Path(assets_dir) if assets_dir else DEFAULT_ASSETS_DIR
    if not assets_dir.is_dir():
        sys.exit(f"ERROR: folder aset tidak ditemukan: {assets_dir}")

    gifs = sorted(assets_dir.glob("*.gif"))
    if not gifs:
        print(f"Tidak ada file .gif di {assets_dir}")
        print("Taruh GIF dengan nama shrimp_happy.gif / shrimp_mid.gif / "
              "shrimp_mad.gif / shrimp_dead.gif lalu jalankan lagi.")
        return {}

    print(f"Memproses {len(gifs)} GIF di {assets_dir} ...")
    results = {}
    for gif in gifs:
        res = convert_gif(gif, assets_dir, max_frames=max_frames, overwrite=overwrite)
        if res is not None:
            state, n = res
            results[state] = n
            if delete_gif:
                try:
                    gif.unlink()
                    print(f"  [hapus] {gif.name}")
                except Exception as exc:  # noqa: BLE001
                    print(f"  [gagal hapus] {gif.name}: {exc}")

    print("\nRingkasan:")
    for state in VALID_STATES:
        if state in results:
            print(f"  shrimp_{state}: {results[state]} frame")
        else:
            print(f"  shrimp_{state}: (tidak ada GIF)")
    return results


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Konversi GIF udang -> frame PNG untuk simulator Shrimp Huzz.")
    parser.add_argument('--dir', default=None,
                        help="folder aset (default: simulator/assets)")
    parser.add_argument('--max-frames', type=int, default=None,
                        help="batasi jumlah frame per GIF")
    parser.add_argument('--overwrite', action='store_true',
                        help="timpa PNG yang sudah ada")
    parser.add_argument('--delete-gif', action='store_true',
                        help="hapus GIF sumber setelah konversi berhasil")
    args = parser.parse_args(argv)

    convert_all(assets_dir=args.dir, max_frames=args.max_frames,
                overwrite=args.overwrite, delete_gif=args.delete_gif)


if __name__ == '__main__':
    main()
