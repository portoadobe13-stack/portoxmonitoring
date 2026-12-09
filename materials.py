"""
materials.py - logika murni input bahan per barrel (tanpa Streamlit).

Satu mesin punya 2 barrel. Tiap barrel boleh berisi beberapa jenis bahan (L, S, Natural).
Tiap baris bahan: barrel (1/2), jenis, jumlah (sak), tanggal bahan.
Contoh: Barrel 1 = L 3 sak (11/11/2026) + S 2 sak (09/11/2026); Barrel 2 = Natural 1 sak (11/11/2026).
"""
from datetime import date

MATERIAL_TYPES = ("L", "S", "Natural")
BARRELS = (1, 2)


def _fmt_qty(q):
    return f"{q:g}"


def _fmt_date(d):
    return d.strftime("%d/%m/%Y")


def clean_rows(rows, report_date, required=False):
    """
    rows: list dict {"barrel": 1|2, "type": str, "qty": float|None, "date": date|None} dari form.
    Baris yang jumlah DAN tanggalnya kosong dianggap kosong dan diabaikan.
    Return (payload, errors). payload siap dikirim ke RPC (p_materials).
    """
    payload, errors, seen = [], [], set()
    for n, r in enumerate(rows, start=1):
        b, t, q, d = r.get("barrel", 1), r.get("type"), r.get("qty"), r.get("date")
        if b not in BARRELS:
            errors.append(f"Bahan baris {n}: barrel harus 1 atau 2")
            continue
        if t not in MATERIAL_TYPES:
            errors.append(f"Barrel {b} baris {n}: jenis harus salah satu dari {', '.join(MATERIAL_TYPES)}")
            continue
        if q in (None, 0) and d is None:
            continue                                    # baris kosong
        name = f"Barrel {b} bahan {t} (baris {n})"
        if q is None or q <= 0:
            errors.append(f"{name}: jumlah sak wajib diisi (lebih dari 0)")
            continue
        if d is None:
            errors.append(f"{name}: tanggal bahan wajib diisi")
            continue
        if d > report_date:
            errors.append(f"{name}: tanggal bahan ({_fmt_date(d)}) tidak boleh setelah tanggal produksi "
                          f"({_fmt_date(report_date)})")
            continue
        if (b, t, d) in seen:
            errors.append(f"{name}: bahan {t} dengan tanggal {_fmt_date(d)} sudah ada di barrel {b}, "
                          "gabungkan jumlahnya")
            continue
        seen.add((b, t, d))
        payload.append({"barrel": int(b), "material_type": t, "qty_sak": round(float(q), 2),
                        "material_date": d.isoformat()})
    if required and not payload and not errors:
        errors.append("Isi minimal satu bahan (barrel, jenis, jumlah sak, tanggal bahan)")
    return payload, errors


def summary(payload):
    """Ringkasan teks untuk kolom material_mix, mis.
    'Barrel 1: L 3 sak (11/11/2026) + S 2 sak (09/11/2026) | Barrel 2: Natural 1 sak (11/11/2026)'."""
    parts = []
    for b in BARRELS:
        items = sorted((p for p in payload if p.get("barrel", 1) == b),
                       key=lambda p: (MATERIAL_TYPES.index(p["material_type"]), p["material_date"]))
        if items:
            parts.append(f"Barrel {b}: " + " + ".join(
                f"{p['material_type']} {_fmt_qty(p['qty_sak'])} sak ({_fmt_date(date.fromisoformat(p['material_date']))})"
                for p in items))
    return " | ".join(parts) or None