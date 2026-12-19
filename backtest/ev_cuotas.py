"""20/12 (Marcos, fases 2-4). EV y ROI con las ÚNICAS cuotas históricas fiables que tenemos: los candidatos del bot
que se apuntaron con su cuota de bet365 y su resultado (datos/registro_aciertos.json, 23/10 → hoy).

Para cada candidato de un mercado que los modelos saben calcular, compara (mismos candidatos para todos):
  - 1/cuota (lo que dice bet365, con su margen: de estos solo se guardó un lado, así que no se puede quitar),
  - la frecuencia que usó el bot y su prob_aprendida,
  - el mejor modelo walk-forward de su familia (Poisson goles+xG / binomial negativa).
Y simula «apostar 1 unidad cuando el modelo ve EV > umbral» → ROI con intervalo bootstrap.
Ojo: son candidatos que el bot ya había filtrado (sesgo de selección) y la muestra es pequeña.
"""
import json
import math
import random
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "backtest"))
import correr as C   # noqa: E402
import modelos as M  # noqa: E402


def prob_modelo(par, mercado, opcion):
    if not par:
        return None
    lin = M.__dict__.get("_")  # noqa
    import re
    mm = re.match(r"Over (\d+(?:\.\d+)?)$", str(opcion))
    L = float(mm.group(1)) if mm else None
    if mercado in ("Goals Over/Under", "Both Teams Score", "Total - Home", "Total - Away", "Match Winner", "Double Chance"):
        lam = par.get("mix") or par.get("goles")
        P = M.mercados_goles(M.matriz_goles(lam[0], lam[1], par.get("rho", 0.0) if par.get("mix") else 0.0))
        if mercado == "Goals Over/Under" and L is not None:
            return P.get(f"tot>{L}")
        if mercado == "Both Teams Score" and opcion == "Yes":
            return P["btts"]
        if mercado == "Total - Home" and L is not None:
            return P.get(f"loc>{L}")
        if mercado == "Total - Away" and L is not None:
            return P.get(f"vis>{L}")
        if mercado == "Match Winner":
            return {"Home": P["1"], "Draw": P["X"], "Away": P["2"]}.get(opcion)
        if mercado == "Double Chance":
            return {"Home/Draw": P["1X"], "Draw/Away": P["X2"], "Home/Away": P["1"] + P["2"]}.get(opcion)
        return None
    stat = {"Corners Over Under": "corners", "Home Corners Over/Under": "corners", "Away Corners Over/Under": "corners",
            "Corners 1x2": "corners", "Shots.1x2": "tiros", "Total Shots": "tiros", "ShotOnTarget 1x2": "a_puerta",
            "Total ShotOnGoal": "a_puerta"}.get(mercado)
    if not stat or stat not in par:
        return None
    mh, ma, r = par[stat]
    n = 60 if max(mh, ma) > 8 else 35
    ph, pa = M.nb_pmf(mh, r, n), M.nb_pmf(ma, r, n)
    if mercado.endswith("1x2") or mercado == "Shots.1x2":
        return {"Home": M.mayor(ph, pa), "Away": M.mayor(pa, ph)}.get(opcion)
    if L is None:
        return None
    if mercado.startswith("Home"):
        return M.sobre(ph, L)
    if mercado.startswith("Away"):
        return M.sobre(pa, L)
    return M.sobre(M.suma(ph, pa), L)


def roi(sel, reps=2000):
    if not sel:
        return None
    g = [(c - 1) if y else -1.0 for c, y in sel]
    r = sum(g) / len(g)
    rnd = random.Random(3)
    sims = sorted(sum(g[rnd.randrange(len(g))] for _ in g) / len(g) for _ in range(reps))
    return {"n": len(g), "acierto": round(sum(y for _, y in sel) / len(sel), 3), "roi": round(r, 4),
            "ic95": [round(sims[int(.025 * reps)], 4), round(sims[int(.975 * reps)], 4)]}


def main():
    partidos = C.cargar()
    _, params, _ = C.correr(partidos)
    d = json.loads((RAIZ / "datos" / "registro_aciertos.json").read_text(encoding="utf-8"))
    L = list(d.values()) if isinstance(d, dict) else d
    filas = []
    for x in L:
        if x.get("acierto") not in (True, False, 0, 1) or not x.get("cuota") or x.get("jugador"):
            continue
        p = prob_modelo(params.get(x.get("partido_id")), x["mercado"], x["opcion"])
        if p is None or x.get("frecuencia") is None:
            continue
        filas.append({"c": float(x["cuota"]), "y": int(bool(x["acierto"])), "modelo": min(max(p, .005), .995),
                      "frecuencia": min(max(x["frecuencia"], .005), .995),
                      "aprendida": x.get("prob_aprendida"), "mercado": x["mercado"], "fecha": x.get("fecha")})
    ys = [f["y"] for f in filas]
    out = {"n": len(filas), "acierto_real": round(sum(ys) / len(ys), 3), "probabilidades": {}}
    for k, ps in (("1/cuota bet365", [1 / f["c"] for f in filas]), ("frecuencia (bot)", [f["frecuencia"] for f in filas]),
                  ("modelo walk-forward", [f["modelo"] for f in filas])):
        out["probabilidades"][k] = {"brier": round(C.brier(ps, ys), 4), "media": round(sum(ps) / len(ps), 3)}
    con_ap = [f for f in filas if f["aprendida"] is not None]
    out["probabilidades"]["prob_aprendida (bot)"] = {
        "brier": round(C.brier([f["aprendida"] for f in con_ap], [f["y"] for f in con_ap]), 4), "n": len(con_ap)}
    out["estrategias"] = {
        "todos los candidatos": roi([(f["c"], f["y"]) for f in filas]),
        "bot: frecuencia > 1/cuota": roi([(f["c"], f["y"]) for f in filas if f["frecuencia"] * f["c"] > 1]),
        "modelo: EV > 0": roi([(f["c"], f["y"]) for f in filas if f["modelo"] * f["c"] > 1]),
        "modelo: EV > +5 %": roi([(f["c"], f["y"]) for f in filas if f["modelo"] * f["c"] > 1.05]),
        "modelo: EV ≤ 0 (los que descartaría)": roi([(f["c"], f["y"]) for f in filas if f["modelo"] * f["c"] <= 1]),
        "modelo: EV > 0 y cuota 1,40-1,90": roi([(f["c"], f["y"]) for f in filas if f["modelo"] * f["c"] > 1 and 1.4 <= f["c"] <= 1.9]),
    }
    (RAIZ / "informes" / "backtest_ev_20dic.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
