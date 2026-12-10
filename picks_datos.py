"""
08/12 (Marcos: «lo que quiero es que enseñes al bot a hacerlo como nosotros»). El 8/12 el bot iba a sacar 6 picks de
jugador (3 de faltas) y ninguna escalera; a mano salieron 7 de Champions mirando los ÚLTIMOS 10 DE LOS DOS EQUIPOS en
todos los mercados (PSG 9/10 sin perder, Sporting marca 9/10 · Roma encaja 7/10, Sabah 3+ córners 8/10 · 9/9…).

Esto hace eso mismo, sin el modelo:
  - para cada partido del día y cada mercado con cuota, cuenta cuántas veces pasó en los últimos 10 del equipo del
    pick y cuántas «lo dejó pasar» el rival (encajó, perdió una parte, concedió córners…);
  - vale si los DOS lados lo cumplen en 7 de 10 o más (jugadores: 8 de 10 en sus partidos de titular, 6 como mínimo);
  - se ordena por el lado más flojo (el peor de los dos manda), luego Champions/Europa primero y luego la cuota.
candidatos(dia) → lista de picks con el formato del bot (partido_id, mercado, opcion, cuota, texto, detalle…).
Lo usan combis_dia (sueltos de Telegram, antes que el modelo) y escalera (una cosa de @1,60 a @2,10).
"""
import re
import unicodedata
from datetime import datetime

from bot import EXTRA, MADRID, leer

N = 10
MIN_EQUIPO = 0.70
MIN_JUGADOR = 0.80
# 08/12: noche de 0 de 5 en Champions (0-0 en Roma, 1-1 en Old Trafford, Bayern 3-5): los últimos 10 de liga pesan
# menos contra rivales de Champions, así que allí el listón sube a 8/10 por equipo y 9/10 por jugador (Marcos: «sí»)
MIN_CHAMPIONS = {"equipo": 0.80, "jugador": 0.90}
CHAMPIONS = 2


def minimos(liga_id):
    """(mínimo de equipo, mínimo de jugador) para una liga."""
    if liga_id == CHAMPIONS:
        return MIN_CHAMPIONS["equipo"], MIN_CHAMPIONS["jugador"]
    return MIN_EQUIPO, MIN_JUGADOR
CASOS_EQ, CASOS_JUG = 6, 6
EUROPA = {2, 3, 848}
# fuera de Telegram por normas de Marcos: tarjetas (nunca sueltas), 2.ª parte y «las dos partes» (06/12)
FUERA = ("Card", "Second Half", "Both Halves")
# con pocos partidos, el dato se encoge hacia el 65 % (7/7 de un jugador vale menos que 9/10 de un equipo): los de
# jugador son lo que peor sale en el registro del bot (familias.py), así que encogen más
ENCOGE = {"equipo": 2, "jugador": 5}
BASE = 0.65
MAX_JUGADOR_DIA = 2
CAMPO_JUG = (("On Target", "a_puerta"), ("Foul", "faltas_c"), ("Shots", "tiros"))
_CACHE = {}


def _sin_tildes(s):
    return "".join(c for c in unicodedata.normalize("NFD", str(s).lower()) if unicodedata.category(c) != "Mn")


def _hist():
    import threads_locas as T
    return T._hist()


def filas(hist, eq, europa=False):
    """Los últimos N partidos del equipo (con europa=True, solo los de Champions/Europa League/Conference)."""
    out = []
    ps = [p for p in hist.get(eq, []) if p.get("goles") and p["goles"][0] is not None
          and (not europa or p.get("liga") in EUROPA)]
    for p in ps[:N]:
        casa = p["local"]["id"] == eq
        riv = p["visitante"]["id"] if casa else p["local"]["id"]
        gf, gc = p["goles"] if casa else p["goles"][::-1]
        d = p.get("descanso") or [None, None]
        hf, hc = ((d if casa else d[::-1]) if d and d[0] is not None else (None, None))
        s, r = p["stats"].get(str(eq)) or {}, p["stats"].get(str(riv)) or {}
        out.append({"gf": gf, "gc": gc, "hf": hf, "hc": hc, "c": s.get("corners"), "cr": r.get("corners"),
                    "t": s.get("tiros"), "tr": r.get("tiros")})
    return out


def cuenta(rows, f):
    v = []
    for x in rows:
        try:
            y = f(x)
        except TypeError:
            y = None
        if y is not None:
            v.append(bool(y))
    return sum(v), len(v)


def _linea(o):
    m = re.search(r"(\d+(?:\.\d+)?)", o or "")
    return float(m.group(1)) if m else None


def _n(x):
    return f"{x:g}".replace(".", ",")


def reglas(m, o, L, V):
    """(f_local, f_visitante, texto, lado del pick) para un mercado de equipo, o None si no se sabe medir.
    f_local se mira en los partidos del local y f_visitante en los del visitante; cada una desde su lado."""
    n = _linea(o)
    ov, un = o.startswith("Over"), o.startswith("Under")
    tot = lambda x: x["gf"] + x["gc"]
    if m == "Goals Over/Under" and n is not None and (ov or un):
        f = (lambda x: tot(x) > n) if ov else (lambda x: tot(x) < n)
        return f, f, f"{'Más' if ov else 'Menos'} de {_n(n)} goles en {L}–{V}", None
    if m == "Both Teams Score" and o in ("Yes", "No"):
        f = (lambda x: x["gf"] > 0 and x["gc"] > 0) if o == "Yes" else (lambda x: x["gf"] == 0 or x["gc"] == 0)
        return f, f, f"{'Ambos marcan' if o == 'Yes' else 'No marcan los dos'} en {L}–{V}", None
    if m in ("Total - Home", "Total - Away") and n is not None and (ov or un):
        mio = (lambda x: x["gf"] > n) if ov else (lambda x: x["gf"] < n)
        suyo = (lambda x: x["gc"] > n) if ov else (lambda x: x["gc"] < n)
        eq = L if m == "Total - Home" else V
        t = (f"{eq} marca" if n == 0.5 else f"{eq} marca {int(n + 0.5)} o más") if ov else f"{eq} marca menos de {_n(n)}"
        return (mio, suyo, t, "local") if m == "Total - Home" else (suyo, mio, t, "visitante")
    if m == "Goals Over/Under First Half" and n is not None and (ov or un):
        g = lambda x: None if x["hf"] is None else x["hf"] + x["hc"]
        f = (lambda x: None if g(x) is None else g(x) > n) if ov else (lambda x: None if g(x) is None else g(x) < n)
        t = "Gol en la 1.ª parte" if ov and n == 0.5 else f"{'Más' if ov else 'Menos'} de {_n(n)} goles en la 1.ª parte"
        return f, f, f"{t} de {L}–{V}", None
    if m == "Corners Over Under" and n is not None and (ov or un):
        g = lambda x: None if x["c"] is None or x["cr"] is None else x["c"] + x["cr"]
        f = (lambda x: None if g(x) is None else g(x) > n) if ov else (lambda x: None if g(x) is None else g(x) < n)
        return f, f, f"{'Más' if ov else 'Menos'} de {_n(n)} córners en {L}–{V}", None
    if m in ("Home Corners Over/Under", "Away Corners Over/Under") and n is not None and (ov or un):
        mio = lambda x: None if x["c"] is None else (x["c"] > n if ov else x["c"] < n)
        suyo = lambda x: None if x["cr"] is None else (x["cr"] > n if ov else x["cr"] < n)
        eq = L if m.startswith("Home") else V
        t = f"{eq} saca {int(n + 0.5)} o más córners" if ov else f"{eq} saca menos de {_n(n)} córners"
        return (mio, suyo, t, "local") if m.startswith("Home") else (suyo, mio, t, "visitante")
    gana = lambda x: x["gf"] > x["gc"]
    pierde = lambda x: x["gf"] < x["gc"]
    if m == "Match Winner" and o in ("Home", "Away"):
        return (gana, pierde, f"Gana el {L}", "local") if o == "Home" else (pierde, gana, f"Gana el {V}", "visitante")
    if m == "Double Chance" and o in ("Home/Draw", "Draw/Away"):
        nop = lambda x: x["gf"] >= x["gc"]
        nog = lambda x: x["gf"] <= x["gc"]
        return (nop, nog, f"{L} o empate", "local") if o == "Home/Draw" else (nog, nop, f"{V} o empate", "visitante")
    if m == "To Win Either Half" and o in ("Home", "Away"):
        def gp(x):
            if x["hf"] is None:
                return None
            return x["hf"] > x["hc"] or x["gf"] - x["hf"] > x["gc"] - x["hc"]

        def pp(x):
            if x["hf"] is None:
                return None
            return x["hc"] > x["hf"] or x["gc"] - x["hc"] > x["gf"] - x["hf"]
        return (gp, pp, f"{L} gana una parte", "local") if o == "Home" else (pp, gp, f"{V} gana una parte", "visitante")
    return None


def _jugadores(hist, eq):
    out = {}
    for p in [p for p in hist.get(eq, []) if p.get("jugadores")][:N]:
        for j in p["jugadores"].get(str(eq)) or []:
            if (j.get("min") or 0) >= 60:
                out.setdefault(_sin_tildes(j["nombre"]), []).append(j)
    return out


def _buscar(jug, nombre):
    k = _sin_tildes(nombre)
    if k in jug:
        return jug[k]
    ap = k.split()[-1]
    return next((v for x, v in jug.items() if x.split()[-1] == ap and x[0] == k[0]), None)


def de_partido(ex, hist, lo=1.35, hi=1.80):
    pa = ex.get("partido") or {}
    if not pa:
        return []
    fid = pa["fixture"]["id"]
    ini = datetime.fromisoformat(pa["fixture"]["date"].replace("Z", "+00:00")).astimezone(MADRID)
    L, V = pa["teams"]["home"], pa["teams"]["away"]
    try:
        from combis_dia import nombre_es
    except Exception:
        nombre_es = str
    Ln, Vn = nombre_es(L["name"]), nombre_es(V["name"])
    ul, uv = filas(hist, L["id"]), filas(hist, V["id"])
    base = {"partido_id": fid, "fecha": ini.strftime("%Y-%m-%dT%H:%M"), "liga_id": (pa.get("league") or {}).get("id"),
            "competicion": (pa.get("league") or {}).get("name"), "local": L["name"], "visitante": V["name"],
            "por_datos": True}
    out = []
    jl = jv = None
    ule = uve = None
    min_eq, min_jug = minimos(base["liga_id"])
    # 08/12: los datos de un equipo vienen de SU liga: el Midtjylland «marca menos de 2,5» (8/10) contra el Lincoln Red
    # Imps de Gibraltar no vale. Si un equipo es muy favorito (gana a @1,60 o menos), nada de «menos goles» de su lado
    # ni del partido, ni de que el débil marque o puntúe
    mw = {o: float(c) for o, c in (ex.get("cuotas") or {}).get("Match Winner") or [] if c}
    fav = "local" if mw.get("Home", 9) <= 1.60 else "visitante" if mw.get("Away", 9) <= 1.60 else None
    # que el débil marque o puntúe solo se quita con un favoritazo (@1,30 o menos: Villarreal–Sabah, Bayern–Slavia…)
    super_fav = fav if min(mw.get("Home", 9), mw.get("Away", 9)) <= 1.30 else None
    for m, ops in (ex.get("cuotas") or {}).items():
        if any(k in m for k in FUERA):
            continue
        for o, c in ops:
            try:
                c = float(c)
            except (TypeError, ValueError):
                continue
            if not (lo <= c <= hi):
                continue
            if "Player" in m:
                mm = re.match(r"(.+?) - (\d+)$", str(o))
                campo = next((v for k, v in CAMPO_JUG if k in m), None)
                if not mm or not campo:
                    continue
                if jl is None:
                    jl, jv = _jugadores(hist, L["id"]), _jugadores(hist, V["id"])
                lado = "local" if m.startswith("Home") else "visitante" if m.startswith("Away") else None
                regs = (_buscar(jl, mm.group(1)) if lado != "visitante" else None) or \
                       (_buscar(jv, mm.group(1)) if lado != "local" else None)
                vals = [r.get(campo) for r in regs or [] if r.get(campo) is not None]
                k = int(mm.group(2))
                if len(vals) < CASOS_JUG:
                    continue
                a = sum(v >= k for v in vals)
                if a / len(vals) < min_jug:
                    continue
                que = {"a_puerta": "tiro a puerta", "faltas_c": "falta", "tiros": "tiro"}[campo]
                que += "s" if k > 1 and not que.endswith("a puerta") else ""
                txt = f"{mm.group(1)}: {k}+ {que}"
                fz = round(encoge(a, len(vals), "jugador"), 3)
                if base["liga_id"] in EUROPA:
                    fz = ajuste_europa(fz, lado, m, o, mw, jugador=True)
                out.append(dict(base, mercado=m, opcion=o, cuota=c, texto=txt, tipo="jugador", familia="jugador",
                                detalle=f"{mm.group(1)} {a}/{len(vals)}", frecuencia=round(a / len(vals), 2),
                                minimo=round(a / len(vals), 2), fuerza=fz, prob_aprendida=fz))
                continue
            r = reglas(m, o, Ln, Vn)
            if not r:
                continue
            fl, fv, txt, lado = r
            if fav and (o.startswith("Under") and m in ("Goals Over/Under", "Corners Over Under",
                                                         {"local": "Total - Home", "visitante": "Total - Away"}[fav])
                        or (super_fav and m in ("Total - Home", "Total - Away", "Double Chance", "To Win Either Half",
                                                "Match Winner") and lado and lado != super_fav and not o.startswith("Under"))):
                continue
            a, b = cuenta(ul, fl), cuenta(uv, fv)
            if a[1] < CASOS_EQ or b[1] < CASOS_EQ - 1:
                continue
            pa_, pb = a[0] / a[1], b[0] / b[1]
            if min(pa_, pb) < min_eq:
                continue
            # primero el equipo del pick (o el local si es de partido), luego el rival
            (e1, c1), (e2, c2) = ((Vn, b), (Ln, a)) if lado == "visitante" else ((Ln, a), (Vn, b))
            fz = min(encoge(*a, "equipo"), encoge(*b, "equipo"))
            if base["liga_id"] in EUROPA:
                if ule is None:
                    ule, uve = filas(hist, L["id"], europa=True), filas(hist, V["id"], europa=True)
                for rows, f in ((ule, fl), (uve, fv)):
                    ae = cuenta(rows, f)
                    if ae[1] >= MIN_EUROPA:
                        fz = min(fz, encoge(*ae, "equipo"))
                fz = ajuste_europa(fz, lado, m, o, mw)
            out.append(dict(base, mercado=m, opcion=o, cuota=c, texto=txt, tipo="equipo",
                            detalle=f"{e1} {c1[0]}/{c1[1]} · {e2} {c2[0]}/{c2[1]}",
                            frecuencia=round((pa_ + pb) / 2, 2), minimo=round(min(pa_, pb), 2),
                            fuerza=round(fz, 3), prob_aprendida=round(fz, 3)))
    return out


# 10/12 (Marcos: «los números no son los mismos en la liga española que en la turca… si juega contra un equipo grande
# y le domina, a esos córners no va a llegar ni de coña»). En partidos europeos:
#  1) cuenta también cómo le va al equipo EN EUROPA (si hay 3+ partidos europeos, la fuerza no pasa de la europea);
#  2) quién domina lo dice la cuota del ganador: al que la casa ve muy por debajo se le bajan sus picks de ataque
#     (marca, córners, tiros, ganar/no perder); al favoritazo (@1,35 o menos), sus picks de jugador por rotaciones.
MIN_EUROPA = 3
BAJA_DEBIL = 0.10          # el débil (gana a @3,00 o más con el rival a @2,20 o menos)
BAJA_MUY_DEBIL = 0.15      # el muy débil (gana a @5,00 o más)
BAJA_ROTACION = 0.05


def ataque(m, o):
    """¿Es un pick de que el equipo ataque/puntúe (sube con dominar, baja si le dominan)?"""
    if str(o).startswith("Under"):
        return False
    return any(k in m for k in ("Total - ", "Corners Over/Under", "Match Winner", "Double Chance",
                                "To Win Either Half", "Shots", "On Target"))


def ajuste_europa(fuerza, lado, m, o, mw, jugador=False):
    """Resta a la fuerza según quién domina el partido (cuotas 1X2 de bet365)."""
    if not lado or not mw:
        return fuerza
    yo = mw.get("Home" if lado == "local" else "Away", 0)
    el = mw.get("Away" if lado == "local" else "Home", 0)
    if not yo or not el:
        return fuerza
    if ataque(m, o) and yo >= 3.0 and el <= 2.2:
        fuerza -= BAJA_MUY_DEBIL if yo >= 5.0 else BAJA_DEBIL
    if jugador and yo <= 1.35:
        fuerza -= BAJA_ROTACION
    return round(fuerza, 3)


def encoge(a, n, tipo):
    k = ENCOGE[tipo]
    return (a + k * BASE) / (n + k)


def nota(p):
    return (p["fuerza"], p.get("liga_id") in EUROPA, p["frecuencia"], p["cuota"])


def candidatos(dia, lo=1.35, hi=1.80):
    """Todos los picks del día que pasan el listón de los datos, del mejor al peor."""
    clave = (dia, lo, hi)
    if clave in _CACHE:
        return _CACHE[clave]
    try:
        from combis_dia import liga_conocida
    except Exception:
        liga_conocida = lambda *a: True
    hist = _hist()
    out = []
    for f in EXTRA.glob("*.json"):
        ex = leer(f, {}) or {}
        pa = ex.get("partido") or {}
        try:
            ini = datetime.fromisoformat(pa["fixture"]["date"].replace("Z", "+00:00")).astimezone(MADRID)
        except Exception:
            continue
        if ini.strftime("%Y-%m-%d") != dia:
            continue
        if not liga_conocida((pa.get("league") or {}).get("id"), str(pa["fixture"]["id"])):
            continue
        try:   # 09/12 (Marcos): día de Champions/Europa → solo ellas; día de grandes → solo grandes
            import grandes_ligas
            if not grandes_ligas.liga_permitida((pa.get("league") or {}).get("id"), dia):
                continue
        except Exception as e:
            print("liga_permitida:", e)
        try:
            out += de_partido(ex, hist, lo, hi)
        except Exception as e:
            print("picks_datos:", f.stem, str(e)[:120])
    out.sort(key=nota, reverse=True)
    _CACHE[clave] = out
    return out


def argumentos(p):
    """Las líneas de datos del post («El Sporting ha marcado en 9 de sus últimos 10.»)."""
    fr = re.findall(r"(.+?) (\d+)/(\d+)(?: · |$)", str(p.get("detalle") or ""))
    if p.get("tipo") == "jugador":
        return [f"Lo ha cumplido en {fr[0][1]} de sus últimos {fr[0][2]} partidos de titular."] if fr else []
    if len(fr) < 2:
        return []
    (e1, a, b), (e2, c, d) = fr[0], fr[1]
    m, o = p.get("mercado", ""), str(p.get("opcion", ""))
    n = _linea(o)
    ov = o.startswith("Over")
    if m in ("Total - Home", "Total - Away"):
        if ov and n == 0.5:
            return [f"El {e1} ha marcado en {a} de sus últimos {b}.", f"El {e2} ha encajado en {c} de sus últimos {d}."]
        q = f"{'más' if ov else 'menos'} de {_n(n)}"
        return [f"El {e1} ha marcado {q} goles en {a} de sus últimos {b}.",
                f"El {e2} ha encajado {q} en {c} de sus últimos {d}."]
    if m == "Match Winner":
        return [f"El {e1} ha ganado {a} de sus últimos {b}.", f"El {e2} ha perdido {c} de sus últimos {d}."]
    if m == "Double Chance":
        return [f"El {e1} no ha perdido en {a} de sus últimos {b}.", f"El {e2} no ha ganado en {c} de sus últimos {d}."]
    if m == "To Win Either Half":
        return [f"El {e1} ha ganado al menos una parte en {a} de sus últimos {b}.",
                f"El {e2} ha perdido al menos una parte en {c} de sus últimos {d}."]
    if m in ("Home Corners Over/Under", "Away Corners Over/Under"):
        q = f"{int(n + 0.5)} o más" if ov else f"menos de {_n(n)}"
        return [f"El {e1} ha sacado {q} córners en {a} de sus últimos {b}.",
                f"El {e2} ha concedido {q} en {c} de sus últimos {d}."]
    return [f"Se cumplió en {a} de los últimos {b} partidos del {e1}.", f"Y en {c} de los últimos {d} del {e2}."]


def argumentos_sel(sel):
    """Para publicar_telegram.con_porque: las líneas de datos de una selección «fid|mercado|opción» (o [])."""
    try:
        fid, m, o = str(sel).split("|", 2)
        ex = leer(EXTRA / f"{fid}.json", {}) or {}
        for p in de_partido(ex, _hist(), 1.0, 50.0):
            if p["mercado"] == m and str(p["opcion"]) == o:
                return argumentos(p)
    except Exception as e:
        print("picks_datos (argumentos):", str(e)[:120])
    return []


if __name__ == "__main__":
    import sys
    dia = sys.argv[1] if len(sys.argv) > 1 else datetime.now(MADRID).strftime("%Y-%m-%d")
    for p in candidatos(dia)[:30]:
        print(p["fuerza"], p["cuota"], p["fecha"][11:], p["local"], "–", p["visitante"], "|", p["texto"], "|", p["detalle"])
