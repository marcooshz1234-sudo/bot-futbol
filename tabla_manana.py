"""16/12 (orden de Marcos, punto 1: «Protocolo estricto de la mañana»).

Entre las 10:00 y las 10:25 a Marcos le llega UNA sola tabla (privado «Operaciones») con 5-7 candidatos, en este
formato exacto:

| # | Pick | Partido · Hora | Cuota bet365 | Datos clave | % estimado | Riesgo | Tipo |

y debajo: la propuesta de escalera (solo si está entre @1,80 y @2,20), los picks recomendados y la frase final
«Dime cuáles subo y a qué hora. No subo nada hasta que me digas.»

De dónde sale la tabla:
  1. La que deja Claude (tarea programada de las 09:30, con StatsHub y bet365): datos/tabla_manana/AAAA-MM-DD.md.
     Si existe a las 10:00, se manda esa.
  2. Si a las 10:15 Claude no la ha dejado, se manda la del bot (selector_v2: casa/fuera + rival + cuota de bet365),
     avisando de que es la del bot. Así siempre llega una, y solo una.
La escalera que propone Claude va a la cola con requiere_ok y «ok_auto»: "10:30" (publicar_telegram.ok_automatico):
si Marcos no contesta, sale la suya a las 10:30 y la del bot no (mismo id, la cola manda sobre auto.json).
"""
import json
from datetime import datetime
from pathlib import Path

from bot import DATOS, MADRID

CARPETA = DATOS / "tabla_manana"
DESDE, LIMITE_CLAUDE, HASTA = "10:00", "10:15", "10:25"
FRASE_FINAL = "Dime cuáles subo y a qué hora. No subo nada hasta que me digas."
CABECERA = "| # | Pick | Partido · Hora | Cuota bet365 | Datos clave | % estimado | Riesgo | Tipo |"
SEPARADOR = "|---|------|----------------|--------------|-------------|------------|--------|------|"
MAX_FILAS = 7


def ruta(dia):
    return CARPETA / f"{dia}.md"


def _c(x):
    return f"@{float(x):.2f}".replace(".", ",")


def riesgo(p):
    r = []
    if p.get("tipo") == "jugador":
        r.append("solo si es titular")
    if any(k in str(p.get("competicion") or "") for k in ("Cup", "Copa", "Coppa", "Pokal", "Coupe")):
        r.append("rotaciones de Copa")
    if p.get("liga_id") in (2, 3, 848):
        r.append("rival europeo")
    return ", ".join(r) or "—"


def tipo_corto(p):
    f = str(p.get("familia") or p.get("tipo") or "")
    return {"goles": "goles", "resultado": "resultado", "corners": "córners", "jugador:tiros": "jugador (tiros)",
            "jugador:faltas": "jugador (faltas)", "jugador": "jugador"}.get(f, f or "—")


def generar_bot(dia):
    """La tabla hecha por el bot (selector_v2 para equipo; picks_datos para jugador, 1 como mucho)."""
    import picks_datos as PD
    import selector_v2 as S2
    import sistema_picks as SP
    cs = [p for p in S2.candidatos(dia) if not p.get("necesita_ok")]
    jug = []
    for p in PD.candidatos(dia, SP.CUOTA[0], 1.80):
        if p.get("tipo") == "jugador" and SP.evaluar(f"{p['partido_id']}|{p['mercado']}|{p['opcion']}",
                                                     p["cuota"], p["fuerza"]).get("ok"):
            jug.append(dict(p, prob=p["fuerza"], familia=SP.familia(p["mercado"], p["opcion"])))
    filas = cs[:MAX_FILAS - (1 if jug else 0)] + jug[:1]
    sale = S2.plan(filas, dia=dia)
    lin = [f"☀️ TABLA DE LA MAÑANA · {dia} (la del bot: Claude no ha dejado la suya)", "", CABECERA, SEPARADOR]
    for i, p in enumerate(filas, 1):
        lin.append(f"| {i} | {p['texto']} | {p['local']}–{p['visitante']} · {p['fecha'][11:16]} | {_c(p['cuota'])} | "
                   f"{p.get('detalle', '')} | {p['prob']:.0%} | {riesgo(p)} | {tipo_corto(p)} |")
    if not filas:
        lin.append("| — | Hoy ningún pick pasa el listón (75 %, @1,40-1,80, cuota de bet365) | | | | | | |")
    e = S2.escalera(dia)
    lin += ["", "🪜 Escalera (@1,80-2,20): " + (f"{e['texto']} {_c(e['cuota'])} ({e['prob']:.0%}; {e['detalle']})"
                                             if e else "ninguna pasa el listón hoy; Claude la propone a mano.")]
    lin.append("✅ Recomendados para el canal: " + (", ".join(f"#{filas.index(p) + 1}" for p in sale) or "ninguno"))
    lin += ["", FRASE_FINAL]
    return "\n".join(lin)


def valida(texto):
    """¿Cumple el formato de la orden? (cabecera exacta y frase final)."""
    return CABECERA in texto and texto.rstrip().endswith(FRASE_FINAL)


def que_mandar(ahora, enviada=False):
    """(clave, texto) de la tabla que toca mandar ahora, o None."""
    h, dia = ahora.strftime("%H:%M"), ahora.strftime("%Y-%m-%d")
    if enviada or not (DESDE <= h <= HASTA):
        return None
    f = ruta(dia)
    if f.exists():
        t = f.read_text(encoding="utf-8").strip()
        if not valida(t):
            t += "\n\n" + FRASE_FINAL if FRASE_FINAL not in t else ""
        return f"tabla-manana-{dia}", t
    if h >= LIMITE_CLAUDE:
        return f"tabla-manana-{dia}", generar_bot(dia)
    return None


if __name__ == "__main__":
    import sys
    print(generar_bot(sys.argv[1] if len(sys.argv) > 1 else datetime.now(MADRID).strftime("%Y-%m-%d")))
