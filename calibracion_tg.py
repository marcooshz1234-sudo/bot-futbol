"""
11/12 (ORDEN_CLAUDE_SISTEMA_PICKS §8): cada pick de Telegram se guarda con su % estimado (datos/calibracion_tg.json,
lo apunta publicar_telegram al publicar). Cada 40-50 picks se mira el acierto real por tramos de probabilidad: si los
del 78-82 % aciertan claramente menos, se sube el listón o se corrige ese tipo de mercado.
Uso: python3 calibracion_tg.py
"""
from bot import DATOS, leer

TRAMOS = ((0.0, 0.70), (0.70, 0.75), (0.75, 0.80), (0.80, 0.85), (0.85, 1.01))


def resultados():
    """[(registro, acierto)] de los picks de calibracion_tg.json que ya tienen resultado en registro_aciertos.json."""
    cal = leer(DATOS / "calibracion_tg.json", []) or []
    reg = leer(DATOS / "registro_aciertos.json", {}) or {}
    out = []
    for c in cal:
        r = reg.get(c.get("sel"))
        if r and r.get("acierto") in (True, False) and c.get("prob") is not None:
            out.append((c, bool(r["acierto"])))
    return out


def tabla(filas):
    out = []
    for lo, hi in TRAMOS:
        xs = [ok for c, ok in filas if lo <= float(c["prob"]) < hi]
        if xs:
            out.append((f"{lo:.0%}-{min(hi, 1):.0%}", len(xs), sum(xs), sum(xs) / len(xs)))
    return out


def por_familia(filas):
    fam = {}
    for c, ok in filas:
        fam.setdefault(c.get("familia") or "?", []).append(ok)
    return {k: (len(v), sum(v)) for k, v in fam.items()}


if __name__ == "__main__":
    f = resultados()
    print(f"{len(f)} picks con resultado")
    for t, n, a, pct in tabla(f):
        print(f"  estimado {t}: {a}/{n} = {pct:.0%}")
    for k, (n, a) in sorted(por_familia(f).items()):
        print(f"  {k}: {a}/{n}")
