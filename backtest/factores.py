"""21/12 (Marcos: «fíjate en qué minuto marcan los goles cada equipo… el Chelsea hasta los últimos minutos no empieza a
marcar… si dependen de que les marquen primero para remontar… busca más cosas»).

1) Perfil de cada equipo (con sus últimos 20 partidos): goles a favor/en contra por tramos de 15', % de goles después del
   75', goles en 1.ª y 2.ª parte, cuántas veces marca primero, qué hace cuando marca primero y cuando le marcan primero.
2) ¿Esos factores (y otros: días de descanso, partido europeo entre semana, rojas, remontadas…) mejoran la predicción del
   modelo de goles (Poisson goles+xG)? Backtest walk-forward: regresión logística sobre la probabilidad del modelo, ajustada
   con la 1.ª mitad del tiempo y probada en la 2.ª. Solo cuenta si baja el Brier fuera de muestra con intervalo lejos de 0.

  python3 backtest/factores.py → informes/factores_21dic.json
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
import correr as C   # noqa: E402
import modelos as M  # noqa: E402

TRAMOS = ((1, 15), (16, 30), (31, 45), (46, 60), (61, 75), (76, 200))
EUROPA = {2, 3, 848}
N_PERFIL = 20


def goles_partido(p):
    """[(minuto, equipo)] de los goles hasta el 90+ (sin prórroga ni penaltis de tanda)."""
    out = []
    for e in p.get("eventos") or []:
        if e.get("tipo") != "Goal" or "Missed" in (e.get("detalle") or ""):
            continue
        mi = (e.get("min") or 0)
        if mi > 90 and (e.get("extra") is None) and mi > 120:
            continue
        if mi > 90 and e.get("extra") is None:   # prórroga (91-120 sin «extra»)
            continue
        out.append((mi + (e.get("extra") or 0) * 0.01, e.get("equipo")))
    return sorted(out)


def resumen_equipo(p, eq, casa):
    g = goles_partido(p)
    gf = [m for m, t in g if t == eq]
    gc = [m for m, t in g if t != eq]
    primero = None if not g else ("a_favor" if g[0][1] == eq else "en_contra")
    g90 = p.get("goles_90") or p.get("goles")
    a, b = (g90[0], g90[1]) if casa else (g90[1], g90[0])
    rojas = sum(1 for e in p.get("eventos") or [] if e.get("tipo") == "Card" and "Red" in (e.get("detalle") or "")
                and e.get("equipo") == eq)
    return {"fecha": p["fecha"], "liga": p["liga"], "casa": casa, "gf": a, "gc": b, "min_f": gf, "min_c": gc,
            "primero": primero, "pts": 3 if a > b else 1 if a == b else 0, "rojas": rojas}


def perfil(recs):
    recs = recs[:N_PERFIL]
    if len(recs) < 6:
        return None
    gf = [m for r in recs for m in r["min_f"]]
    gc = [m for r in recs for m in r["min_c"]]
    tr = lambda L: [sum(1 for m in L if lo <= int(m) <= hi) for lo, hi in TRAMOS]
    pf = [r for r in recs if r["primero"] == "a_favor"]
    pc = [r for r in recs if r["primero"] == "en_contra"]
    return {"partidos": len(recs), "goles_favor": len(gf), "goles_contra": len(gc),
            "tramos_favor": tr(gf), "tramos_contra": tr(gc),
            "pct_favor_76+": round(sum(1 for m in gf if m >= 76) / len(gf), 3) if gf else None,
            "pct_contra_76+": round(sum(1 for m in gc if m >= 76) / len(gc), 3) if gc else None,
            "pct_favor_2a_parte": round(sum(1 for m in gf if m > 45) / len(gf), 3) if gf else None,
            "marca_primero": round(len(pf) / len(recs), 3),
            "le_marcan_primero": round(len(pc) / len(recs), 3),
            "si_marca_primero_gana": round(sum(r["pts"] == 3 for r in pf) / len(pf), 3) if pf else None,
            "si_le_marcan_primero_puntua": round(sum(r["pts"] >= 1 for r in pc) / len(pc), 3) if pc else None,
            "si_le_marcan_primero_gana": round(sum(r["pts"] == 3 for r in pc) / len(pc), 3) if pc else None}


def rasgos(recs, fecha):
    """Factores candidatos de un equipo antes de un partido (solo con lo anterior)."""
    r = recs[:N_PERFIL]
    gf = [m for x in r for m in x["min_f"]]
    gc = [m for x in r for m in x["min_c"]]
    pc = [x for x in r if x["primero"] == "en_contra"]
    pf = [x for x in r if x["primero"] == "a_favor"]
    f0 = datetime.fromisoformat(fecha[:19])
    ult = datetime.fromisoformat(recs[0]["fecha"][:19]) if recs else None
    descanso = min((f0 - ult).total_seconds() / 86400, 14) if ult else 7
    europa_7d = any(x["liga"] in EUROPA and (f0 - datetime.fromisoformat(x["fecha"][:19])).days <= 6 for x in recs[:3])
    k = 6   # encoger hacia la media general
    return {"tardio_f": (sum(m >= 76 for m in gf) + k * 0.25) / (len(gf) + k),
            "tardio_c": (sum(m >= 76 for m in gc) + k * 0.25) / (len(gc) + k),
            "segunda_f": (sum(m > 45 for m in gf) + k * 0.55) / (len(gf) + k),
            "segunda_c": (sum(m > 45 for m in gc) + k * 0.55) / (len(gc) + k),
            "remonta": (sum(x["pts"] for x in pc) + k * 0.6) / (3 * len(pc) + 3 * k) if True else 0,
            "aguanta": (sum(x["pts"] == 3 for x in pf) + k * 0.7) / (len(pf) + k),
            "marca_primero": (len(pf) + k * 0.5) / (len(r) + k),
            "descanso": descanso, "europa_7d": float(europa_7d),
            "rojas": sum(x["rojas"] for x in r[:10]) / max(len(r[:10]), 1)}


OBJETIVOS = {
    "gana_local": (lambda m, g: m["gh"] > m["ga"], "1"),
    "empate": (lambda m, g: m["gh"] == m["ga"], "X"),
    "gana_visitante": (lambda m, g: m["gh"] < m["ga"], "2"),
    "mas_2.5": (lambda m, g: m["gh"] + m["ga"] > 2.5, "tot>2.5"),
    "ambos_marcan": (lambda m, g: m["gh"] > 0 and m["ga"] > 0, "btts"),
    "gol_1a_parte": (lambda m, g: any(mi <= 45.99 for mi, _ in g), None),
    "gol_desde_76": (lambda m, g: any(mi >= 76 for mi, _ in g), None),
    "mas_1.5_2a_parte": (lambda m, g: sum(1 for mi, _ in g if mi > 45.99) > 1.5, None),
}


def prob_base(obj, P, lh, la):
    """Probabilidad del modelo de goles para cada objetivo (las de parte/tramo: Poisson con el reparto medio)."""
    clave = OBJETIVOS[obj][1]
    if clave:
        return P[clave]
    lam = lh + la
    if obj == "gol_1a_parte":
        return 1 - math.exp(-0.45 * lam)
    if obj == "gol_desde_76":
        return 1 - math.exp(-0.21 * lam)
    if obj == "mas_1.5_2a_parte":
        l2 = 0.55 * lam
        return 1 - math.exp(-l2) * (1 + l2)


RASGOS_OBJ = {   # qué factores se prueban para cada objetivo (local h_, visitante a_)
    "gol_1a_parte": ["h_segunda_f", "a_segunda_f", "h_segunda_c", "a_segunda_c"],
    "gol_desde_76": ["h_tardio_f", "a_tardio_f", "h_tardio_c", "a_tardio_c"],
    "mas_1.5_2a_parte": ["h_segunda_f", "a_segunda_f", "h_segunda_c", "a_segunda_c"],
    "gana_local": ["h_remonta", "a_remonta", "h_aguanta", "a_aguanta", "h_marca_primero", "a_marca_primero",
                   "h_descanso", "a_descanso", "h_europa_7d", "a_europa_7d", "h_tardio_f", "a_tardio_f"],
    "empate": ["h_remonta", "a_remonta", "h_aguanta", "a_aguanta", "h_descanso", "a_descanso", "h_europa_7d", "a_europa_7d"],
    "gana_visitante": ["h_remonta", "a_remonta", "h_aguanta", "a_aguanta", "h_marca_primero", "a_marca_primero",
                       "h_descanso", "a_descanso", "h_europa_7d", "a_europa_7d", "a_tardio_f", "h_tardio_f"],
    "mas_2.5": ["h_descanso", "a_descanso", "h_europa_7d", "a_europa_7d", "h_rojas", "a_rojas", "h_tardio_f", "a_tardio_f"],
    "ambos_marcan": ["h_remonta", "a_remonta", "h_descanso", "a_descanso", "h_europa_7d", "a_europa_7d"],
}


def logit(p):
    p = min(max(p, 1e-4), 1 - 1e-4)
    return math.log(p / (1 - p))


def ajustar(X, Y, iters=600, lr=0.3, l2=0.01):
    """Regresión logística por descenso de gradiente (con un poco de L2 para no sobreajustar)."""
    w = [0.0] * len(X[0])
    w[1] = 1.0
    n = len(Y)
    for _ in range(iters):
        g = [0.0] * len(w)
        for x, y in zip(X, Y):
            z = sum(a * b for a, b in zip(w, x))
            p = 1 / (1 + math.exp(-max(min(z, 30), -30)))
            e = p - y
            for j, xj in enumerate(x):
                g[j] += e * xj
        w = [wj - lr * (gj / n + (l2 * wj if j > 1 else 0)) for j, (wj, gj) in enumerate(zip(w, g))]
    return w


def pred(w, x):
    z = sum(a * b for a, b in zip(w, x))
    return 1 / (1 + math.exp(-max(min(z, 30), -30)))


def main():
    import picks
    h = picks.historial()
    crudos = {}
    for ps in h.values():
        for p in ps:
            crudos[p["id"]] = p
    partidos = C.cargar()
    _, params, _ = C.correr(partidos)
    hist = defaultdict(list)
    filas = []
    for m in partidos:
        p = crudos.get(m["id"])
        if not p or not p.get("eventos"):
            continue
        g = goles_partido(p)
        par = params.get(m["id"])
        hr, ar = hist[m["h"]], hist[m["a"]]
        if par and par.get("mix") and len(hr) >= 6 and len(ar) >= 6 and m["fecha"] >= C.DESDE_EVAL \
                and sum(1 for _, t in g) == m["gh"] + m["ga"]:
            lh, la = par["mix"]
            P = M.mercados_goles(M.matriz_goles(lh, la))
            fh, fa = rasgos(hr, m["fecha"]), rasgos(ar, m["fecha"])
            feats = {**{"h_" + k: v for k, v in fh.items()}, **{"a_" + k: v for k, v in fa.items()}}
            ys = {o: int(bool(f(m, g))) for o, (f, _) in OBJETIVOS.items()}
            bases = {o: prob_base(o, P, lh, la) for o in OBJETIVOS}
            filas.append((m["fecha"], m["id"], m["liga"], feats, bases, ys))
        hist[m["h"]].insert(0, resumen_equipo(p, m["h"], True))
        hist[m["a"]].insert(0, resumen_equipo(p, m["a"], False))
    filas.sort(key=lambda f: f[0])
    corte = len(filas) // 2
    res = {"partidos": len(filas), "desde": filas[0][0][:10], "hasta": filas[-1][0][:10], "objetivos": {}}
    for obj, rs in RASGOS_OBJ.items():
        tr, te = filas[:corte], filas[corte:]
        # normalizar rasgos con la parte de entrenamiento
        med = {r: sum(f[3][r] for f in tr) / len(tr) for r in rs}
        de = {r: (sum((f[3][r] - med[r]) ** 2 for f in tr) / len(tr)) ** 0.5 or 1 for r in rs}
        X = lambda f, con: [1.0, logit(f[4][obj])] + ([(f[3][r] - med[r]) / de[r] for r in rs] if con else [])
        w0 = ajustar([X(f, False) for f in tr], [f[5][obj] for f in tr])
        w1 = ajustar([X(f, True) for f in tr], [f[5][obj] for f in tr])
        y = [f[5][obj] for f in te]
        p_mod = [f[4][obj] for f in te]
        p0 = [pred(w0, X(f, False)) for f in te]
        p1 = [pred(w1, X(f, True)) for f in te]
        d = [(a - yy) ** 2 - (b - yy) ** 2 for a, b, yy in zip(p1, p0, y)]
        rnd = random.Random(5)
        sims = sorted(sum(d[rnd.randrange(len(d))] for _ in d) / len(d) for _ in range(800))
        res["objetivos"][obj] = {
            "n_prueba": len(te), "tasa": round(sum(y) / len(y), 3),
            "brier_modelo_tal_cual": round(C.brier(p_mod, y), 5),
            "brier_modelo_recalibrado": round(C.brier(p0, y), 5),
            "brier_con_factores": round(C.brier(p1, y), 5),
            "mejora_factores": round(sum(d) / len(d), 5), "ic95": [round(sims[20], 5), round(sims[779], 5)],
            "pesos": {r: round(wv, 3) for r, wv in zip(rs, w1[2:])},
        }
    # perfiles de los equipos de hoy (lunes 21/12) y de los grandes
    nombres = {}
    for ps in h.values():
        for p in ps:
            for s in ("local", "visitante"):
                nombres[p[s]["nombre"]] = p[s]["id"]
    res["perfiles"] = {n: perfil(hist[nombres[n]]) for n in
                       ("Chelsea", "Aston Villa", "Athletic Club", "Real Betis", "Benfica", "FC Porto", "Rio Ave",
                        "Famalicao", "Real Madrid", "Barcelona", "Atletico Madrid", "Arsenal", "Manchester City",
                        "Liverpool", "Inter", "Napoli", "Bayern München") if n in nombres}
    # liga: reparto medio de goles por tramos
    todos = [m for f in filas for m in []]
    (RAIZ / "informes" / "factores_21dic.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    for o, x in res["objetivos"].items():
        print(f"{o:18s} n={x['n_prueba']} tasa={x['tasa']} Brier tal cual {x['brier_modelo_tal_cual']} recalib "
              f"{x['brier_modelo_recalibrado']} +factores {x['brier_con_factores']} mejora {x['mejora_factores']} IC {x['ic95']}")
        print("    pesos", x["pesos"])
    for n, pf in res["perfiles"].items():
        if pf:
            print(n, {k: pf[k] for k in ("partidos", "goles_favor", "tramos_favor", "pct_favor_76+", "pct_favor_2a_parte",
                                          "marca_primero", "si_marca_primero_gana", "si_le_marcan_primero_puntua",
                                          "tramos_contra", "pct_contra_76+")})


if __name__ == "__main__":
    main()
