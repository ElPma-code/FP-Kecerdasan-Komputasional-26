"""Generator placeholder audio programatik untuk simulator.

Membuat file .wav sederhana memakai modul bawaan Python (`wave`, `math`,
`array`) — tanpa dependensi eksternal. Tujuannya agar UI punya suara saat
dikembangkan; nanti diganti file asli dari desainer.

Jalankan:
    python -m simulator.generate_audio
atau:
    python simulator/generate_audio.py
"""

from __future__ import annotations

import math
import os
import struct
import wave

from simulator import audio as A

# Parameter audio standar.
SAMPLE_RATE = 44100
SAMPLE_WIDTH = 2  # 16-bit PCM
CHANNELS = 1
MAX_AMP = 32767


# ---------------------------------------------------------------------------
# Utilitas pembangkit gelombang
# ---------------------------------------------------------------------------
def _envelope(i: int, n: int, attack: float = 0.02, release: float = 0.15) -> float:
    """Amplop sederhana (fade-in/out) agar tidak ada klik di awal/akhir."""
    t = i / max(1, n - 1)
    a = min(1.0, t / attack) if attack > 0 else 1.0
    r = min(1.0, (1.0 - t) / release) if release > 0 else 1.0
    return max(0.0, min(a, r))


def _tone(freq: float, dur: float, amp: float = 0.5,
          wave_type: str = "sine", attack: float = 0.02,
          release: float = 0.15) -> list[float]:
    """Hasilkan satu nada (list float -1..1) dengan frekuensi konstan."""
    n = int(SAMPLE_RATE * dur)
    out = []
    for i in range(n):
        t = i / SAMPLE_RATE
        phase = 2.0 * math.pi * freq * t
        if wave_type == "square":
            s = 1.0 if math.sin(phase) >= 0 else -1.0
        elif wave_type == "triangle":
            s = 2.0 / math.pi * math.asin(math.sin(phase))
        else:  # sine
            s = math.sin(phase)
        out.append(s * amp * _envelope(i, n, attack, release))
    return out


def _sweep(f0: float, f1: float, dur: float, amp: float = 0.5,
           wave_type: str = "sine", attack: float = 0.02,
           release: float = 0.15) -> list[float]:
    """Hasilkan nada dengan frekuensi berubah linear dari f0 ke f1."""
    n = int(SAMPLE_RATE * dur)
    out = []
    phase = 0.0
    for i in range(n):
        t = i / max(1, n - 1)
        freq = f0 + (f1 - f0) * t
        phase += 2.0 * math.pi * freq / SAMPLE_RATE
        if wave_type == "square":
            s = 1.0 if math.sin(phase) >= 0 else -1.0
        elif wave_type == "triangle":
            s = 2.0 / math.pi * math.asin(math.sin(phase))
        else:
            s = math.sin(phase)
        out.append(s * amp * _envelope(i, n, attack, release))
    return out


def _silence(dur: float) -> list[float]:
    return [0.0] * int(SAMPLE_RATE * dur)


def _concat(*parts: list[float]) -> list[float]:
    out: list[float] = []
    for p in parts:
        out.extend(p)
    return out


def _mix(a: list[float], b: list[float]) -> list[float]:
    """Campur dua sinyal (panjang mengikuti yang terpanjang)."""
    n = max(len(a), len(b))
    out = [0.0] * n
    for i in range(n):
        va = a[i] if i < len(a) else 0.0
        vb = b[i] if i < len(b) else 0.0
        out[i] = max(-1.0, min(1.0, va + vb))
    return out


# ---------------------------------------------------------------------------
# Penulis file WAV
# ---------------------------------------------------------------------------
def _write_wav(path: str, samples: list[float]) -> None:
    """Tulis list float (-1..1) ke file WAV 16-bit mono."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with wave.open(path, "w") as wf:
        wf.setnchannels(CHANNELS)
        wf.setsampwidth(SAMPLE_WIDTH)
        wf.setframerate(SAMPLE_RATE)
        frames = bytearray()
        for s in samples:
            v = int(max(-1.0, min(1.0, s)) * MAX_AMP)
            frames += struct.pack("<h", v)
        wf.writeframes(bytes(frames))


# ---------------------------------------------------------------------------
# Definisi tiap suara
# ---------------------------------------------------------------------------
def _bgm_theme() -> list[float]:
    """Melodi ringan berulang (loop) — nada ceria sederhana."""
    notes = [523.25, 659.25, 783.99, 659.25, 587.33, 698.46, 880.00, 698.46]
    seq: list[float] = []
    for f in notes:
        seq.extend(_tone(f, 0.28, amp=0.28, wave_type="triangle",
                         attack=0.05, release=0.25))
    return seq


def _amb_underwater() -> list[float]:
    """Ambience bawah air: drone frekuensi rendah + sedikit getaran."""
    base = _tone(110.0, 3.0, amp=0.18, wave_type="sine", attack=0.3, release=0.5)
    wobble = _sweep(140.0, 120.0, 3.0, amp=0.10, wave_type="sine",
                    attack=0.3, release=0.5)
    return _mix(base, wobble)


def _sfx_click() -> list[float]:
    """Klik pendek dan tajam."""
    return _tone(1200.0, 0.05, amp=0.5, wave_type="square",
                 attack=0.005, release=0.05)


def _sfx_hover() -> list[float]:
    """Hover: nada pendek lembut lebih tinggi dari klik."""
    return _tone(880.0, 0.04, amp=0.25, wave_type="sine",
                 attack=0.005, release=0.05)


def _sfx_slider() -> list[float]:
    """Geser slider: tik pendek."""
    return _tone(660.0, 0.03, amp=0.3, wave_type="triangle",
                 attack=0.005, release=0.04)


def _sfx_splash() -> list[float]:
    """Splash: 'blup' naik cepat."""
    return _sweep(300.0, 900.0, 0.25, amp=0.5, wave_type="sine",
                  attack=0.01, release=0.2)


def _sfx_analyzing() -> list[float]:
    """Analyzing: dua beep pendek berulang."""
    beep = _tone(700.0, 0.12, amp=0.35, wave_type="sine",
                 attack=0.01, release=0.1)
    return _concat(beep, _silence(0.08), beep)


def _sfx_result_good() -> list[float]:
    """Hasil Good: arpeggio NAIK ceria."""
    return _concat(
        _tone(523.25, 0.12, amp=0.4, wave_type="triangle", release=0.1),
        _tone(659.25, 0.12, amp=0.4, wave_type="triangle", release=0.1),
        _tone(783.99, 0.12, amp=0.4, wave_type="triangle", release=0.1),
        _tone(1046.50, 0.22, amp=0.45, wave_type="triangle", release=0.2),
    )


def _sfx_result_medium() -> list[float]:
    """Hasil Medium: dua nada datar netral."""
    return _concat(
        _tone(587.33, 0.15, amp=0.4, wave_type="sine", release=0.12),
        _tone(587.33, 0.20, amp=0.4, wave_type="sine", release=0.18),
    )


def _sfx_result_bad() -> list[float]:
    """Hasil Bad: nada TURUN."""
    return _sweep(600.0, 300.0, 0.45, amp=0.45, wave_type="triangle",
                  attack=0.02, release=0.25)


def _sfx_result_verybad() -> list[float]:
    """Hasil Very Bad: nada turun lebih dalam + buzz."""
    sweep = _sweep(400.0, 120.0, 0.6, amp=0.5, wave_type="square",
                   attack=0.02, release=0.3)
    return sweep


def _sfx_result_nooutput() -> list[float]:
    """Hasil NoOutput: bunyi 'kosong' — dua nada rendah terputus."""
    return _concat(
        _tone(220.0, 0.10, amp=0.35, wave_type="sine", release=0.08),
        _silence(0.06),
        _tone(180.0, 0.14, amp=0.35, wave_type="sine", release=0.1),
    )


def _sfx_celebration() -> list[float]:
    """Selebrasi: fanfare naik meriah."""
    return _concat(
        _tone(523.25, 0.10, amp=0.4, wave_type="triangle", release=0.08),
        _tone(659.25, 0.10, amp=0.4, wave_type="triangle", release=0.08),
        _tone(783.99, 0.10, amp=0.4, wave_type="triangle", release=0.08),
        _tone(1046.50, 0.10, amp=0.45, wave_type="triangle", release=0.08),
        _tone(1318.51, 0.30, amp=0.5, wave_type="triangle", release=0.25),
    )


# Peta nama file -> fungsi pembangkit sinyal.
_GENERATORS = {
    A.BGM_THEME: _bgm_theme,
    A.AMB_UNDERWATER: _amb_underwater,
    A.SFX_CLICK: _sfx_click,
    A.SFX_HOVER: _sfx_hover,
    A.SFX_SLIDER: _sfx_slider,
    A.SFX_SPLASH: _sfx_splash,
    A.SFX_ANALYZING: _sfx_analyzing,
    A.SFX_CELEBRATION: _sfx_celebration,
    A.SFX_RESULT["Good"]: _sfx_result_good,
    A.SFX_RESULT["Medium"]: _sfx_result_medium,
    A.SFX_RESULT["Bad"]: _sfx_result_bad,
    A.SFX_RESULT["VeryBad"]: _sfx_result_verybad,
    A.SFX_RESULT["NoOutput"]: _sfx_result_nooutput,
}


def generate_all(force: bool = False) -> list[str]:
    """Generate semua file audio placeholder. Kembalikan daftar path yang dibuat.

    Jika force=False, file yang sudah ada tidak ditimpa.
    """
    os.makedirs(A._AUDIO_DIR, exist_ok=True)
    created: list[str] = []
    for filename, gen in _GENERATORS.items():
        path = os.path.join(A._AUDIO_DIR, filename)
        if os.path.isfile(path) and not force:
            continue
        samples = gen()
        _write_wav(path, samples)
        created.append(path)
    return created


def main() -> None:
    created = generate_all(force=True)
    print(f"Folder audio: {A._AUDIO_DIR}")
    print(f"Berhasil membuat {len(created)} file audio placeholder:")
    for p in created:
        size = os.path.getsize(p)
        print(f"  - {os.path.basename(p)} ({size} bytes)")


if __name__ == "__main__":
    main()
