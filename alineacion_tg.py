"""06/12 (Marcos): «lo de los remates me gusta, pero solo cuando sepa la alineación… muchas veces ha puesto tiro o
falta de alguno y no juega (ha jugado Copa…). Que se ponga una alarma una hora antes del partido».

Los picks sueltos de un jugador (remates, tiros, faltas) no salen en Telegram a su hora: esperan a las alineaciones.
- Desde 70 min antes del partido se piden las alineaciones (una vez por partido cada 10 min como mucho; caché).
- Si el jugador es TITULAR → sale (con Sustituto+ cuenta también el que entre por él).
- Si no es titular → no sale («no es titular»).
- Si a 10 min del partido no hay alineaciones → no sale («sin alineación»).
"""

import json
import os
from datetime import datetime, timedelta

from bot import DATOS, EXTRA, MADRID, leer

CACHE = DATOS / "alineaciones_tg.json"
ANTES = timedelta(minutes=70)      # desde cuándo se mira
ULTIMO = timedelta(minutes=10)     # a partir de aquí, sin alineación no sale
CADA = timedelta(minutes=8)        # no pedir el mismo partido más a menudo


def _de_jugador(s):
    partes = str(s).split("|", 2)
    return len(partes) == 3 and "Player" in partes[1] and " - " in partes[2]


def es_de_jugador(p):
    # 08/12 (Marcos: combi de tiros Upamecano + Molina «asegurarse de que son titulares»): también combis con
    # varias patas de jugador (antes solo el pick suelto de una pata)
    return any(_de_jugador(s) for s in p.get("sel") or [])


def _jugador_y_partido(p):
    fid, mercado, opcion = p["sel"][0].split("|", 2)
    return int(fid), opcion.rsplit(" - ", 1)[0].strip()


def inicio(fid):
    try:
        pa = json.loads((EXTRA / f"{fid}.json").read_text())["partido"]
        return datetime.fromisoformat(pa["fixture"]["date"].replace("Z", "+00:00")).astimezone(MADRID)
    except Exception:
        return None


def titulares(fid, ahora, api=None):
    """Lista de nombres titulares (22) o None si aún no están. Con caché en datos/alineaciones_tg.json."""
    cache = leer(CACHE, {}) or {}
    c = cache.get(str(fid)) or {}
    if c.get("titulares"):
        return c["titulares"]
    if c.get("pedido") and ahora - datetime.fromisoformat(c["pedido"]) < CADA:
        return None
    if api is None:
        if not os.environ.get("API_FOOTBALL_KEY"):
            return None
        from bot import API
        api = API(os.environ["API_FOOTBALL_KEY"])
    noms = []
    try:
        for eq in api.get("fixtures/lineups", fixture=fid) or []:
            noms += [(x.get("player") or {}).get("name") for x in eq.get("startXI") or []]
    except Exception as e:
        print("alineacion_tg:", e)
    noms = [n for n in noms if n]
    cache[str(fid)] = {"pedido": ahora.isoformat(), "titulares": noms if len(noms) >= 22 else None}
    CACHE.write_text(json.dumps(cache, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return cache[str(fid)]["titulares"]


def estado(p, ahora, api=None):
    """None si no es pick de jugador. Si lo es: ("espera", hora_desde) / ("sale", None) / ("no", motivo).
    Con varias patas de jugador: sale solo si TODOS son titulares; con uno que no, no sale."""
    if not es_de_jugador(p):
        return None
    # 08/12 (Marcos: «métela rápido»): titulares ya comprobados a mano (UEFA/prensa) y la API sin alineación aún
    if p.get("titulares_confirmados"):
        return ("sale", None)
    patas = [s for s in p.get("sel") or [] if _de_jugador(s)]
    if len(patas) > 1:
        res = [estado(dict(p, sel=[s]), ahora, api) for s in patas]
        no = next((r for r in res if r and r[0] == "no"), None)
        if no:
            return no
        esp = [r for r in res if r and r[0] == "espera"]
        if esp:
            return max(esp, key=lambda r: r[1] or ahora)
        return ("sale", None)
    p = dict(p, sel=patas)
    fid, jugador = _jugador_y_partido(p)
    ini = inicio(fid)
    if not ini:
        return ("no", "sin hora del partido")
    if ahora < ini - ANTES:
        return ("espera", ini - ANTES)
    if ahora >= ini:
        return ("no", "sin alineación a tiempo")
    tit = titulares(fid, ahora, api)
    if not tit:
        return ("no", "sin alineación a tiempo") if ahora >= ini - ULTIMO else ("espera", ahora)
    from alineaciones import mismo_jugador
    if any(mismo_jugador(jugador, t) for t in tit):
        return ("sale", None)
    return ("no", "no es titular")
