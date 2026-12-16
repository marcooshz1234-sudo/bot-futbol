"""16/12 tarde (orden de Marcos, punto 6): «Vuelve a mirar la cuota en bet365 el mismo día, justo antes de que salga
cada pick, incluidos los tuyos, la escalera y las copias de tipsters. Si ha cambiado, se corrige, y si ha bajado de
1,40, no sale.»

revisar(p, ahora) mira la cuota de bet365 (API-Football, bookmaker 8, caché de 30 min de cuotas_frescas) de cada
selección del post y devuelve:
  ("ok", None)                     igual (o sin clave de la API: no se puede mirar y no se frena)
  ("corregida", (texto, cuotas, vieja, nueva))   ha cambiado: texto y cuotas nuevos
  ("no", motivo)                   un pick que ha bajado de 1,40: no sale
  ("revisar", motivo)              la escalera ha salido de 1,80-2,20 (o el plan B de 1,75-2,20): Marcos decide otra vez
  ("sin_linea", motivo)            la línea no viene en el feed (Crear apuesta, props raros): sale solo si Claude la ha
                                   mirado en bet365 hace menos de 4 h («cuota_comprobada»: "AAAA-MM-DDTHH:MM")
"""
import json
import math
import os
import re
from datetime import datetime, timedelta

from bot import DATOS, MADRID, leer

MINIMO_PICK = 1.40
CAMBIO_MIN = 0.03
VALIDEZ_A_MANO = timedelta(hours=4)
CACHE = DATOS / "cuotas_frescas.json"


def num(c):
    return f"{c:.2f}".replace(".", ",")


def es_escalera(p):
    return "escalera" in p.get("id", "")


def comprobada_a_mano(p, ahora):
    c = p.get("cuota_comprobada")
    if not c:
        return False
    try:
        t = datetime.fromisoformat(str(c)).replace(tzinfo=MADRID)
    except ValueError:
        return False
    return timedelta(0) <= ahora - t <= VALIDEZ_A_MANO


def corregir_texto(texto, vieja, nueva):
    """Cambia la cuota total en el texto: «@1,85», «Cuota @1,85», «💶 20,00€ → 37,00€», «10€ → 18,50€»."""
    t = texto.replace(f"@{num(vieja)}", f"@{num(nueva)}")
    t = re.sub(r"(💶 (\d+(?:,\d\d)?)\s?€ → )\d+(?:\.\d{3})*,\d\d(\s?€)",
               lambda m: f"{m.group(1)}{num(float(m.group(2).replace(',', '.')) * nueva)}{m.group(3)}", t)
    return t


def revisar(p, ahora, cuotas_de=None):
    """cuotas_de(fid) → {mercado: {opción: cuota}} (para los tests). Sin él, la API con la caché de cuotas_frescas."""
    sels = [str(s) for s in p.get("sel") or []]
    if not sels:
        return ("ok", None)
    viejas = list(p.get("cuotas") or [])
    if len(viejas) != len(sels) or not all(viejas):
        return ("ok", None)   # sin cuotas por pata no hay con qué comparar (lo frena comprobar_post si hace falta)
    fids = [s.split("|")[0] for s in sels]
    if len(set(fids)) < len(fids):   # «Crear apuesta» de un partido: la cuota real no es el producto
        if comprobada_a_mano(p, ahora):
            return ("ok", None)
        return ("sin_linea", "es un «Crear apuesta» de un partido: su cuota hay que mirarla a mano en bet365")
    if cuotas_de is None:
        clave = os.environ.get("API_FOOTBALL_KEY")
        if not clave:
            return ("ok", None)
        from bot import API
        import cuotas_frescas as CF
        api, cache = API(clave), leer(CACHE, {}) or {}

        def cuotas_de(fid):
            r = CF.cuotas_partido(api, fid, cache, ahora)
            CACHE.write_text(json.dumps(cache), encoding="utf-8")
            return r
    nuevas, falta = [], []
    for s, v in zip(sels, viejas):
        fid, mercado, opcion = (s.split("|") + ["", ""])[:3]
        try:
            c = (cuotas_de(fid) or {}).get(mercado, {}).get(opcion)
        except Exception as e:
            print("cuota_al_salir:", str(e)[:120])
            return ("ok", None)   # la API ha fallado: no se frena por eso (queda en el log)
        if not c:
            falta.append(opcion)
            nuevas.append(float(v))
        else:
            nuevas.append(float(c))
    if falta and not comprobada_a_mano(p, ahora):
        return ("sin_linea", f"la línea «{', '.join(falta)}» no viene en el feed de bet365: hay que mirarla a mano")
    vieja, nueva = round(math.prod(float(x) for x in viejas), 2), round(math.prod(nuevas), 2)
    if es_escalera(p):
        import escalera as E
        lo, hi = E.ESCALERA_CUOTA if len(sels) == 1 else E.PLAN_B_CUOTA
        if not (lo <= nueva <= hi):
            return ("revisar", f"la cuota de la escalera ha pasado de @{num(vieja)} a @{num(nueva)} (fuera de {num(lo)}-{num(hi)})")
    elif nueva < MINIMO_PICK:
        return ("no", f"la cuota ha bajado de @{num(vieja)} a @{num(nueva)} (menos de {num(MINIMO_PICK)})")
    if abs(nueva - vieja) < CAMBIO_MIN:
        return ("ok", None)
    return ("corregida", (corregir_texto(p["texto"], vieja, nueva), nuevas, vieja, nueva))
