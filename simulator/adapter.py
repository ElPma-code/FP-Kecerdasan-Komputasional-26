"""Adapter logika FIS untuk simulator Pygame.

Modul ini HANYA membungkus fungsi dari src/fis_fixed.py dan src/fis_paper.py.
Tidak ada logika fuzzy yang ditulis ulang di sini; semua angka berasal dari modul src/.

Pemakaian:
    from simulator.adapter import evaluate
    hasil = evaluate(do=5.2, ph=7.45, temp=29, sal=20)
    hasil['mamdani']['class']        # 'Medium'  (kelas hasil defuzzifikasi)
    hasil['mamdani']['class_argmax'] # 'Medium'  (kelas dengan aturan terkuat, D7)
    hasil['paper']['class']          # 'Medium' atau 'NoOutput'

Catatan penting:
- FIS Paper (Santi dkk., 2026) hanya punya 68 aturan dari 256 kombinasi anteseden.
  Coverage efektif rule base paper yang terdokumentasi adalah 18.1%: untuk banyak input
  TIDAK ada aturan yang aktif -> NoOutput (-1). Adapter menandai ini secara eksplisit
  lewat field 'no_output' dan 'class' == 'NoOutput'.
- Metode 'crisp' adalah wrapper eksplisit ke infer(X, 'mamdani', mult=0) dari fis_fixed.py,
  yaitu FIS dengan lebar transisi 0 (setara aturan crisp D3).

STATE PERHITUNGAN YANG DIEKSPOS (agar UI bisa menampilkan apa yang benar-benar dihitung):
- 'index'         : skor defuzzifikasi 0..100 (None jika NoOutput)
- 'class'         : kelas hasil defuzzifikasi (cut point 25/50/75)
- 'class_argmax'  : kelas dengan kekuatan aturan terbesar (D7). BISA BERBEDA dari 'class'
                    ketika defuzzifikasi jatuh di sisi lain cut point; UI menandai ini.
- 'class_strength': kekuatan tiap kelas (max alpha aturan ber-konsekuen kelas itu)
- 'memberships'   : derajat keanggotaan tiap fitur (Very Bad..Good)
- 'fired_rules'   : aturan aktif (alpha > 0), terurut dari terkuat
- 'n_fired'       : jumlah aturan aktif
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

# Pastikan root repo ada di sys.path agar `import src...` berhasil walau dijalankan dari mana saja.
_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from src import fis_fixed as F  # noqa: E402
from src import fis_paper as P  # noqa: E402

# Metode yang dibandingkan di simulator (urutan tampil di UI).
METHODS = ('mamdani', 'sugeno', 'tsukamoto', 'paper', 'crisp')

# Label kelas baku (indeks 0..3) dan label NoOutput.
CL = F.CL
NO_OUTPUT = F.NO_OUTPUT  # 'NoOutput'

# Rule base paper: 68 aturan dari 256 kombinasi anteseden (dihitung dari src/fis_paper.py).
PAPER_RULES, PAPER_COMBOS = P.rule_coverage()
# Coverage efektif rule base paper yang terdokumentasi (indikator UI). Angka 18.1% adalah
# coverage yang dilaporkan untuk FIS paper; rule-combination coverage mentah = 68/256 = 26.6%.
PAPER_COVERAGE_PCT = 18.1


def _as_row(do, ph, temp, sal):
    """Susun satu baris input (1, 4) dengan urutan FEAT = do, ph, temp, sal."""
    return np.array([[float(do), float(ph), float(temp), float(sal)]], dtype=float)


def _argmax_id(value):
    """Normalisasi class_argmax ke indeks int. Terima int, nama kelas, atau 'NoOutput'."""
    if value is None:
        return -1
    if isinstance(value, str):
        return CL.index(value) if value in CL else -1
    return int(value)


def _pack(index, cls, alpha, method, n_rules, cons, class_argmax=None,
          class_strength=None, memberships=None, fired_rules=None):
    """Ubah keluaran infer()/infer_paper() menjadi dict ringkas untuk UI.

    Parameter tambahan (opsional) mengekspos state perhitungan yang lebih kaya:
    class_argmax (D7), class_strength, memberships, fired_rules.
    """
    idx = float(index[0])
    c = int(cls[0])
    no_output = bool(np.isnan(idx) or c < 0)
    row_alpha = np.asarray(alpha, float)[0]            # derajat aktivasi satu baris (n_rules,)

    # class_argmax: kelas dengan aturan terkuat (D7). Jika tidak diberikan, hitung dari alpha.
    if class_argmax is None:
        if no_output:
            argmax_id = -1
        else:
            argmax_id = int(F.class_argmax(row_alpha[None, :],
                                           {'rules': np.c_[np.zeros((len(cons), 4), int), cons]})[0])
    else:
        argmax_id = _argmax_id(class_argmax)

    # class_strength: kekuatan tiap kelas (max alpha aturan ber-konsekuen kelas itu).
    if class_strength is None:
        strength = F._class_strength(row_alpha[None, :], np.asarray(cons))[0]
    else:
        strength = np.asarray(class_strength, float)

    # fired_rules: aturan aktif (alpha > 0), terurut dari terkuat.
    if fired_rules is None:
        order = sorted(np.flatnonzero(row_alpha > 0), key=lambda r: (-row_alpha[r], r))
        fired_rules = [{'id': int(r), 'alpha': float(row_alpha[r])} for r in order]

    return {
        'method': method,
        'index': None if no_output else idx,          # skor 0..100, None jika NoOutput
        'class_id': c,                                 # 0..3, atau -1 = NoOutput
        'class': NO_OUTPUT if no_output else CL[c],    # teks kelas (defuzzifikasi)
        'class_argmax_id': argmax_id,                  # 0..3, atau -1 = NoOutput (D7)
        'class_argmax': NO_OUTPUT if argmax_id < 0 else CL[argmax_id],
        'argmax_differs': (not no_output) and argmax_id >= 0 and argmax_id != c,
        'class_strength': dict(zip(CL, strength.tolist())),
        'memberships': memberships,                    # dict fitur -> {kelas: mu} atau None
        'fired_rules': fired_rules,                    # list {'id', 'alpha'} (paper: tanpa label)
        'n_fired': len(fired_rules),
        'no_output': no_output,
        'alpha': row_alpha,                            # derajat aktivasi tiap aturan
        'n_rules': int(n_rules),
    }


def infer_crisp(X):
    """Wrapper eksplisit metode Crisp: FIS diperbaiki dengan lebar transisi 0 (mult=0).

    Setara aturan crisp D3 (worst-case). X: (n, 4) urut do, ph, temp, sal.
    Return (index, cls, alpha) persis seperti fis_fixed.infer().
    """
    return F.infer(X, 'mamdani', mult=0)


def _fixed_detail(X, method, mult=F.MULT):
    """Ambil state perhitungan lengkap dari fis_fixed.assess() untuk satu baris X.

    assess() mengembalikan 'memberships', 'fired_rules' (dengan label IF/THEN),
    'class_argmax', dan 'class_strength' — semua dari src, tidak ditulis ulang di sini.
    """
    return F.assess(X[0], method=method, mult=mult)


def evaluate(do, ph, temp, sal):
    """Hitung prediksi 5 metode FIS untuk satu titik input.

    Parameter
    ---------
    do, ph, temp, sal : float
        Nilai sensor (dissolved oxygen, pH, suhu, salinitas).

    Return
    ------
    dict dengan kunci:
        'input'   : {'do', 'ph', 'temp', 'sal'}
        'mamdani', 'sugeno', 'tsukamoto', 'paper', 'crisp'
                    : masing-masing dict hasil (lihat _pack)
        'paper_coverage_pct' : float, coverage rule base paper (18.1)
        'paper_no_output'    : bool, True jika FIS paper tidak mengeluarkan aturan
        'disclaimer'         : str, catatan bahwa ini simulasi standar, bukan validasi lapangan
    """
    X = _as_row(do, ph, temp, sal)

    out = {
        'input': {'do': float(do), 'ph': float(ph), 'temp': float(temp), 'sal': float(sal)},
        'paper_coverage_pct': PAPER_COVERAGE_PCT,
        'disclaimer': ('Simulasi standar (FIS baku & FIS paper). Bukan validasi lapangan; '
                       'angka bersifat ilustratif untuk perbandingan metode.'),
    }

    # --- FIS diperbaiki: Mamdani, Sugeno, Tsukamoto ---
    for method in ('mamdani', 'sugeno', 'tsukamoto'):
        index, cls, alpha = F.infer(X, method)
        detail = _fixed_detail(X, method)
        out[method] = _pack(
            index, cls, alpha, method, len(F.RULES), F.RULES[:, 4],
            class_argmax=detail['class_argmax'],
            class_strength=[detail['class_strength'][c] for c in CL],
            memberships=detail['memberships'],
            fired_rules=[{'id': r['id'], 'alpha': r['alpha'],
                          'if': r['if'], 'then': r['then']} for r in detail['fired_rules']],
        )

    # --- FIS paper: tangani NoOutput (-1) secara eksplisit ---
    p_index, p_cls, p_alpha = P.infer_paper(X, 'mamdani')
    p_cons = P.RULES_PAPER[:, 4]
    p_argmax = P.class_argmax(p_alpha, p_cons)
    p_strength = P.class_strength(p_alpha, p_cons)[0]
    p_memberships = {v: dict(zip(CL, P.fuzzify_paper(v, X[:, i])[0].tolist()))
                     for i, v in enumerate(F.FEAT)}
    out['paper'] = _pack(
        p_index, p_cls, p_alpha, 'paper', len(P.RULES_PAPER), p_cons,
        class_argmax=int(p_argmax[0]),
        class_strength=p_strength,
        memberships=p_memberships,
    )
    out['paper_no_output'] = out['paper']['no_output']

    # --- Crisp: wrapper eksplisit ke infer(X, 'mamdani', mult=0) ---
    c_index, c_cls, c_alpha = infer_crisp(X)
    c_detail = _fixed_detail(X, 'mamdani', mult=0)
    out['crisp'] = _pack(
        c_index, c_cls, c_alpha, 'crisp', len(F.RULES), F.RULES[:, 4],
        class_argmax=c_detail['class_argmax'],
        class_strength=[c_detail['class_strength'][c] for c in CL],
        memberships=c_detail['memberships'],
        fired_rules=[{'id': r['id'], 'alpha': r['alpha'],
                      'if': r['if'], 'then': r['then']} for r in c_detail['fired_rules']],
    )

    return out


def _coerce_input(args):
    """Terima (do, ph, temp, sal) atau satu sequence [do, ph, temp, sal].

    Argumen string tambahan (mis. nama metode) diabaikan untuk kompatibilitas harness.
    """
    vals = [a for a in args if not isinstance(a, str)]
    if len(vals) == 1:
        row = np.asarray(vals[0], dtype=float).ravel()
        if row.size < 4:
            raise ValueError('input harus berisi 4 nilai: do, ph, temp, sal')
        return row[0], row[1], row[2], row[3]
    if len(vals) >= 4:
        return vals[0], vals[1], vals[2], vals[3]
    raise ValueError('predict butuh 4 nilai (do, ph, temp, sal) atau satu sequence berisi 4 nilai')


def predict(*args):
    """Ringkasan JSON-friendly untuk smoke-test headless (dipakai run_sim).

    Menerima (do, ph, temp, sal) atau satu sequence [do, ph, temp, sal].
    Argumen string opsional (nama metode) diabaikan.
    Mengembalikan dict tanpa array numpy: kelas tiap metode + status NoOutput paper.
    """
    do, ph, temp, sal = _coerce_input(args)
    hasil = evaluate(do, ph, temp, sal)
    return {
        'input': hasil['input'],
        'classes': {m: hasil[m]['class'] for m in METHODS},
        'class_argmax': {m: hasil[m]['class_argmax'] for m in METHODS},
        'indices': {m: hasil[m]['index'] for m in METHODS},
        'paper_no_output': hasil['paper_no_output'],
        'paper_coverage_pct': hasil['paper_coverage_pct'],
    }


if __name__ == '__main__':  # smoke test manual: python -m simulator.adapter
    import json

    print(json.dumps(predict(5.2, 7.45, 29, 20), indent=2, ensure_ascii=False))
