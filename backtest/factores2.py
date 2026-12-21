"""21/12 (Marcos: «mira muchas más cosas que puedan importar»). Batería de factores candidatos, uno a uno, sobre el modelo
de goles (Poisson goles+xG) y el de conteos (binomial negativa). Walk-forward: solo datos anteriores al partido.

Factores (local h_, visitante a_, y la diferencia d_ cuando tiene sentido):
  suerte_xg      goles − xG de los últimos 10 (¿los que marcan más de lo que generan bajan?)
  forma_corta    puntos de los 3 últimos − media de los 10 (¿la racha reciente importa?)
  racha          partidos seguidos sin perder (+) o sin ganar (−)
  elo            rating Elo con todos los partidos (cruza ligas y Europa)
  campo          diferencia propia de puntos casa − fuera (¿hay equipos muy de casa?)
  carga          partidos en los 14 días anteriores
  descanso       días desde el último partido
  europa_7d      jugó en Europa en la última semana
  posesion       posesión media (¿dominar el balón importa más allá de los goles?)
  penaltis       penaltis a favor por partido
  bajas_xi       % de su once habitual (más minutos en los 6 últimos) que NO es titular hoy  ← se sabe con la alineación
  baja_goleador  su máximo goleador de los 10 últimos no es titular hoy                    ← se sabe con la alineación
Objetivos: 1, X, 2, más de 2,5, ambos marcan, más de 9,5 córners, más de 24,5 tiros.

Cada factor se añade solo a la probabilidad recalibrada del modelo (regresión logística) y se mide el Brier en dos cortes
de tiempo (entrena con el 50 % → prueba el 25 % siguiente; entrena con el 75 % → prueba el último 25 %). Cuenta como
«ayuda» solo si mejora en los DOS cortes y el intervalo bootstrap del total no toca el 0.
  python3 backtest/factores2.py → informes/factores2_21dic.json
"""
import json
import math
import random
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "backtest"))
import correr as C     # noqa: E402
import modelos as M    # noqa: E402
import factores as F1  # noqa: E402

EUROPA = {2, 3, 848}
FACTORES = ["suerte_xg", "forma_corta", "racha", "elo", "campo", "carga", "descanso", "europa_7d", "posesion",
            "penaltis", "bajas_xi", "baja_goleador"]
OBJ = ["1", "X", "2", "tot>2.5", "btts", "corners>9.5", "tiros>24.5"]


class Elo:
    def __init__(self):
        self.r = defaultdict(lambda: 1500.0)

    def actualizar(self, h, a, gh, ga):
        exp = 1 / (1 + 10 ** ((self.r[a] - self.r[h] - 60) / 400))
        res = 1 if gh > ga else 0.5 if gh == ga else 0
        k = 20 * (1 + math.log1p(abs(gh - ga)))
        self.r[h] += k * (res - exp)
        self.r[a] -= k * (res - exp)


def rasgos(recs, fecha, eq, jug_hoy, plant):
    r10 = recs[:10]
    f0 = datetime.fromisoformat(fecha[:19])
    pts = [x["pts"] for x in r10]
    conx = [x for x in r10 if x.get("xg") is not None]
    racha = 0
    for x in recs:
        if x["pts"] >= 1 and racha >= 0:
            racha += 1
        elif x["pts"] <= 1 and racha <= 0:
            racha -= 1
        else:
            break
    casa = [x["pts"] for x in recs[:20] if x["casa"]]
    fuera = [x["pts"] for x in recs[:20] if not x["casa"]]
    k = 4
    campo = ((sum(casa) + k * 1.6) / (len(casa) + k)) - ((sum(fuera) + k * 1.1) / (len(fuera) + k))
    ult = datetime.fromisoformat(recs[0]["fecha"][:19])
    out = {"forma5": (sum(pts[:5]) / 5 - sum(pts) / len(pts)) if len(pts) >= 8 else 0.0,
           "suerte_xg": sum(x["gf"] - x["xg"] for x in conx) / (len(conx) + 3) if conx else 0.0,
           "forma_corta": (sum(pts[:3]) / 3 - sum(pts) / len(pts)) if len(pts) >= 6 else 0.0,
           "racha": max(min(racha, 10), -10),
           "campo": campo,
           "carga": sum(1 for x in recs[:6] if 0 < (f0 - datetime.fromisoformat(x["fecha"][:19])).days <= 14),
           "descanso": min((f0 - ult).total_seconds() / 86400, 14),
           "europa_7d": float(any(x["liga"] in EUROPA and (f0 - datetime.fromisoformat(x["fecha"][:19])).days <= 7
                                  for x in recs[:3])),
           "posesion": sum(x.get("pos") or 50 for x in r10) / len(r10),
           "penaltis": sum(x.get("pen", 0) for x in r10) / len(r10)}
    # bajas (con la alineación del partido): once habitual = 11 con más minutos en los 6 últimos
    minutos = defaultdict(float)
    goles = defaultdict(int)
    for x in recs[:6]:
        for pid, mi in x.get("min", {}).items():
            minutos[pid] += mi
    for x in recs[:10]:
        for pid in x.get("goleadores", []):
            goles[pid] += 1
    habitual = sorted(minutos, key=lambda p: -minutos[p])[:11]
    if jug_hoy is not None and habitual:
        titulares = {str(j["id"]) for j in jug_hoy if (j.get("min") or 0) > 45}
        out["bajas_xi"] = sum(1 for p in habitual if p not in titulares) / len(habitual)
        top = max(goles, key=goles.get) if goles else None
        out["baja_goleador"] = float(bool(top) and goles[top] >= 3 and top not in titulares)
    else:
        out["bajas_xi"], out["baja_goleador"] = 0.0, 0.0
    return out


def registro_equipo(m, p, eq, casa):
    g90 = p.get("goles_90") or p.get("goles")
    a, b = (g90[0], g90[1]) if casa else (g90[1], g90[0])
    st = (p.get("stats") or {}).get(str(eq)) or {}
    jug = (p.get("jugadores") or {}).get(str(eq)) or []
    nombres = {}
    for j in jug:
        nombres[(j.get("nombre") or "").lower()] = str(j["id"])
    gol = []
    for e in p.get("eventos") or []:
        if e.get("tipo") == "Goal" and e.get("equipo") == eq and "Own" not in (e.get("detalle") or "") \
                and "Missed" not in (e.get("detalle") or ""):
            pid = nombres.get((e.get("jugador") or "").lower())
            if pid:
                gol.append(pid)
    return {"fecha": m["fecha"], "liga": m["liga"], "casa": casa, "gf": a, "gc": b,
            "pts": 3 if a > b else 1 if a == b else 0, "xg": C._f(st.get("xg")),
            "pos": C._f(str(st.get("posesion") or "").replace("%", "")) if st.get("posesion") else None,
            "pen": sum(1 for e in p.get("eventos") or [] if e.get("tipo") == "Goal" and e.get("equipo") == eq
                       and "Penalty" in (e.get("detalle") or "")),
            "min": {str(j["id"]): j.get("min") or 0 for j in jug}, "goleadores": gol}


def logit(p):
    p = min(max(p, 1e-4), 1 - 1e-4)
    return math.log(p / (1 - p))


def construir_filas():
    import picks
    h = picks.historial()
    crudos = {p["id"]: p for ps in h.values() for p in ps}
    partidos = C.cargar()
    _, params, _ = C.correr(partidos)
    hist = defaultdict(list)
    elo = Elo()
    filas = []
    for m in partidos:
        p = crudos.get(m["id"])
        par = params.get(m["id"])
        hr, ar = hist[m["h"]], hist[m["a"]]
        if p and par and len(hr) >= 6 and len(ar) >= 6 and m["fecha"] >= C.DESDE_EVAL:
            lh, la = par.get("mix") or par["goles"][:2]
            P = M.mercados_goles(M.matriz_goles(lh, la))
            bases = {"1": P["1"], "X": P["X"], "2": P["2"], "tot>2.5": P["tot>2.5"], "btts": P["btts"]}
            y = {"1": m["gh"] > m["ga"], "X": m["gh"] == m["ga"], "2": m["gh"] < m["ga"],
                 "tot>2.5": m["gh"] + m["ga"] > 2.5, "btts": m["gh"] > 0 and m["ga"] > 0}
            if par.get("corners") and m["ch"] is not None and m["ca"] is not None:
                mh, ma, r = par["corners"]
                bases["corners>9.5"] = M.sobre(M.suma(M.nb_pmf(mh, r, 30), M.nb_pmf(ma, r, 30)), 9.5)
                y["corners>9.5"] = float(m["ch"]) + float(m["ca"]) > 9.5
            if par.get("tiros") and m["th"] is not None and m["ta"] is not None:
                mh, ma, r = par["tiros"]
                bases["tiros>24.5"] = M.sobre(M.suma(M.nb_pmf(mh, r, 60), M.nb_pmf(ma, r, 60)), 24.5)
                y["tiros>24.5"] = float(m["th"]) + float(m["ta"]) > 24.5
            jh = (p.get("jugadores") or {}).get(str(m["h"]))
            ja = (p.get("jugadores") or {}).get(str(m["a"]))
            fh, fa = rasgos(hr, m["fecha"], m["h"], jh, None), rasgos(ar, m["fecha"], m["a"], ja, None)
            fh["elo"], fa["elo"] = elo.r[m["h"]], elo.r[m["a"]]
            filas.append((m["fecha"], fh, fa, bases, {k: int(bool(v)) for k, v in y.items()}))
        if p:
            hist[m["h"]].insert(0, registro_equipo(m, p, m["h"], True))
            hist[m["a"]].insert(0, registro_equipo(m, p, m["a"], False))
        elo.actualizar(m["h"], m["a"], m["gh"], m["ga"])
    filas.sort(key=lambda f: f[0])
    return filas


def main():
    filas = construir_filas()
    n = len(filas)
    cortes = [(0, n // 2, n // 2, 3 * n // 4), (0, 3 * n // 4, 3 * n // 4, n)]
    res = {"partidos": n, "desde": filas[0][0][:10], "hasta": filas[-1][0][:10], "objetivos": {}}
    for obj in OBJ:
        F = [f for f in filas if obj in f[3]]
        nn = len(F)
        cs = [(0, nn // 2, nn // 2, 3 * nn // 4), (0, 3 * nn // 4, 3 * nn // 4, nn)]
        out = {"n": nn, "factores": {}}
        for fac in FACTORES:
            difs_tot, por_corte = [], []
            for a, b, c, d in cs:
                tr, te = F[a:b], F[c:d]
                def x(f, con):
                    base = [1.0, logit(f[3][obj])]
                    if not con:
                        return base
                    vh, va = f[1][fac], f[2][fac]
                    return base + [vh, va]
                cols = [[x(f, True)[2], x(f, True)[3]] for f in tr]
                mu = [sum(c_[i] for c_ in cols) / len(cols) for i in range(2)]
                sd = [(sum((c_[i] - mu[i]) ** 2 for c_ in cols) / len(cols)) ** 0.5 or 1 for i in range(2)]
                norm = lambda v: v[:2] + [(v[2] - mu[0]) / sd[0], (v[3] - mu[1]) / sd[1]] if len(v) > 2 else v
                w0 = F1.ajustar([x(f, False) for f in tr], [f[4][obj] for f in tr], iters=300)
                w1 = F1.ajustar([norm(x(f, True)) for f in tr], [f[4][obj] for f in tr], iters=300)
                d_ = [(F1.pred(w1, norm(x(f, True))) - f[4][obj]) ** 2 - (F1.pred(w0, x(f, False)) - f[4][obj]) ** 2
                      for f in te]
                difs_tot += d_
                por_corte.append(round(sum(d_) / len(d_), 5))
            rnd = random.Random(9)
            sims = sorted(sum(difs_tot[rnd.randrange(len(difs_tot))] for _ in difs_tot) / len(difs_tot)
                          for _ in range(500))
            ayuda = all(v < 0 for v in por_corte) and sims[487] < 0
            out["factores"][fac] = {"mejora_por_corte": por_corte, "media": round(sum(difs_tot) / len(difs_tot), 5),
                                    "ic95": [round(sims[12], 5), round(sims[487], 5)], "ayuda": ayuda}
        res["objetivos"][obj] = out
    (RAIZ / "informes" / "factores2_21dic.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print("partidos", n, res["desde"], res["hasta"])
    for obj, o in res["objetivos"].items():
        print(f"\n== {obj} (n={o['n']})")
        for fac, v in sorted(o["factores"].items(), key=lambda z: z[1]["media"]):
            print(f"  {'✅' if v['ayuda'] else '  '} {fac:14s} media {v['media']:+.5f} cortes {v['mejora_por_corte']} IC {v['ic95']}")


if __name__ == "__main__":
    main()
