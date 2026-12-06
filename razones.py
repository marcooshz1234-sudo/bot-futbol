import re
"""
09/11 (Marcos, como TipsAnalistas): 2-3 razones cortas y reales para el pick seguro del día.
Todo sale de nuestros datos: clasificación (calendario de la liga), forma de los últimos 5, cómo le va en casa o
fuera, goles por partido y bajas. Nunca se inventa nada: si un dato no está, esa razón no sale.
"""
from bot import DATOS, leer


def tabla(liga_id):
    """{team_id: (puesto, puntos, jugados)} con los partidos terminados del calendario de la liga."""
    cal = leer(DATOS / f"calendario_{liga_id}.json", []) or []
    pts, pj = {}, {}
    for f in cal:
        if f.get("fixture", {}).get("status", {}).get("short") not in ("FT", "AET", "PEN"):
            continue
        r = f.get("league", {}).get("round", "")
        if "Regular Season" not in r and "Jornada" not in r:
            continue
        g = f.get("goals") or {}
        gl, gv = g.get("home"), g.get("away")
        if gl is None or gv is None:
            continue
        l, v = f["teams"]["home"]["id"], f["teams"]["away"]["id"]
        for t in (l, v):
            pts.setdefault(t, 0)
            pj[t] = pj.get(t, 0) + 1
        if gl > gv:
            pts[l] += 3
        elif gv > gl:
            pts[v] += 3
        else:
            pts[l] += 1
            pts[v] += 1
    orden = sorted(pts, key=lambda t: -pts[t])
    return {t: (i + 1, pts[t], pj[t]) for i, t in enumerate(orden)}, len(orden)


def ultimos(hist, eq, n=5, sitio=None):
    """[(gf, gc)] de los últimos n partidos (sitio: 'casa' / 'fuera' / None)."""
    out = []
    for p in hist.get(eq, []):
        g = p.get("goles_90") or p.get("goles") or [None, None]
        if None in g or p.get("estado") not in ("FT", "AET", "PEN"):
            continue
        en_casa = p["local"]["id"] == eq
        if sitio == "casa" and not en_casa or sitio == "fuera" and en_casa:
            continue
        out.append((g[0], g[1]) if en_casa else (g[1], g[0]))
        if len(out) >= n:
            break
    return out


def vde(res):
    return sum(a > b for a, b in res), sum(a == b for a, b in res), sum(a < b for a, b in res)


def equipo_del_pick(p, L, V, favor_local, favor_visit):
    """El equipo al que favorece el pick (o None si es neutro: tarjetas, faltas, tiros de jugador, goles del partido…)."""
    if favor_local:
        return L
    if favor_visit:
        return V
    t = (p.get("texto") or "").strip()
    if re.search(r"tarjeta|falta|tiros?\b|remate|c[oó]rner|ambos|partido|goles en la|del? .+[–-]", t, re.I):
        return None
    for eq in (L, V):
        if re.match(rf"(?:el )?{re.escape(eq)} (?:marca|gana|hace m[aá]s goles)", t, re.I):
            return eq
    return None


def _de(n_ok, n):
    return f"{n_ok} de sus últimos {n}" if n_ok < n else f"sus {n} últimos"


def lineas_mercado(p, hist, il, iv, L, V, n=10):
    """06/12 (Marcos: «explicarlas con datos: en los últimos partidos han marcado tantos, llevan tal racha…»): las
    frases que de verdad sostienen el pick, con los últimos 10 de cada equipo, como las escribe Claude a mano:
    «El Cádiz ha marcado en 8 de sus últimos 10.» / «El Burgos ha encajado en 8 de sus últimos 10.»"""
    m, o = p.get("mercado", ""), str(p.get("opcion", ""))
    rl, rv = ultimos(hist, il, n), ultimos(hist, iv, n)
    if len(rl) < 6 or len(rv) < 6:
        return []
    out = []
    lado = "home" if (m == "Total - Home" or o in ("Home", "Home/Draw")) else \
           "away" if (m == "Total - Away" or o in ("Away", "Draw/Away")) else None
    yo, rival = ((L, rl), (V, rv)) if lado == "home" else ((V, rv), (L, rl)) if lado == "away" else (None, None)
    if m.startswith("Total - ") and o.startswith("Over "):
        k = int(float(o.split()[1]) + 0.5)
        a = sum(gf >= k for gf, _ in yo[1]); b = sum(gc >= k for _, gc in rival[1])
        que, enc = ("marcado", "encajado") if k == 1 else (f"marcado {k} o más", f"encajado {k} o más")
        out += [f"El {yo[0]} ha {que} en {_de(a, len(yo[1]))}.", f"El {rival[0]} ha {enc} en {_de(b, len(rival[1]))}."]
    elif m == "Match Winner" and lado:
        a = sum(gf > gc for gf, gc in yo[1]); b = sum(gf <= gc for gf, gc in rival[1])
        out += [f"El {yo[0]} ha ganado {a} de sus últimos {len(yo[1])}.",
                f"El {rival[0]} no ha ganado en {_de(b, len(rival[1]))}."]
    elif m == "Double Chance" and lado:
        a = sum(gf >= gc for gf, gc in yo[1])
        out.append(f"El {yo[0]} no ha perdido en {_de(a, len(yo[1]))}.")
    elif m == "Goals Over/Under" and o.startswith("Over "):
        k = int(float(o.split()[1]) + 0.5)
        a = sum(gf + gc >= k for gf, gc in rl); b = sum(gf + gc >= k for gf, gc in rv)
        g = o.split()[1].replace(".", ",")
        out += [f"Más de {g} goles en {a} de los últimos {len(rl)} partidos del {L}.",
                f"Y en {b} de los últimos {len(rv)} del {V}."]
    return out


def razones(p, hist, ex=None, maximo=3):
    """p: pick del pool (con partido_id, liga_id, local/visitante, mercado/opcion). → lista de frases."""
    copa = []
    try:   # 09/11: Copa (categoría, arranque, campo, aplazamientos) → copa_contexto.py
        import copa_contexto
        copa = copa_contexto.razones(p["partido_id"])
    except Exception:
        pass
    try:   # 09/11: hechos de los periódicos (campo, aplazamiento, entrenador, crisis)
        import noticias
        copa += noticias.razones(p["partido_id"], p)
    except Exception:
        pass
    try:   # 09/11: cansancio, tiempo, árbitro, cuota que baja, tabla (contexto_extra.py)
        import contexto_extra
        copa += contexto_extra.razones(p["partido_id"], p)
    except Exception:
        pass
    pa = (ex or leer(DATOS / "proximos" / f"{p['partido_id']}.json", {}) or {}).get("partido") or {}
    t = pa.get("teams") or {}
    il, iv = (t.get("home") or {}).get("id"), (t.get("away") or {}).get("id")
    if not il or not iv:
        return [f for _, f in sorted(copa, key=lambda x: -x[0])][:maximo]
    L, V = p["local"], p["visitante"]
    favor_local = p.get("opcion") in ("Home", "Home/Draw", "1X") or p["texto"].startswith(f"Gana el {L}") \
        or p["texto"].startswith(f"Gana {L}") or f"{L} o empate" in p["texto"]
    favor_visit = p.get("opcion") in ("Away", "Draw/Away", "X2") or p["texto"].startswith(f"Gana el {V}") \
        or p["texto"].startswith(f"Gana {V}") or f"{V} o empate" in p["texto"]
    cand = []
    try:
        tb, n = tabla(p.get("liga_id"))
        if il in tb and iv in tb and n >= 10:
            (pl, ptl, _), (pv, ptv, _) = tb[il], tb[iv]
            arriba, abajo = (L, V) if pl < pv else (V, L)
            # 20/11 (Marcos, otra vez un porqué en contra: «Newcastle marca» con «el Arsenal va 1º y el Newcastle 12º»):
            # la tabla solo se cuenta si el de arriba es el equipo del pick (gana, o empate, marca…); en tarjetas, faltas,
            # tiros o goles del partido no explica nada → fuera
            # 06/12 (Marcos: «pone que este equipo está entre el 1 y el 20 y el otro también… eso no tiene sentido»):
            # la posición en la tabla ya no se da como argumento; mandan los datos del propio mercado (lineas_mercado)
            pass
    except Exception:
        pass
    for eq, nombre, sitio in ((il, L, "casa"), (iv, V, "fuera")):
        res = ultimos(hist, eq, 6, sitio)
        if len(res) >= 4:
            v, e, d = vde(res)
            lugar = "en casa" if sitio == "casa" else "fuera"
            if (favor_local and eq == il or favor_visit and eq == iv) and d == 0:
                cand.append((4, f"El {nombre} no ha perdido {lugar} en sus últimos {len(res)} partidos ({v}V {e}E)."))
            elif (favor_local and eq == iv or favor_visit and eq == il) and v == 0:
                cand.append((4, f"El {nombre} no ha ganado {lugar} en sus últimos {len(res)} partidos."))
    for eq, nombre in ((il, L), (iv, V)):
        res = ultimos(hist, eq, 5)
        if len(res) == 5:
            v = vde(res)[0]
            bueno = favor_local and eq == il or favor_visit and eq == iv
            if bueno and v >= 3:
                cand.append((2, f"El {nombre} ha ganado {v} de sus últimos 5 partidos."))
            if not bueno and (favor_local or favor_visit) and v <= 1:
                cand.append((2, f"El {nombre} {'no ha ganado ninguno' if v == 0 else 'solo ha ganado 1'} de sus últimos 5."))
    if p.get("tipo") == "goles" or "goles" in p["texto"].lower() or "marcan" in p["texto"].lower():
        for eq, nombre in ((il, L), (iv, V)):
            res = ultimos(hist, eq, 8)
            if len(res) >= 6:
                media = sum(a + b for a, b in res) / len(res)
                m = str(round(media, 1)).replace(".", ",")
                cand.append((3, f"Los partidos del {nombre} llevan {m} goles de media (últimos {len(res)})."))
    les = (ex or {}).get("lesiones") or []
    rival = iv if favor_local else il if favor_visit else None
    if rival:
        bajas = [x for x in les if (x.get("equipo_id") or x.get("team_id")) == rival]
        if len(bajas) >= 3:
            cand.append((1, f"El {V if rival == iv else L} tiene {len(bajas)} bajas."))
    cand += [(6, f) for f in lineas_mercado(p, hist, il, iv, L, V)]
    cand += copa
    cand.sort(key=lambda x: -x[0])
    vistas, out = set(), []
    for _, f in cand:
        if re.search(r"\d+º", f):   # 06/12 (Marcos): nada de «va 3º / está 21º»: no explica el pick
            continue
        if f not in vistas:
            vistas.add(f)
            out.append(f)
    return out[:maximo]
