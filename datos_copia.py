"""
07/12 (Marcos: «que salgan solos pero con argumentos»): las copias de partidos que el bot no tiene en sus calendarios
(Escocia, Copa…) no tienen sel, así que publicar_telegram.con_porque no puede explicar nada. Si la copia no trae
argumentos propios, aquí se sacan con datos reales de API-Football: los últimos 10 partidos de cada equipo y las
líneas del mercado del pick («Más de 2,5 goles en 7 de los últimos 10 del Rangers»). Nada de posiciones en la tabla.

lineas(pk) → lista de frases (vacía si no hay datos: entonces la copia espera el OK de Marcos).
Caché en datos/datos_copia.json (ids de equipo para siempre, últimos partidos por día).
"""
import json
import os
import re
import unicodedata
from datetime import datetime

from bot import DATOS, MADRID, leer

CACHE = DATOS / "datos_copia.json"
N = 10
FT = {"FT", "AET", "PEN"}


def _sin_tildes(t):
    return "".join(c for c in unicodedata.normalize("NFD", t) if unicodedata.category(c) != "Mn")


def _api():
    from bot import API
    return API(os.environ["API_FOOTBALL_KEY"])


def equipo(api, nombre, cache):
    k = _sin_tildes(nombre).lower().strip()
    if k in cache.setdefault("equipos", {}):
        return cache["equipos"][k]
    r = api.get("teams", search=re.sub(r"[^A-Za-z0-9 ]", " ", _sin_tildes(nombre)).strip()[:30]).get("response") or []
    exacto = [x for x in r if _sin_tildes(x["team"]["name"]).lower() == k]
    eid = (exacto or r or [{"team": {"id": None}}])[0]["team"]["id"]
    cache["equipos"][k] = eid
    return eid


def ultimos(api, eid, cache, hoy):
    k = f"{eid}|{hoy}"
    if k in cache.setdefault("ultimos", {}):
        return cache["ultimos"][k]
    out = []
    for x in api.get("fixtures", team=eid, last=N).get("response") or []:
        if (x.get("fixture") or {}).get("status", {}).get("short") not in FT:
            continue
        casa = x["teams"]["home"]["id"] == eid
        gh, ga = x["goals"]["home"], x["goals"]["away"]
        if gh is None or ga is None:
            continue
        out.append({"gf": gh if casa else ga, "gc": ga if casa else gh, "casa": casa})
    cache["ultimos"] = {kk: v for kk, v in cache["ultimos"].items() if kk.endswith(hoy)}   # solo lo de hoy
    cache["ultimos"][k] = out
    return out


def _linea(opcion):
    m = re.search(r"(\d+(?:\.\d+)?)", opcion or "")
    return float(m.group(1)) if m else None


def _n(x):
    return str(x).replace(".", ",")


def frases(mercado, opcion, local, visit, ul, uv):
    """Las frases con números para ese mercado (puro: sin red, para los tests)."""
    if len(ul) < 5 or len(uv) < 5:
        return []
    m, o = (mercado or "").lower(), (opcion or "")
    out = []
    cuenta = lambda u, f: sum(1 for x in u if f(x))
    de = lambda eq, u, a, que: f"{que} en {a} de los últimos {len(u)} del {eq}."
    L = _linea(o)
    if "goals over/under" in m and L is not None:
        mas = o.lower().startswith("over")
        f = (lambda x: x["gf"] + x["gc"] > L) if mas else (lambda x: x["gf"] + x["gc"] < L)
        que = f"{'Más' if mas else 'Menos'} de {_n(L)} goles"
        out += [de(local, ul, cuenta(ul, f), que), de(visit, uv, cuenta(uv, f), que)]
    elif "both teams" in m:
        si = o.lower().startswith("yes")
        f = (lambda x: x["gf"] > 0 and x["gc"] > 0) if si else (lambda x: x["gf"] == 0 or x["gc"] == 0)
        que = "Ambos marcaron" if si else "No marcaron los dos"
        out += [de(local, ul, cuenta(ul, f), que), de(visit, uv, cuenta(uv, f), que)]
    elif "total - home" in m or "total - away" in m:
        eq, u, riv, ur = (local, ul, visit, uv) if "home" in m else (visit, uv, local, ul)
        L = L if L is not None else 0.5
        out += [f"El {eq} ha marcado más de {_n(L)} en {cuenta(u, lambda x: x['gf'] > L)} de sus últimos {len(u)}.",
                f"El {riv} ha encajado más de {_n(L)} en {cuenta(ur, lambda x: x['gc'] > L)} de sus últimos {len(ur)}."]
    elif "match winner" in m or "home/away" in m or "double chance" in m:
        lado = "home" if o.lower().startswith("home") else "away" if o.lower().startswith("away") else \
               "away" if "away" in o.lower() else "home"
        eq, u, riv, ur = (local, ul, visit, uv) if lado == "home" else (visit, uv, local, ul)
        if "double chance" in m:
            out += [f"El {eq} no ha perdido en {cuenta(u, lambda x: x['gf'] >= x['gc'])} de sus últimos {len(u)}."]
        else:
            out += [f"El {eq} ha ganado {cuenta(u, lambda x: x['gf'] > x['gc'])} de sus últimos {len(u)}."]
        out += [f"El {riv} ha perdido {cuenta(ur, lambda x: x['gf'] < x['gc'])} de sus últimos {len(ur)}."]
    # siempre una de goles, que sirve para cualquier mercado de partido
    gl = sum(x["gf"] for x in ul) / len(ul)
    gv = sum(x["gf"] for x in uv) / len(uv)
    if len(out) < 3 and not re.search(r"player|jugador|crear", m):
        out.append(f"El {local} marca {_n(round(gl, 1))} goles por partido y el {visit} {_n(round(gv, 1))} "
                   f"(últimos {min(len(ul), len(uv))}).")
    return out[:3]


def lineas(pk, api=None, ahora=None):
    """Frases con datos para una copia sin sel; [] si no se puede (sin red, sin equipo, mercado de jugador)."""
    if re.search(r"player|crear", pk.get("mercado") or "", re.I):
        return []
    hoy = (ahora or datetime.now(MADRID)).strftime("%Y-%m-%d")
    cache = leer(CACHE, {}) or {}
    try:
        api = api or _api()
        il, iv = equipo(api, pk["local"], cache), equipo(api, pk["visitante"], cache)
        if not il or not iv:
            return []
        ul, uv = ultimos(api, il, cache, hoy), ultimos(api, iv, cache, hoy)
    except Exception as e:
        print("datos_copia:", str(e)[:150])
        return []
    finally:
        try:
            CACHE.write_text(json.dumps(cache, ensure_ascii=False) + "\n", encoding="utf-8")
        except Exception:
            pass
    try:
        from combis_dia import nombre_es
    except Exception:
        nombre_es = str
    return frases(pk.get("mercado"), pk.get("opcion"), nombre_es(pk["local"]), nombre_es(pk["visitante"]), ul, uv)
