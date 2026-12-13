"""Wrapper pygame.mixer yang aman (tidak crash jika mixer gagal init / file tidak ada).

Menyediakan DUA lapis API:

1. Fungsi modul-level (dipakai langsung bila perlu):
       play_bgm(filename), stop_bgm(), play_sfx(filename), toggle_mute()

2. AudioManager via create_audio(enabled=True) — dipakai oleh simulator/app.py.
   Method: play_bgm, play_ambience, play_splash, play_click, play_hover,
           play_slider, play_analyzing, play_result(cls), play_celebration,
           toggle_mute, mute_label, stop_all.

Semua operasi bersifat "best-effort": jika pygame.mixer tidak tersedia, file
tidak ada, atau terjadi error lain, fungsi diam saja (tidak melempar exception)
agar UI tetap berjalan.
"""

from __future__ import annotations

import os

# --- State internal modul (untuk fungsi modul-level) ----------------------
_mixer_ready = False
_muted = False
_current_bgm = None  # nama file BGM yang sedang diputar (atau None)

# Direktori default aset audio (relatif terhadap file ini)
_AUDIO_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "audio")

# Nama file aset audio (placeholder programatik ditaruh di assets/audio/).
# Catatan: sementara memakai .wav agar bisa di-generate dengan modul `wave`
# bawaan Python. Nanti diganti ke .ogg bila file asli dari desainer sudah siap.
BGM_THEME = "bgm_theme.wav"
AMB_UNDERWATER = "amb_underwater.wav"
SFX_CLICK = "sfx_click.wav"
SFX_HOVER = "sfx_hover.wav"
SFX_SLIDER = "sfx_slider.wav"
SFX_SPLASH = "sfx_splash.wav"
SFX_ANALYZING = "sfx_analyzing.wav"
SFX_CELEBRATION = "sfx_celebration.wav"
# SFX hasil per kelas.
SFX_RESULT = {
    "Good": "sfx_result_good.wav",
    "Medium": "sfx_result_medium.wav",
    "Bad": "sfx_result_bad.wav",
    "VeryBad": "sfx_result_verybad.wav",
    "NoOutput": "sfx_result_nooutput.wav",
}


def _resolve(filename: str) -> str:
    """Kembalikan path absolut untuk filename; dukung path absolut juga."""
    if os.path.isabs(filename):
        return filename
    return os.path.join(_AUDIO_DIR, filename)


def _normalize_class(cls) -> str:
    """Normalisasi nama kelas ke key SFX_RESULT.

    Menerima variasi seperti 'Very Bad', 'VeryBad', 'very bad', 'NoOutput',
    'no output', dll. Kembalikan key baku ('Good'/'Medium'/'Bad'/'VeryBad'/
    'NoOutput'); default 'NoOutput' bila tidak dikenali.
    """
    if cls is None:
        return "NoOutput"
    key = str(cls).strip().lower().replace(" ", "").replace("_", "")
    mapping = {
        "good": "Good",
        "medium": "Medium",
        "bad": "Bad",
        "verybad": "VeryBad",
        "nooutput": "NoOutput",
    }
    return mapping.get(key, "NoOutput")


def _ensure_mixer() -> bool:
    """Coba inisialisasi pygame.mixer sekali. Kembalikan True jika siap."""
    global _mixer_ready
    if _mixer_ready:
        return True
    try:
        import pygame  # import lokal agar modul ini bisa diimpor tanpa pygame

        if not pygame.mixer.get_init():
            pygame.mixer.init()
        _mixer_ready = bool(pygame.mixer.get_init())
    except Exception:
        _mixer_ready = False
    return _mixer_ready


# =========================================================================
# Fungsi modul-level (API minimal sesuai instruksi)
# =========================================================================
def play_bgm(filename: str) -> bool:
    """Putar musik latar secara loop. Kembalikan True jika berhasil."""
    global _current_bgm
    if _muted:
        return False
    if not _ensure_mixer():
        return False
    path = _resolve(filename)
    if not os.path.isfile(path):
        return False
    try:
        import pygame

        pygame.mixer.music.load(path)
        pygame.mixer.music.set_volume(0.6)
        pygame.mixer.music.play(-1)  # loop tak terbatas
        _current_bgm = filename
        return True
    except Exception:
        return False


def stop_bgm() -> None:
    """Hentikan musik latar (aman jika mixer tidak siap)."""
    global _current_bgm
    if not _ensure_mixer():
        _current_bgm = None
        return
    try:
        import pygame

        pygame.mixer.music.stop()
    except Exception:
        pass
    _current_bgm = None


def play_sfx(filename: str) -> bool:
    """Putar efek suara sekali. Kembalikan True jika berhasil."""
    if _muted:
        return False
    if not _ensure_mixer():
        return False
    path = _resolve(filename)
    if not os.path.isfile(path):
        return False
    try:
        import pygame

        sound = pygame.mixer.Sound(path)
        sound.set_volume(0.7)
        sound.play()
        return True
    except Exception:
        return False


def toggle_mute() -> bool:
    """Balik status mute. Kembalikan status mute yang baru (True = senyap)."""
    global _muted
    _muted = not _muted
    if _ensure_mixer():
        try:
            import pygame

            pygame.mixer.music.set_volume(0.0 if _muted else 0.6)
        except Exception:
            pass
    return _muted


def is_muted() -> bool:
    """Kembalikan True jika audio sedang di-mute."""
    return _muted


def is_available() -> bool:
    """Kembalikan True jika mixer berhasil diinisialisasi."""
    return _ensure_mixer()


# =========================================================================
# AudioManager (dipakai simulator/app.py)
# =========================================================================
class AudioManager:
    """Manajer audio aman untuk UI. Semua method no-op bila audio tidak siap."""

    def __init__(self, enabled: bool = True):
        self.enabled = enabled
        self.muted = False
        self._ready = _ensure_mixer() if enabled else False
        self._bgm_started = False
        self._amb_started = False
        self._last_slider_ms = 0
        self._slider_throttle_ms = 60  # batasi frekuensi SFX slider
        # Jejak SFX terakhir yang diminta (berguna untuk test/observabilitas).
        self.last_played = None

    # -- internal ---------------------------------------------------------
    def _play_sfx(self, filename: str, volume: float = 0.7) -> bool:
        self.last_played = filename
        if not self.enabled or self.muted or not self._ready:
            return False
        path = _resolve(filename)
        if not os.path.isfile(path):
            return False
        try:
            import pygame

            snd = pygame.mixer.Sound(path)
            snd.set_volume(volume)
            snd.play()
            return True
        except Exception:
            return False

    def _play_music(self, filename: str, volume: float = 0.5) -> bool:
        if not self.enabled or self.muted or not self._ready:
            return False
        path = _resolve(filename)
        if not os.path.isfile(path):
            return False
        try:
            import pygame

            pygame.mixer.music.load(path)
            pygame.mixer.music.set_volume(volume)
            pygame.mixer.music.play(-1)
            return True
        except Exception:
            return False

    # -- BGM / ambience ---------------------------------------------------
    def play_bgm(self) -> bool:
        if self._bgm_started:
            return True
        self._bgm_started = True
        return self._play_music(BGM_THEME, volume=0.5)

    def play_ambience(self) -> bool:
        if self._amb_started:
            return True
        self._amb_started = True
        # Ambience diputar sebagai SFX loop sederhana (sekali putar).
        return self._play_sfx(AMB_UNDERWATER, volume=0.35)

    # -- SFX UI -----------------------------------------------------------
    def play_splash(self) -> bool:
        return self._play_sfx(SFX_SPLASH, volume=0.7)

    def play_click(self) -> bool:
        return self._play_sfx(SFX_CLICK, volume=0.7)

    def play_hover(self) -> bool:
        return self._play_sfx(SFX_HOVER, volume=0.4)

    def play_slider(self) -> bool:
        # Throttle agar tidak terlalu sering saat slider digeser.
        try:
            import pygame

            now = pygame.time.get_ticks()
        except Exception:
            now = 0
        if now - self._last_slider_ms < self._slider_throttle_ms:
            return False
        self._last_slider_ms = now
        return self._play_sfx(SFX_SLIDER, volume=0.4)

    def play_analyzing(self) -> bool:
        return self._play_sfx(SFX_ANALYZING, volume=0.6)

    def play_result(self, cls: str) -> bool:
        """Putar SFX hasil sesuai kelas Mamdani.

        Nama kelas dinormalkan sehingga 'Very Bad' (label adapter) maupun
        'VeryBad' (key SFX_RESULT) sama-sama memutar sfx_result_verybad.wav.
        """
        key = _normalize_class(cls)
        fname = SFX_RESULT.get(key, SFX_RESULT["NoOutput"])
        return self._play_sfx(fname, volume=0.7)

    def play_celebration(self) -> bool:
        return self._play_sfx(SFX_CELEBRATION, volume=0.8)

    # -- mute / kontrol ---------------------------------------------------
    def toggle_mute(self) -> bool:
        self.muted = not self.muted
        if self._ready:
            try:
                import pygame

                pygame.mixer.music.set_volume(0.0 if self.muted else 0.5)
            except Exception:
                pass
        return self.muted

    def mute_label(self) -> str:
        """Label ikon tombol mute (ASCII agar aman di semua font)."""
        return "MUTE" if self.muted else "ON"

    def stop_all(self) -> None:
        if not self._ready:
            return
        try:
            import pygame

            pygame.mixer.music.stop()
            pygame.mixer.stop()
        except Exception:
            pass


def create_audio(enabled: bool = True) -> AudioManager:
    """Factory AudioManager. Aman dipanggil di headless (menjadi no-op)."""
    return AudioManager(enabled=enabled)
