"""20/12 (Marcos: «sí» a enseñarle jugadores a El Becario). Modelo de jugador (tiros, tiros a puerta, faltas cometidas)
y su backtest walk-forward frente a lo que usa hoy el bot. NO toca la publicación.

Modelo (por jugador y estadística):
  - ritmo por 90' con media ponderada (vida media 6 partidos, últimos 15 con minutos), encogido hacia el ritmo medio
    de su posición (peso = 270 minutos);
  - minutos esperados SI ES TITULAR (la regla del canal: picks de jugador solo con alineación confirmada): media de sus
    últimos 8 partidos de 45' o más (si no hay, 80');
  - contexto del partido: × (tiros/faltas que se esperan de su equipo hoy según la binomial negativa de equipo) /
    (lo que suele hacer su equipo);
  - Poisson con esa media → P(llega a N).
«Actual» = lo que hace hoy el bot (threads_locas.frec_jugador + picks_datos.encoge): % de veces que llegó a N en sus
últimos 10 partidos de 45'+ (mínimo 5), encogido (a + 5·0,65)/(n + 5).

  python3 backtest/jugadores.py   → informes/backtest_jugadores_20dic.json
"""
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "backtest"))
import correr as C   # noqa: E402
import modelos as M  # noqa: E402

STATS_J = {"tiros": "tiros", "a_puerta": "a_puerta", "faltas": "faltas_c"}
EQUIPO = {"tiros": "tiros", "a_puerta": "a_puerta", "faltas": "faltas"}      # stat de equipo para el contexto
CLAVE_EQ = {"tiros": ("tf", "th", "ta"), "a_puerta": ("sf", "sh", "sa"), "faltas": ("ff", "fh", "fa")}
LINEAS = {"tiros": (1, 2, 3), "a_puerta": (1, 2), "faltas": (1, 2)}
VIDA, MAXP, PESO_POS = 6, 15, 270.0
MIN_PREVIOS_J = 5


def ritmo(recs, campo, prior90):
    """Ritmo por 90' encogido hacia el de su posición. recs: del más reciente al más antiguo."""
    num = den = 0.0
    for i, r in enumerate([r for r in recs if r["min"] > 0][:MAXP]):
        w = 0.5 ** (i / VIDA)
        num += w * r[campo]
        den += w * r["min"] / 90.0
    return (num + prior90 * PESO_POS / 90.0) / (den + PESO_POS / 90.0)


def minutos_titular(recs):
    v = [r["min"] for r in recs if r["min"] >= 45][:8]
    return sum(v) / len(v) if v else 80.0


def p_llega(lam, n):
    return M.sobre(M.pois_pmf(lam, 30), n - 0.5)


def p_actual(recs, campo, n):
    v = [r for r in recs if r["min"] >= 45][:10]
    if len(v) < MIN_PREVIOS_J:
        return None
    a = sum(r[campo] >= n for r in v)
    return (a + 5 * 0.65) / (len(v) + 5)


class Posiciones:
    """Ritmo medio por 90' de cada posición y estadística, con lo jugado hasta ahora."""
    def __init__(self):
        self.s = defaultdict(lambda: [0.0, 0.0])

    def ritmo(self, pos, campo):
        a, m = self.s[(pos, campo)]
        return a / (m / 90.0) if m > 900 else {"tiros": 1.0, "a_puerta": 0.35, "faltas_c": 1.1}[campo]

    def anotar(self, pos, campo, v, mins):
        self.s[(pos, campo)][0] += v
        self.s[(pos, campo)][1] += mins


def cargar_jugadores():
    import picks
    h = picks.historial()
    out = {}
    for ps in h.values():
        for p in ps:
            if p.get("jugadores"):
                out[p["id"]] = p["jugadores"]
    return out


PRED = {}   # (partido, jugador, campo, n) → probabilidad del modelo (para cruzar con cuotas reales)


def correr(partidos=None):
    partidos = partidos or C.cargar()
    _, params, _ = C.correr(partidos)
    jug = cargar_jugadores()
    hj = defaultdict(list)          # jugador → registros
    he = defaultdict(list)          # equipo → valores de equipo (tiros, a puerta, faltas) del más reciente
    pos = Posiciones()
    filas = []
    for m in partidos:
        js = jug.get(m["id"]) or {}
        par = params.get(m["id"]) or {}
        for lado, eq, riv in (("h", m["h"], m["a"]), ("a", m["a"], m["h"])):
            for j in js.get(str(eq)) or []:
                if (j.get("min") or 0) <= 45 or m["fecha"] < C.DESDE_EVAL:   # titular aproximado: más de 45' (no hay dato de titular)
                    continue
                recs = hj[j["id"]]
                if len([r for r in recs if r["min"] >= 45]) < MIN_PREVIOS_J:
                    continue
                for st, campo in STATS_J.items():
                    y = j.get(campo)
                    if y is None:
                        continue
                    mu_eq = (par.get(EQUIPO[st]) or (None, None))[0 if lado == "h" else 1]
                    hab = [v[st] for v in he[eq][:10] if v.get(st) is not None]
                    if mu_eq is None or len(hab) < 4:
                        continue
                    ctx = mu_eq / (sum(hab) / len(hab)) if sum(hab) else 1.0
                    lam = ritmo(recs, campo, pos.ritmo(j.get("pos") or "M", campo)) * minutos_titular(recs) / 90.0
                    for n in LINEAS[st]:
                        pa = p_actual(recs, campo, n)
                        if pa is None:
                            continue
                        PRED[(m["id"], j["id"], campo, n)] = p_llega(lam * ctx, n)
                        pr = {"Actual (frecuencia últimos 10)": pa,
                              "Modelo por minutos": p_llega(lam, n),
                              "Modelo por minutos + contexto": p_llega(lam * ctx, n)}
                        filas.append((st, f"{n}+", m["id"], m["liga"], m["fecha"], int(y >= n),
                                      {k: min(max(v, .005), .995) for k, v in pr.items()}))
        # aprender del partido
        for lado, eq in (("h", m["h"]), ("a", m["a"])):
            he[eq].insert(0, {st: C._f(m[CLAVE_EQ[st][1 if lado == "h" else 2]]) for st in CLAVE_EQ})
            for j in js.get(str(eq)) or []:
                mins = j.get("min") or 0
                if mins <= 0:
                    continue
                r = {"min": mins}
                for campo in STATS_J.values():
                    r[campo] = j.get(campo) or 0
                    pos.anotar(j.get("pos") or "M", campo, r[campo], mins)
                hj[j["id"]].insert(0, r)
    return filas


def estado(partidos=None):
    """Lo aprendido hasta hoy: historia de cada jugador, de cada equipo, ritmos por posición y plantilla reciente."""
    partidos = partidos or C.cargar()
    jug = cargar_jugadores()
    hj, he, pos = defaultdict(list), defaultdict(list), Posiciones()
    plantilla = defaultdict(dict)    # equipo → {id jugador: (nombre, pos, fecha última vez)}
    for m in partidos:
        js = jug.get(m["id"]) or {}
        for lado, eq in (("h", m["h"]), ("a", m["a"])):
            he[eq].insert(0, {st: C._f(m[CLAVE_EQ[st][1 if lado == "h" else 2]]) for st in CLAVE_EQ})
            for j in js.get(str(eq)) or []:
                mins = j.get("min") or 0
                if mins <= 0:
                    continue
                r = {"min": mins}
                for campo in STATS_J.values():
                    r[campo] = j.get(campo) or 0
                    pos.anotar(j.get("pos") or "M", campo, r[campo], mins)
                hj[j["id"]].insert(0, r)
                plantilla[eq][j["id"]] = (j.get("nombre") or "", j.get("pos") or "M", m["fecha"])
    return hj, he, pos, plantilla


def prob_jugador(est, eq, lado, par, nombre, st, n, mismo):
    """P(el jugador llega a n en st) SI ES TITULAR, o None si no se le encuentra o hay pocos datos."""
    hj, he, pos, plantilla = est
    cand = [(pid, d) for pid, d in plantilla.get(eq, {}).items() if mismo(d[0], nombre)]
    if len(cand) != 1:
        return None
    pid, (nom, ps, _) = cand[0]
    recs = hj.get(pid) or []
    if len([r for r in recs if r["min"] >= 45]) < MIN_PREVIOS_J:
        return None
    campo = STATS_J[st]
    hab = [v[st] for v in he.get(eq, [])[:10] if v.get(st) is not None]
    mu_eq = ((par or {}).get(EQUIPO[st]) or (None, None))[0 if lado == "h" else 1]
    ctx = mu_eq / (sum(hab) / len(hab)) if mu_eq and len(hab) >= 4 and sum(hab) else 1.0
    lam = ritmo(recs, campo, pos.ritmo(ps, campo)) * minutos_titular(recs) / 90.0 * ctx
    return p_llega(lam, n)


def main():
    filas = correr()
    modelos = ["Actual (frecuencia últimos 10)", "Modelo por minutos", "Modelo por minutos + contexto"]
    res = {}
    for st in STATS_J:
        F = [f for f in filas if f[0] == st]
        if not F:
            continue
        r = C.resumen(F, modelos)
        orden = sorted(modelos, key=lambda mo: r["modelos"][mo]["brier"])
        r["orden"] = orden
        r["mejor_vs_actual"] = [round(x, 5) for x in C.bootstrap_dif(F, orden[0], modelos[0])]
        r["mejor_vs_segundo"] = [round(x, 5) for x in C.bootstrap_dif(F, orden[0], orden[1])]
        fechas = sorted({f[4] for f in F})
        cortes = [fechas[len(fechas) // 3], fechas[2 * len(fechas) // 3]]
        r["bloques"] = {}
        for i, (lo, hi) in enumerate(((None, cortes[0]), (cortes[0], cortes[1]), (cortes[1], None))):
            B = [f for f in F if (lo is None or f[4] >= lo) and (hi is None or f[4] < hi)]
            rb = C.resumen(B, modelos)
            r["bloques"][f"bloque{i + 1}"] = {mo: rb["modelos"][mo]["brier"] for mo in modelos}
        r["lineas"] = {}
        for ln in sorted({f[1] for f in F}):
            L_ = [f for f in F if f[1] == ln]
            rl = C.resumen(L_, modelos)
            r["lineas"][ln] = {"n": rl["n_filas"], "tasa": rl["tasa_real"],
                               **{mo: rl["modelos"][mo]["brier"] for mo in modelos}}
        r["calibracion"] = {mo: C.tramos([f[6][mo] for f in F], [f[5] for f in F]) for mo in (orden[0], modelos[0])}
        res[st] = r
    (RAIZ / "informes" / "backtest_jugadores_20dic.json").write_text(json.dumps(res, ensure_ascii=False, indent=1),
                                                                    encoding="utf-8")
    for st, r in res.items():
        print(f"\n== {st}: {r['n_filas']} predicciones (jugó más de 45'), tasa real {r['tasa_real']}")
        for mo in r["orden"]:
            x = r["modelos"][mo]
            print(f"  {mo:32s} Brier {x['brier']:.4f} LogLoss {x['logloss']:.4f} ECE {x['ece']:.3f} media {x['media_estimada']}")
        print("  mejor vs actual:", r["mejor_vs_actual"], "| vs 2.º:", r["mejor_vs_segundo"])
        print("  bloques:", r["bloques"])
        print("  líneas:", r["lineas"])


if __name__ == "__main__":
    main()
