"""20/12 (Marcos, fases 2-4). Backtest walk-forward de los modelos candidatos frente al modelo actual del bot.

  python3 backtest/correr.py            → informes/backtest_20dic.json (+ resumen en pantalla)

Mismos partidos y mismos resultados para todos los modelos de cada mercado: si un modelo no puede predecir un
partido (pocos datos), ese partido sale de la comparación de ese mercado para TODOS.
No toca nada del bot ni de la publicación.
"""
import json
import math
import random
import sys
from collections import defaultdict
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "backtest"))
import modelos as M   # noqa: E402

DESDE_EVAL = "2026-08-15"
MIN_PREVIOS = 6
BIG5 = {39, 140, 135, 78, 61}
EUROPA = {2, 3, 848}
FEMENINO = {525, 142}
NOMBRE_GRUPO = {"big5": "5 grandes ligas", "europa": "Champions/Europa/Conference", "femenino": "Femenino",
                "resto": "Resto (2.ª división, otras ligas, copas, selecciones)"}


def grupo(liga):
    return "big5" if liga in BIG5 else "europa" if liga in EUROPA else "femenino" if liga in FEMENINO else "resto"


# ───────────────────────── datos ─────────────────────────
def cargar():
    import picks
    h = picks.historial()
    vistos = {}
    for ps in h.values():
        for p in ps:
            vistos[p["id"]] = p
    out = []
    for p in sorted(vistos.values(), key=lambda p: p["fecha"]):
        g = p.get("goles_90") or p.get("goles")
        if not g or g[0] is None:
            continue
        hi, ai = p["local"]["id"], p["visitante"]["id"]
        st = p.get("stats") or {}
        sh, sa = st.get(str(hi)) or {}, st.get(str(ai)) or {}
        out.append({"id": p["id"], "fecha": p["fecha"], "liga": p["liga"], "h": hi, "a": ai,
                    "hn": p["local"].get("nombre"), "an": p["visitante"].get("nombre"),
                    "gh": g[0], "ga": g[1],
                    "xh": sh.get("xg"), "xa": sa.get("xg"),
                    "ch": sh.get("corners"), "ca": sa.get("corners"), "th": sh.get("tiros"), "ta": sa.get("tiros"),
                    "sh": sh.get("a_puerta"), "sa": sa.get("a_puerta"), "fh": sh.get("faltas"), "fa": sa.get("faltas")})
    return out


def _f(x):
    try:
        return None if x is None else float(x)
    except (TypeError, ValueError):
        return None


def registro(m, casa):
    a, b = ("h", "a") if casa else ("a", "h")
    g = lambda k, s: _f(m[k + s])
    return {"casa": casa, "liga": m["liga"], "fecha": m["fecha"],
            "gf": m["g" + a], "gc": m["g" + b], "xgf": g("x", a), "xgc": g("x", b),
            "cf": g("c", a), "cc": g("c", b), "tf": g("t", a), "tc": g("t", b),
            "sf": g("s", a), "sc": g("s", b), "ff": g("f", a), "fc": g("f", b)}


# ───────────────────────── mercados ─────────────────────────
def _gt(a, b):
    return None if a is None or b is None else a > b


def mercados():
    """(familia, clave, descripción, resultado(m), f_loc, f_vis, clave_modelo)."""
    out = []
    G = lambda k: (lambda r: r[k])
    for L in (1.5, 2.5, 3.5):
        f = lambda r, L=L: r["gf"] + r["gc"] > L
        out.append(("goles", f"tot>{L}", f"Más de {L} goles", lambda m, L=L: m["gh"] + m["ga"] > L, f, f, f"tot>{L}"))
    fb = lambda r: r["gf"] > 0 and r["gc"] > 0
    out.append(("goles", "btts", "Ambos marcan", lambda m: m["gh"] > 0 and m["ga"] > 0, fb, fb, "btts"))
    for L in (0.5, 1.5):
        out.append(("goles", f"loc>{L}", f"Local marca más de {L}", lambda m, L=L: m["gh"] > L,
                    lambda r, L=L: r["gf"] > L, lambda r, L=L: r["gc"] > L, f"loc>{L}"))
        out.append(("goles", f"vis>{L}", f"Visitante marca más de {L}", lambda m, L=L: m["ga"] > L,
                    lambda r, L=L: r["gc"] > L, lambda r, L=L: r["gf"] > L, f"vis>{L}"))
    out += [
        ("resultado", "1", "Gana el local", lambda m: m["gh"] > m["ga"], lambda r: r["gf"] > r["gc"], lambda r: r["gf"] < r["gc"], "1"),
        ("resultado", "X", "Empate", lambda m: m["gh"] == m["ga"], lambda r: r["gf"] == r["gc"], lambda r: r["gf"] == r["gc"], "X"),
        ("resultado", "2", "Gana el visitante", lambda m: m["gh"] < m["ga"], lambda r: r["gf"] < r["gc"], lambda r: r["gf"] > r["gc"], "2"),
        ("resultado", "1X", "Local o empate", lambda m: m["gh"] >= m["ga"], lambda r: r["gf"] >= r["gc"], lambda r: r["gf"] <= r["gc"], "1X"),
        ("resultado", "X2", "Visitante o empate", lambda m: m["gh"] <= m["ga"], lambda r: r["gf"] <= r["gc"], lambda r: r["gf"] >= r["gc"], "X2"),
    ]
    lineas = {"corners": ((8.5, 9.5, 10.5), (3.5, 4.5, 5.5), (3.5, 4.5)),
              "tiros": ((21.5, 24.5), (10.5, 12.5), (9.5, 11.5)),
              "a_puerta": ((7.5, 8.5), (3.5, 4.5), (2.5, 3.5)),
              "faltas": ((21.5, 24.5), (10.5, 11.5), (10.5, 11.5))}
    pref = {"corners": "c", "tiros": "t", "a_puerta": "s", "faltas": "f"}
    for fam, (tots, locs, viss) in lineas.items():
        p = pref[fam]
        kf, kc = p + "f", p + "c"
        for L in tots:
            ft = lambda r, L=L, kf=kf, kc=kc: None if r[kf] is None or r[kc] is None else r[kf] + r[kc] > L
            out.append((fam, f"tot>{L}", f"Más de {L} en el partido",
                        lambda m, L=L, p=p: None if m[p + "h"] is None or m[p + "a"] is None else m[p + "h"] + m[p + "a"] > L,
                        ft, ft, f"tot>{L}"))
        for L in locs:
            out.append((fam, f"loc>{L}", f"Local más de {L}", lambda m, L=L, p=p: _gt(m[p + "h"], L),
                        lambda r, L=L, kf=kf: _gt(r[kf], L), lambda r, L=L, kc=kc: _gt(r[kc], L), f"loc>{L}"))
        for L in viss:
            out.append((fam, f"vis>{L}", f"Visitante más de {L}", lambda m, L=L, p=p: _gt(m[p + "a"], L),
                        lambda r, L=L, kc=kc: _gt(r[kc], L), lambda r, L=L, kf=kf: _gt(r[kf], L), f"vis>{L}"))
        out.append((fam, "loc_mas", "El local hace más", lambda m, p=p: _gt(m[p + "h"], m[p + "a"]),
                    lambda r, kf=kf, kc=kc: _gt(r[kf], r[kc]), lambda r, kf=kf, kc=kc: _gt(r[kc], r[kf]), "loc_mas"))
        out.append((fam, "vis_mas", "El visitante hace más", lambda m, p=p: _gt(m[p + "a"], m[p + "h"]),
                    lambda r, kf=kf, kc=kc: _gt(r[kc], r[kf]), lambda r, kf=kf, kc=kc: _gt(r[kf], r[kc]), "vis_mas"))
    return out


def probs_conteo(mh, ma, r):
    n = 60 if max(mh, ma) > 8 else 35
    ph, pa = M.nb_pmf(mh, r, n), M.nb_pmf(ma, r, n)
    tot = M.suma(ph, pa)
    P = {}
    for L in (2.5, 3.5, 4.5, 5.5, 9.5, 10.5, 11.5, 12.5):
        P[f"loc>{L}"], P[f"vis>{L}"] = M.sobre(ph, L), M.sobre(pa, L)
    for L in (7.5, 8.5, 9.5, 10.5, 21.5, 24.5):
        P[f"tot>{L}"] = M.sobre(tot, L)
    P["loc_mas"], P["vis_mas"] = M.mayor(ph, pa), M.mayor(pa, ph)
    return P


# ───────────────────────── estimadores walk-forward ─────────────────────────
class Dispersion:
    """r de la binomial negativa con los errores de predicciones ANTERIORES (método de momentos)."""
    def __init__(self):
        self.d = defaultdict(list)
        self.r = defaultdict(lambda: 10.0)

    def anotar(self, stat, y, mu):
        self.d[stat].append((y, mu))
        if len(self.d[stat]) % 200 == 0:
            v = self.d[stat][-3000:]
            mm = sum(m for _, m in v) / len(v)
            m2 = sum(m * m for _, m in v) / len(v)
            e2 = sum((y - m) ** 2 for y, m in v) / len(v)
            exceso = e2 - mm
            self.r[stat] = min(max(m2 / exceso, 1.5), 1e6) if exceso > 0 else 1e6


class Rho:
    """ρ de Dixon-Coles con partidos ANTERIORES (máxima verosimilitud en rejilla, fórmula cerrada)."""
    def __init__(self):
        self.d, self.rho = [], 0.0

    def anotar(self, lh, la, gh, ga):
        self.d.append((lh, la, gh, ga))
        if len(self.d) % 150 == 0:
            v = self.d[-2000:]
            mejor, best = None, 0.0
            for k in range(-12, 7):
                rho = k * 0.02
                ll = 0.0
                for lh_, la_, x, y in v:
                    p00, p01 = math.exp(-lh_ - la_), math.exp(-lh_ - la_) * la_
                    p10, p11 = math.exp(-lh_ - la_) * lh_, math.exp(-lh_ - la_) * lh_ * la_
                    z = 1 - lh_ * la_ * rho * p00 + lh_ * rho * p01 + la_ * rho * p10 - rho * p11
                    t = {(0, 0): 1 - lh_ * la_ * rho, (0, 1): 1 + lh_ * rho, (1, 0): 1 + la_ * rho, (1, 1): 1 - rho}.get((x, y), 1.0)
                    ll += math.log(max(t, 1e-9) / z)
                if mejor is None or ll > mejor:
                    mejor, best = ll, rho
            self.rho = best


def predecir(hrec, arec, liga, L, D, R):
    """(probabilidades de goles por modelo, de conteos por estadística, parámetros) para un partido, con lo que se sabe."""
    pr_g, pr_c, par = {}, {}, None
    if len(hrec) >= MIN_PREVIOS and len(arec) >= MIN_PREVIOS:
        lg = M.medias_partido(hrec, arec, liga, "goles", L)
        lgc = M.medias_partido(hrec, arec, liga, "goles", L, casa_fuera=True)
        lx = M.medias_partido(hrec, arec, liga, "xg", L)
        pr_g["Poisson goles"] = M.mercados_goles(M.matriz_goles(lg[0], lg[1]))
        pr_g["Poisson goles casa/fuera"] = M.mercados_goles(M.matriz_goles(lgc[0], lgc[1]))
        mix = None
        if lx[2] >= 4:
            pr_g["Poisson xG"] = M.mercados_goles(M.matriz_goles(lx[0], lx[1]))
            mix = ((lg[0] + lx[0]) / 2, (lg[1] + lx[1]) / 2)
            pr_g["Poisson goles+xG"] = M.mercados_goles(M.matriz_goles(*mix))
            pr_g["Dixon-Coles goles+xG"] = M.mercados_goles(M.matriz_goles(mix[0], mix[1], R.rho))
        par = {"goles": lg, "mix": mix, "rho": R.rho}
        for stat in ("corners", "tiros", "a_puerta", "faltas"):
            mu = M.medias_partido(hrec, arec, liga, stat, L)
            muc = M.medias_partido(hrec, arec, liga, stat, L, casa_fuera=True)
            if mu[2] >= 4:
                pr_c[stat] = {"Poisson": probs_conteo(mu[0], mu[1], None),
                              "Binomial negativa": probs_conteo(mu[0], mu[1], D.r[stat]),
                              "Binomial negativa casa/fuera": probs_conteo(muc[0], muc[1], D.r[stat]),
                              "_mu": mu}
                par[stat] = (mu[0], mu[1], D.r[stat])
    return pr_g, pr_c, par


# ───────────────────────── bucle principal ─────────────────────────
MODELOS_GOLES = ["Actual (frecuencia, peor lado)", "Frecuencia Bayes", "Frecuencia casa/fuera", "Base de la liga",
                 "Poisson goles", "Poisson goles casa/fuera", "Poisson xG", "Poisson goles+xG", "Dixon-Coles goles+xG"]
MODELOS_CONTEO = ["Actual (frecuencia, peor lado)", "Frecuencia Bayes", "Frecuencia casa/fuera", "Base de la liga",
                  "Poisson", "Binomial negativa", "Binomial negativa casa/fuera"]


def correr(partidos=None, solo_estado=False):
    partidos = partidos or cargar()
    L, D, R = M.Liga(), Dispersion(), Rho()
    hist = defaultdict(list)    # equipo → registros, el más reciente primero
    MK = mercados()
    filas = []                  # (familia, clave, partido, liga, fecha, y, {modelo: p})
    params = {}                 # partido → parámetros (para el EV con cuotas)
    for m in partidos:
        hrec, arec = hist[m["h"]], hist[m["a"]]
        evaluar = not solo_estado and m["fecha"] >= DESDE_EVAL and len(hrec) >= MIN_PREVIOS and len(arec) >= MIN_PREVIOS
        pr_g, pr_c, par = predecir(hrec, arec, m["liga"], L, D, R)
        if par:
            params[m["id"]] = par
        if evaluar:
            for fam, clave, _, res, fl, fv, km in MK:
                y = res(m)
                if y is None:
                    continue
                base = L.tasa(m["liga"], f"{fam}:{clave}", glob=0.5)
                p = {"Actual (frecuencia, peor lado)": M.p_actual(hrec, arec, fl, fv),
                     "Frecuencia Bayes": M.p_bayes(hrec, arec, fl, fv, base),
                     "Frecuencia casa/fuera": M.p_bayes(hrec, arec, fl, fv, base, casa_fuera=True),
                     "Base de la liga": base}
                if fam in ("goles", "resultado"):
                    for nm in MODELOS_GOLES[4:]:
                        p[nm] = (pr_g.get(nm) or {}).get(km)
                else:
                    pc = pr_c.get(fam) or {}
                    for nm in MODELOS_CONTEO[4:]:
                        p[nm] = (pc.get(nm) or {}).get(km)
                if any(v is None for v in p.values()):
                    continue
                filas.append((fam, clave, m["id"], m["liga"], m["fecha"], int(bool(y)),
                              {k: min(max(v, 0.005), 0.995) for k, v in p.items()}))
        # ── después de predecir: aprender del partido ──
        if m["id"] in params:
            if params[m["id"]]["mix"]:
                R.anotar(*params[m["id"]]["mix"], m["gh"], m["ga"])
            for stat, (pre) in (("corners", "c"), ("tiros", "t"), ("a_puerta", "s"), ("faltas", "f")):
                if stat in params[m["id"]] and m[pre + "h"] is not None and m[pre + "a"] is not None:
                    mh, ma, _ = params[m["id"]][stat]
                    D.anotar(stat, float(m[pre + "h"]), mh)
                    D.anotar(stat, float(m[pre + "a"]), ma)
        for fam, clave, _, res, *_ in MK:
            y = res(m)
            if y is not None:
                b = L.base[(m["liga"], f"{fam}:{clave}")]
                b[0] += int(bool(y))
                b[1] += 1
        for stat, pre in (("goles", "g"), ("xg", "x"), ("corners", "c"), ("tiros", "t"), ("a_puerta", "s"), ("faltas", "f")):
            L.anotar(m["liga"], "local", stat, _f(m[pre + "h"]))
            L.anotar(m["liga"], "visitante", stat, _f(m[pre + "a"]))
        hist[m["h"]].insert(0, registro(m, True))
        hist[m["a"]].insert(0, registro(m, False))
    if solo_estado:
        return hist, L, D, R
    return filas, params, {"rho": R.rho, "r": dict(D.r)}


# ───────────────────────── métricas ─────────────────────────
def brier(ps, ys):
    return sum((p - y) ** 2 for p, y in zip(ps, ys)) / len(ys)


def logloss(ps, ys):
    return -sum(y * math.log(p) + (1 - y) * math.log(1 - p) for p, y in zip(ps, ys)) / len(ys)


def ece(ps, ys, nb=10):
    b = defaultdict(lambda: [0.0, 0.0, 0])
    for p, y in zip(ps, ys):
        k = min(int(p * nb), nb - 1)
        b[k][0] += p
        b[k][1] += y
        b[k][2] += 1
    return sum(abs(s - o) for s, o, n in b.values()) / len(ys)


def tramos(ps, ys):
    b = defaultdict(lambda: [0.0, 0.0, 0])
    for p, y in zip(ps, ys):
        k = min(int(p * 10), 9)
        b[k][0] += p
        b[k][1] += y
        b[k][2] += 1
    return {f"{k / 10:.1f}-{(k + 1) / 10:.1f}": {"n": n, "estimado": round(s / n, 3), "real": round(o / n, 3)}
            for k, (s, o, n) in sorted(b.items()) if n >= 20}


def bootstrap_dif(filas, a, b, reps=1000, semilla=7):
    """Diferencia de Brier (a − b) por partido (sumando sus mercados), remuestreando partidos. Negativo = a mejor."""
    por = defaultdict(lambda: [0.0, 0])
    for f in filas:
        p = f[6]
        por[f[2]][0] += (p[a] - f[5]) ** 2 - (p[b] - f[5]) ** 2
        por[f[2]][1] += 1
    v = list(por.values())
    tot_n = sum(n for _, n in v)
    media = sum(d for d, _ in v) / tot_n
    rnd = random.Random(semilla)
    sims = []
    for _ in range(reps):
        s = [v[rnd.randrange(len(v))] for _ in range(len(v))]
        sims.append(sum(d for d, _ in s) / sum(n for _, n in s))
    sims.sort()
    return media, sims[int(0.025 * reps)], sims[int(0.975 * reps)]


def resumen(filas, modelos):
    ys = [f[5] for f in filas]
    out = {"n_filas": len(filas), "n_partidos": len({f[2] for f in filas}), "tasa_real": round(sum(ys) / len(ys), 3),
           "modelos": {}}
    for mo in modelos:
        ps = [f[6][mo] for f in filas]
        out["modelos"][mo] = {"brier": round(brier(ps, ys), 5), "logloss": round(logloss(ps, ys), 5),
                              "ece": round(ece(ps, ys), 4), "media_estimada": round(sum(ps) / len(ps), 3)}
    return out


def analizar(filas):
    res = {}
    for fam, modelos in (("goles", MODELOS_GOLES), ("resultado", MODELOS_GOLES), ("corners", MODELOS_CONTEO),
                         ("tiros", MODELOS_CONTEO), ("a_puerta", MODELOS_CONTEO), ("faltas", MODELOS_CONTEO)):
        F = [f for f in filas if f[0] == fam]
        if not F:
            continue
        r = resumen(F, modelos)
        orden = sorted(modelos, key=lambda mo: r["modelos"][mo]["brier"])
        mejor, segundo = orden[0], orden[1]
        act = "Actual (frecuencia, peor lado)"
        r["orden"] = orden
        r["mejor_vs_actual"] = [round(x, 5) for x in bootstrap_dif(F, mejor, act)]
        r["mejor_vs_segundo"] = [round(x, 5) for x in bootstrap_dif(F, mejor, segundo)]
        r["mejor_vs_base"] = [round(x, 5) for x in bootstrap_dif(F, mejor, "Base de la liga")]
        # estabilidad: tres bloques de tiempo
        fechas = sorted({f[4] for f in F})
        cortes = [fechas[len(fechas) // 3], fechas[2 * len(fechas) // 3]]
        bloques = {}
        for i, (lo, hi) in enumerate(((None, cortes[0]), (cortes[0], cortes[1]), (cortes[1], None))):
            B = [f for f in F if (lo is None or f[4] >= lo) and (hi is None or f[4] < hi)]
            rb = resumen(B, [mejor, segundo, act, "Base de la liga"])
            bloques[f"bloque{i + 1}"] = {"desde": B[0][4][:10], "hasta": B[-1][4][:10], "n_partidos": rb["n_partidos"],
                                         **{mo: rb["modelos"][mo]["brier"] for mo in rb["modelos"]}}
        r["bloques"] = bloques
        r["grupos"] = {}
        for gname in NOMBRE_GRUPO:
            G = [f for f in F if grupo(f[3]) == gname]
            if len({f[2] for f in G}) >= 80:
                rg = resumen(G, modelos)
                og = sorted(modelos, key=lambda mo: rg["modelos"][mo]["brier"])
                r["grupos"][gname] = {"n_partidos": rg["n_partidos"], "mejor": og[0],
                                      "brier": {mo: rg["modelos"][mo]["brier"] for mo in (og[0], act, "Base de la liga")},
                                      "dif_mejor_vs_actual": [round(x, 5) for x in bootstrap_dif(G, og[0], act, reps=400)]}
        r["mercados"] = {}
        for clave in sorted({f[1] for f in F}):
            C = [f for f in F if f[1] == clave]
            rc = resumen(C, modelos)
            oc = sorted(modelos, key=lambda mo: rc["modelos"][mo]["brier"])
            r["mercados"][clave] = {"n": rc["n_filas"], "tasa_real": rc["tasa_real"], "mejor": oc[0],
                                    "brier": {mo: rc["modelos"][mo]["brier"] for mo in modelos},
                                    "dif_mejor_vs_actual": [round(x, 5) for x in bootstrap_dif(C, oc[0], act, reps=400)]}
        r["calibracion"] = {mo: tramos([f[6][mo] for f in F], [f[5] for f in F]) for mo in (mejor, act)}
        res[fam] = r
    return res


def main():
    partidos = cargar()
    filas, params, est = correr(partidos)
    res = analizar(filas)
    salida = {"partidos_historial": len(partidos), "desde_eval": DESDE_EVAL, "estimados_finales": est, "familias": res}
    (RAIZ / "informes" / "backtest_20dic.json").write_text(json.dumps(salida, ensure_ascii=False, indent=1), encoding="utf-8")
    for fam, r in res.items():
        print(f"\n== {fam}: {r['n_partidos']} partidos, {r['n_filas']} predicciones")
        for mo in r["orden"]:
            x = r["modelos"][mo]
            print(f"  {mo:34s} Brier {x['brier']:.4f}  LogLoss {x['logloss']:.4f}  ECE {x['ece']:.3f}")
        print("  mejor vs actual (IC95):", r["mejor_vs_actual"], "| vs 2.º:", r["mejor_vs_segundo"], "| vs base:", r["mejor_vs_base"])
    return filas, params


if __name__ == "__main__":
    main()
