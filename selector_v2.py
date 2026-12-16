"""16/12 (orden de Marcos «ORDEN COMPLETA Y DEFINITIVA», punto 2): que el bot elija COMO CLAUDE y con más variedad.

⚠️ NO ESTÁ ACTIVO. Solo sirve para enseñar a Marcos qué picks habría sacado (vista_previa) antes de activarlo.
Se activa cuando Marcos diga, con el ajuste «selector_v2» (panel/control.json); hasta entonces nadie lo llama
para publicar.

Diferencias con picks_datos.py (lo que usa ahora el bot):
  1. CASA/FUERA SEPARADOS. picks_datos mira los últimos 10 del equipo mezclando casa y fuera. Aquí, como hace Claude
     con StatsHub: el local con sus últimos partidos EN CASA y el visitante con los suyos FUERA.
  2. LO QUE CONCEDE EL RIVAL, en la misma línea («la Fiorentina saca 3+ córners fuera 8/10 y al Nápoles le sacan 3+
     en casa 8/10»).
  3. PROBABILIDAD COMO LA DE CLAUDE (docs_internos/ORDEN_SISTEMA_PICKS_11dic.md: «55-60 % lo propio + 40-45 % lo que
     concede el rival»), cada lado encogido hacia el 65 % si hay pocos partidos. picks_datos se queda con el PEOR de
     los dos lados (min), que es más duro y deja fuera casi todo.
  4. CONTEXTO DE COMPETICIÓN: solo competiciones permitidas ese día (grandes_ligas.liga_permitida y
     combis_dia.liga_conocida); en Europa, el ajuste de quién domina (picks_datos.ajuste_europa).
  5. LA CUOTA ES LA DE BET365 que trae el feed (datos/proximos/<fid>.json). Si la línea no está en el feed, no sale
     (hoy faltaba «Fiorentina más de 2 córners»: ver estado_orden_16dic.md).
  6. MÁS MERCADOS medidos (MERCADOS_NUEVOS): «más córners que el rival» (Corners 1x2), «gana y ambos marcan»
     (Results/Both Teams Score), «más de X goles y ambos marcan» (Total Goals/Both Teams To Score). Los dos últimos
     están prohibidos hoy por la regla de mercados («Both Teams» en el nombre): salen en la vista previa marcados
     «necesita tu OK», nunca en el canal.
El listón NO baja: sistema_picks.evaluar (75 % y 5 puntos de ventaja; jugador 85 %; +2,5 goles 78 % y 8 puntos).
"""
import json
import re
from collections import Counter
from datetime import datetime
from pathlib import Path

import picks_datos as PD
import sistema_picks as SP
from bot import DATOS, MADRID

N_VENUE = 10        # últimos 10 en el mismo campo (casa del local / fuera del visitante)
MIN_CASOS = 6       # con menos de 6 partidos en ese campo no se mide
PESO_PROPIO = 0.55  # Claude: 55-60 % lo propio + 40-45 % lo que concede el rival
SUELO_LADO = 0.60   # ningún lado puede estar por debajo del 60 % (si uno falla mucho, fuera)
MERCADOS_NUEVOS = ("Corners 1x2", "Results/Both Teams Score", "Total Goals/Both Teams To Score")
NECESITA_OK = ("Results/Both Teams Score", "Total Goals/Both Teams To Score")
# 16/12 (segunda orden, punto 2.3: «cada mercado debe tener su propio listón»). Mínimo de probabilidad por mercado; manda
# el más alto entre este y el de sistema_picks (75 %, 78 % para +2,5 goles, 85 % jugador). Los de resultado van más
# altos porque en el canal van 3 de 6 (registro del 11-15/12); los combinados nuevos, al 80 %.
LISTON_MERCADO = {
    "Match Winner": 0.78, "Double Chance": 0.78, "To Win Either Half": 0.78,
    "Both Teams Score": 0.77, "Goals Over/Under First Half": 0.77,
    "Goals Over/Under": 0.75, "Total - Home": 0.75, "Total - Away": 0.75,
    "Corners Over Under": 0.76, "Home Corners Over/Under": 0.75, "Away Corners Over/Under": 0.75,
    "Corners 1x2": 0.78, "Results/Both Teams Score": 0.80, "Total Goals/Both Teams To Score": 0.80,
}
# 16/12 (segunda orden, punto 4): líneas que el feed de bet365 casi nunca trae (una sola línea por equipo en córners):
# se miden igual y la línea MÁS ALTA que da 77 %+ sale como «sin cuota en el feed: mirar en bet365» (no se descarta)
LINEAS_SIN_FEED = {"Home Corners Over/Under": (1.5, 2.5, 3.5, 4.5, 5.5, 6.5),
                   "Away Corners Over/Under": (1.5, 2.5, 3.5, 4.5, 5.5),
                   "Corners Over Under": (6.5, 7.5, 8.5, 9.5, 10.5)}
PROB_SIN_FEED = 0.77   # el «Fiorentina más de 2 córners» del 16/12 (@1,40 en bet365) daba 77-78 %


def liston(m, o):
    return LISTON_MERCADO.get(m, SP.LISTON)


def filas_venue(hist, eq, casa):
    """Los últimos N_VENUE partidos del equipo en casa (casa=True) o fuera (casa=False), con el formato de picks_datos."""
    out = []
    for p in hist.get(eq, []):
        if not p.get("goles") or p["goles"][0] is None:
            continue
        if (p["local"]["id"] == eq) != casa:
            continue
        riv = p["visitante"]["id"] if casa else p["local"]["id"]
        gf, gc = p["goles"] if casa else p["goles"][::-1]
        d = p.get("descanso") or [None, None]
        hf, hc = ((d if casa else d[::-1]) if d and d[0] is not None else (None, None))
        s, r = p["stats"].get(str(eq)) or {}, p["stats"].get(str(riv)) or {}
        out.append({"gf": gf, "gc": gc, "hf": hf, "hc": hc, "c": s.get("corners"), "cr": r.get("corners"),
                    "t": s.get("tiros"), "tr": r.get("tiros")})
        if len(out) >= N_VENUE:
            break
    return out


def reglas_nuevas(m, o, L, V):
    """Mercados que picks_datos no mide. Mismo formato que picks_datos.reglas."""
    if m == "Corners 1x2" and o in ("Home", "Away"):
        mas = lambda x: None if x["c"] is None or x["cr"] is None else x["c"] > x["cr"]
        menos = lambda x: None if x["c"] is None or x["cr"] is None else x["c"] < x["cr"]
        return (mas, menos, f"{L} saca más córners que el {V}", "local") if o == "Home" else \
               (menos, mas, f"{V} saca más córners que el {L}", "visitante")
    if m == "Results/Both Teams Score" and o in ("Home/Yes", "Away/Yes"):
        g = lambda x: x["gf"] > x["gc"] and x["gc"] > 0
        p_ = lambda x: x["gf"] < x["gc"] and x["gf"] > 0
        return (g, p_, f"Gana el {L} y marcan los dos", "local") if o == "Home/Yes" else \
               (p_, g, f"Gana el {V} y marcan los dos", "visitante")
    mm = re.match(r"o/yes (\d+(?:\.\d+)?)$", str(o))
    if m == "Total Goals/Both Teams To Score" and mm:
        n = float(mm.group(1))
        f = lambda x: x["gf"] > 0 and x["gc"] > 0 and x["gf"] + x["gc"] > n
        return f, f, f"Más de {PD._n(n)} goles y marcan los dos en {L}–{V}", None
    return None


def encoge(a, n):
    return PD.encoge(a, n, "equipo")


def prob_claude(propio, rival):
    """55 % lo propio + 45 % lo que concede el rival (cada uno ya encogido)."""
    return round(PESO_PROPIO * propio + (1 - PESO_PROPIO) * rival, 3)


def de_partido(ex, hist, lo, hi, dia, desbloquear=False):
    pa = ex.get("partido") or {}
    if not pa:
        return []
    fid = pa["fixture"]["id"]
    liga = (pa.get("league") or {}).get("id")
    try:
        import grandes_ligas
        from combis_dia import liga_conocida, nombre_es
        if not grandes_ligas.liga_permitida(liga, dia) or not liga_conocida(liga, str(fid)):
            return []
        # 16/12: en Telegram, como la escalera: 5 grandes, Europa y sus copas (+ Segunda los días que toca);
        # nada de Copa de Portugal (Lourosa) ni ligas menores
        import escalera as E
        if liga not in E.ESCALERA_LIGAS and not (liga == grandes_ligas.SEGUNDA_ESP and grandes_ligas.dia_flojo(dia)):
            return []
    except Exception:
        from combis_dia import nombre_es
    ini = datetime.fromisoformat(pa["fixture"]["date"].replace("Z", "+00:00")).astimezone(MADRID)
    L, V = pa["teams"]["home"], pa["teams"]["away"]
    Ln, Vn = nombre_es(L["name"]), nombre_es(V["name"])
    casa_l, fuera_v = filas_venue(hist, L["id"], True), filas_venue(hist, V["id"], False)
    mw = {o: float(c) for o, c in (ex.get("cuotas") or {}).get("Match Winner") or [] if c}
    base = {"partido_id": fid, "fecha": ini.strftime("%Y-%m-%dT%H:%M"), "liga_id": liga,
            "competicion": (pa.get("league") or {}).get("name"), "local": Ln, "visitante": Vn, "selector": "v2"}
    out = []
    for m, ops in (ex.get("cuotas") or {}).items():
        if any(k in m for k in PD.FUERA) or "Player" in m:
            continue   # jugadores: siguen con picks_datos (8/10 de titular y alineación); aquí solo equipo/partido
        for o, c in ops:
            try:
                c = float(c)
            except (TypeError, ValueError):
                continue
            if not (lo <= c <= hi):
                continue
            r = PD.reglas(m, o, Ln, Vn) or reglas_nuevas(m, o, Ln, Vn)
            if not r:
                continue
            fl, fv, txt, lado = r
            a, b = PD.cuenta(casa_l, fl), PD.cuenta(fuera_v, fv)
            if a[1] < MIN_CASOS or b[1] < MIN_CASOS:
                continue
            pl, pv = encoge(*a), encoge(*b)
            if min(a[0] / a[1], b[0] / b[1]) < SUELO_LADO:
                continue
            propio, rival = (pv, pl) if lado == "visitante" else (pl, pv)
            prob = prob_claude(propio, rival)
            if liga in PD.EUROPA:
                prob = PD.ajuste_europa(prob, lado, m, o, mw)
            sel = f"{fid}|{m}|{o}"
            ev = SP.evaluar(sel, c, prob)
            if ev.get("ok") and prob < liston(m, o):   # listón propio del mercado
                ev = dict(ev, ok=False, motivo=f"listón de {m}: {liston(m, o):.0%}")
            if desbloquear == "todo":   # escalera_propuesta: todo lo permitido, sin listón (lo filtra ella)
                if ev.get("clase") != "prohibido" and m not in NECESITA_OK:
                    (e1, c1), (e2, c2) = ((Vn + " fuera", b), (Ln + " en casa", a)) if lado == "visitante" else \
                                         ((Ln + " en casa", a), (Vn + " fuera", b))
                    out.append(dict(base, mercado=m, opcion=o, cuota=c, texto=txt, prob=prob, ventaja=round(prob - 1 / c, 3),
                                    detalle=f"{e1} {c1[0]}/{c1[1]} · {e2} {c2[0]}/{c2[1]}"))
                continue
            if desbloquear:   # solo para contar lo que hoy está prohibido y pasaría el listón (no se publica nunca)
                if ev.get("clase") == "prohibido" and prob >= SP.LISTON and prob - 1 / c >= SP.VENTAJA:
                    out.append(dict(base, mercado=m, opcion=o, cuota=c, texto=txt, prob=prob, ventaja=round(prob - 1 / c, 3)))
                continue
            nuevo = m in MERCADOS_NUEVOS
            ok = ev["ok"] or (m in NECESITA_OK and ev.get("clase") == "prohibido" and prob >= SP.LISTON_DURO
                              and prob - 1 / c >= SP.VENTAJA_DURA and SP.CUOTA[0] <= c <= SP.CUOTA[1])
            if not ok:
                continue
            (e1, c1), (e2, c2) = ((Vn + " fuera", b), (Ln + " en casa", a)) if lado == "visitante" else \
                                 ((Ln + " en casa", a), (Vn + " fuera", b))
            out.append(dict(base, mercado=m, opcion=o, cuota=c, texto=txt, sel=sel, prob=prob,
                            ventaja=round(prob - 1 / c, 3), familia=SP.familia(m, o), tipo="equipo",
                            detalle=f"{e1} {c1[0]}/{c1[1]} · {e2} {c2[0]}/{c2[1]}", mercado_nuevo=nuevo,
                            necesita_ok=m in NECESITA_OK))
    return out


def sin_cuota_en_feed(dia):
    """Líneas fuertes por datos que el feed de bet365 no trae (para mirarlas en bet365 a mano)."""
    hist = PD._hist()
    out = []
    for f in sorted((DATOS / "proximos").glob("*.json")):
        try:
            ex = json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            continue
        pa = ex.get("partido") or {}
        if not pa or not str(pa.get("fixture", {}).get("date", "")).startswith(dia):
            continue
        liga = (pa.get("league") or {}).get("id")
        import escalera as E
        import grandes_ligas
        if liga not in E.ESCALERA_LIGAS and not (liga == grandes_ligas.SEGUNDA_ESP and grandes_ligas.dia_flojo(dia)):
            continue
        from combis_dia import nombre_es
        L, V = pa["teams"]["home"], pa["teams"]["away"]
        Ln, Vn = nombre_es(L["name"]), nombre_es(V["name"])
        casa_l, fuera_v = filas_venue(hist, L["id"], True), filas_venue(hist, V["id"], False)
        for m, lineas in LINEAS_SIN_FEED.items():
            en_feed = {o for o, _ in (ex.get("cuotas") or {}).get(m) or []}
            mejor = None
            for n in lineas:
                o = f"Over {n}"
                if o in en_feed:
                    continue
                r = PD.reglas(m, o, Ln, Vn)
                if not r:
                    continue
                fl, fv, txt, lado = r
                a, b = PD.cuenta(casa_l, fl), PD.cuenta(fuera_v, fv)
                if a[1] < MIN_CASOS or b[1] < MIN_CASOS:
                    continue
                propio, rival = (encoge(*b), encoge(*a)) if lado == "visitante" else (encoge(*a), encoge(*b))
                prob = prob_claude(propio, rival)
                if prob >= PROB_SIN_FEED:   # se queda la línea más alta que pasa (la más cerca de @1,40)
                    mejor = {"partido_id": pa["fixture"]["id"], "texto": txt, "mercado": m, "opcion": o, "prob": prob,
                             "local": Ln, "visitante": Vn, "detalle": f"{Ln} en casa {a[0]}/{a[1]} · {Vn} fuera {b[0]}/{b[1]}",
                             "cuota_justa": round(1 / prob, 2)}
            if mejor:
                out.append(mejor)
    return sorted(out, key=lambda p: (p["prob"]))


def candidatos(dia, lo=None, hi=None, desbloquear=False):
    lo, hi = lo or SP.CUOTA[0], hi or 1.80   # canal: de 1,40 a 1,80 (Marcos 16/12)
    hist = PD._hist()
    out = []
    for f in sorted((DATOS / "proximos").glob("*.json")):
        try:
            ex = json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            continue
        pa = ex.get("partido") or {}
        if not pa or not str(pa.get("fixture", {}).get("date", "")).startswith(dia):
            continue
        if (pa.get("fixture", {}).get("status") or {}).get("short") not in (None, "NS", "TBD"):
            continue
        out += de_partido(ex, hist, lo, hi, dia, desbloquear)
    return sorted(out, key=lambda p: (-p["prob"], -p["ventaja"]))


def plan(cands, maximo=None, dia=None):
    """Lo que saldría: las mismas normas de volumen que sistema_picks (máx. 5, 2 por tipo, 2 por partido y nunca dos
    de la misma familia en un partido)."""
    max_dia, max_tipo = SP.limites(dia) if dia else (SP.MAX_DIA, SP.MAX_POR_TIPO)
    maximo = maximo or max_dia
    tipos, por_partido, fam, sale = Counter(), Counter(), set(), []
    for p in cands:
        if p.get("necesita_ok"):
            continue
        t = SP.familia(p["mercado"], p["opcion"])
        if len(sale) >= maximo or tipos[t] >= max_tipo or por_partido[p["partido_id"]] >= 2 \
                or (p["partido_id"], t) in fam:
            continue
        sale.append(p)
        tipos[t] += 1
        por_partido[p["partido_id"]] += 1
        fam.add((p["partido_id"], t))
    return sale


def escalera_propuesta(dia, liston=None, ventaja=None):
    """16/12 12:28 (Marcos: activado): candidatos de escalera con su listón propio (62 % y 8 puntos), @1,80-2,20."""
    import escalera as E
    liston = E.LISTON_ESCALERA if liston is None else liston
    ventaja = E.VENTAJA_ESCALERA if ventaja is None else ventaja
    lo, hi = E.ESCALERA_CUOTA
    hist = PD._hist()
    out = []
    for f in sorted((DATOS / "proximos").glob("*.json")):
        try:
            ex = json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            continue
        pa = ex.get("partido") or {}
        if not pa or not str(pa.get("fixture", {}).get("date", "")).startswith(dia):
            continue
        for p in de_partido(ex, hist, lo, hi, dia, desbloquear="todo"):
            if p.get("liga_id") in E.ESCALERA_LIGAS and p["prob"] >= liston and p["prob"] - 1 / p["cuota"] >= ventaja:
                out.append(p)
    return sorted(out, key=lambda p: -(p["prob"] - 1 / p["cuota"]))


def escalera(dia):
    """Propuesta de escalera (listón propio 62 % / 8 puntos, @1,80-2,20)."""
    cs = escalera_propuesta(dia)
    return cs[0] if cs else None


def escalera_plan_b(dia):
    """Plan B: 2 picks fáciles (80 %+, @1,20-1,55) de partidos distintos que juntos se acerquen a doblar."""
    import escalera as E
    fac = [p for p in candidatos(dia, *E.PLAN_B_CUOTA_PATA, desbloquear="todo") if p["prob"] >= E.PLAN_B_PROB_PATA
           and p.get("liga_id") in E.ESCALERA_LIGAS]
    fac = sorted(fac, key=lambda p: -p["prob"])
    out = []
    for i, a in enumerate(fac):
        for b in fac[i + 1:]:
            if E.plan_b_valido([a, b]):
                out.append((a, b, round(a["cuota"] * b["cuota"], 2)))
    return sorted(out, key=lambda x: -(x[0]["prob"] * x[1]["prob"]))


def desbloqueos(dia):
    """Cuántos picks más pasarían el listón (75 % y 5 de ventaja, @1,40-1,80) si Marcos quitara alguna prohibición
    («menos de», ambos marcan NO, mercados de 1.ª parte…). Solo informa; no cambia nada."""
    return Counter(f"{p['mercado']} {p['opcion'].split()[0]}" for p in candidatos(dia, desbloquear=True))


def _c(x):
    return f"@{x:.2f}".replace(".", ",")


def vista_previa(dia):
    """Texto para Marcos: qué saldría con el selector nuevo frente al actual."""
    cs = candidatos(dia)
    sale = plan(cs, dia=dia)
    viejo = [p for p in PD.candidatos(dia, SP.CUOTA[0], 1.80)
             if p.get("tipo") != "jugador" and SP.evaluar(f"{p['partido_id']}|{p['mercado']}|{p['opcion']}",
                                                         p["cuota"], p["fuerza"]).get("ok")]
    lin = [f"SELECTOR NUEVO (casa/fuera + rival + bet365) · {dia}", f"Candidatos que pasan el listón: {len(cs)} "
           f"(selector actual: {len(viejo)})", ""]
    lin.append("| # | Pick | Partido · hora | Cuota bet365 | Datos | % | Tipo | ¿Sale? |")
    lin.append("|---|---|---|---|---|---|---|---|")
    ids = {id(p) for p in sale}
    for i, p in enumerate(cs[:25], 1):
        estado = "SÍ" if id(p) in ids else ("necesita tu OK (mercado nuevo prohibido hoy)" if p.get("necesita_ok") else "no (cupo)")
        lin.append(f"| {i} | {p['texto']} | {p['local']}–{p['visitante']} · {p['fecha'][11:16]} | {_c(p['cuota'])} | "
                   f"{p['detalle']} | {p['prob']:.0%} | {p['familia']}{' · NUEVO' if p.get('mercado_nuevo') else ''} | {estado} |")
    e = escalera(dia)
    lin += [""]
    sf = sin_cuota_en_feed(dia)
    if sf:
        lin += ["", "Líneas fuertes que el feed de bet365 NO trae (mirar la cuota en bet365 a mano):"]
        lin += [f"  • {p['texto']} ({p['local']}–{p['visitante']}): {p['prob']:.0%} · {p['detalle']} · cuota justa ~@{p['cuota_justa']:.2f}".replace(".", ",", 1)
                for p in sf[:8]]
    ep = escalera_propuesta(dia)
    lin.append("Escalera (listón propio 62 % y 8 puntos): " +
               ("; ".join(f"{p['texto']} {_c(p['cuota'])} ({p['prob']:.0%}; {p['detalle']})" for p in ep[:3]) or "ninguna"))
    d = desbloqueos(dia)
    if d:
        lin += ["", "Si quitaras alguna prohibición, pasarían el listón además: " +
                ", ".join(f"{k} ({v})" for k, v in d.most_common())]
    return "\n".join(lin)


if __name__ == "__main__":
    import sys
    print(vista_previa(sys.argv[1] if len(sys.argv) > 1 else datetime.now(MADRID).strftime("%Y-%m-%d")))
