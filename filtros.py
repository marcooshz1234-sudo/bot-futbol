"""16/12 (SEGUNDA ORDEN de Marcos: «Fortalecimiento del sistema»). Las comprobaciones importantes de un pick de
Telegram en UN SOLO SITIO, iguales para el bot, Claude y las copias de tipsters (punto 8). El origen solo decide si,
cuando falla la CALIDAD, el post se para (bot) o espera el OK de Marcos (Claude/tipster). Los DUPLICADOS y el MISMO
PARTIDO no tienen excepción para nadie.

  ya_existe_publicado(partido_id, mercado, dia, …)   (punto 1)  → motivo o None
      Bloquea si hoy ya salió en Telegram (y no está borrado) algo del MISMO PARTIDO y la MISMA FAMILIA de mercado
      (familia_partido: goles/resultado juntos, córners, jugador-tiros, jugador-faltas, tarjetas…).
  escalera_duplicada(p, publicados)                   (punto 1)  → motivo o None
      La escalera es una al día: -escalera, -escalera-r, -escalera-r2… heredan el bloqueo: si ya salió una y no está
      borrada, no sale otra.
  mismo_partido(p, publicados)                        (punto 5)  → motivo o None
      Escalera + pick del mismo partido, o dos picks del mismo partido: solo si son de familias distintas, y como
      mucho 2 del mismo partido. Igual para bot y Claude.
  manual_reciente(publicados, ahora)                  (punto 6)  → id o None
      Si Claude publicó algo a mano en los últimos MINUTOS_MANUAL minutos, el bot espera a la siguiente vuelta.
  manual_tapa(p, cola_manual)                         (punto 6)  → id o None
      Un post del bot del mismo concepto (partido + familia) que uno puesto a mano ese día no sale: manda el manual.
  calidad(p)                                          (punto 8)  → motivo o None
      Picks: sistema_picks.evaluar_post (75 %, ventaja, cuota). Escalera: escalera.ESCALERA_CUOTA y competición.
  revisar(p, publicados, cola_manual, ahora)                     → ("ok"|"espera"|"no"|"ok_marcos", motivo)
"""
import re
from datetime import datetime, timedelta

MINUTOS_MANUAL = 10
ESCALERA = re.compile(r"^(\d{4}-\d\d-\d\d)-escalera(-r\d*)?$")
GOLES_RESULTADO = ("Match Winner", "Double Chance", "Total - Home", "Total - Away", "Goals Over/Under", "Both Teams Score",
                   "Results/Both Teams Score", "Total Goals/Both Teams To Score", "To Win Either Half", "Win Both Halves",
                   "To Score In Both Halves By Teams", "Asian Handicap", "Draw No Bet", "Goals Over/Under First Half",
                   "Goals Over/Under - Second Half", "Exact Score", "Win to Nil", "Clean Sheet", "First Half Winner",
                   "Both Teams Score - First Half", "Both Teams To Score - Second Half", "Handicap Result")


def es_manual(p):
    """Puesto a mano (Claude o Marcos), no por el bot. Los del bot (auto.json) llevan a veces origen «analista», así que
    eso solo cuenta si el post viene de la cola (_de="cola", lo pone publicar_telegram)."""
    if p.get("origen") == "bot" or p.get("_auto"):
        return False
    return p.get("origen") in ("claude", "marcos") or bool(re.search(r"-pick-claude|-escalera-r\d*$", p.get("id", ""))) \
        or (p.get("_de") == "cola" and p.get("origen") in ("analista", None, ""))


def familia_partido(mercado, opcion=""):
    """Familia para «mismo partido»: goles y resultado van juntos (24/11, Marcos: nunca «marca 2» + «gana»)."""
    m = str(mercado)
    if m in GOLES_RESULTADO or m.startswith("Goals"):
        return "goles/resultado"
    if "Player" in m or "Scorer" in m or "Score or Assist" in m:
        return "jugador:faltas" if "Foul" in m else "jugador:goles" if "Scor" in m else "jugador:tiros"
    if "Corner" in m:
        return "corners"
    if "Card" in m:
        return "tarjetas"
    return m


def _partes(sel):
    s = str(sel).split("|", 2)
    return (s[0], s[1], s[2]) if len(s) == 3 else (None, None, None)


def sels(p):
    return [x for x in p.get("sel") or [] if x and str(x).count("|") >= 2]


def ya_existe_publicado(partido_id, mercado, dia, publicados, excluir_id=None, opcion=""):
    """Motivo si hoy ya salió en Telegram algo del mismo partido y la misma familia (o la misma selección)."""
    fam = familia_partido(mercado, opcion)
    for q in publicados:
        if q.get("id") == excluir_id or str(q.get("enviado") or q.get("fecha") or "")[:10] != dia:
            continue
        for s in sels(q):
            fid, m, o = _partes(s)
            if str(fid) != str(partido_id):
                continue
            if m == mercado and o == opcion:
                return f"ya salió hoy la misma selección ({q['id']})"
            if familia_partido(m, o) == fam:
                return f"ya salió hoy algo de {fam} de ese partido ({q['id']})"
    return None


def escalera_duplicada(p, publicados):
    m = ESCALERA.match(p.get("id", ""))
    if not m:
        return None
    for q in publicados:
        mq = ESCALERA.match(q.get("id", ""))
        if mq and mq.group(1) == m.group(1) and q.get("id") != p.get("id"):
            return f"ya salió la escalera de hoy ({q['id']}); una -r solo sale si la anterior está borrada"
    return None


def mismo_partido(p, publicados, maximo=2):
    """Dos cosas del mismo partido (pick o escalera) solo de familias distintas y como mucho `maximo`."""
    dia = str(p.get("fecha") or "")[:10]
    for s in sels(p):
        fid, m, o = _partes(s)
        mot = ya_existe_publicado(fid, m, dia, publicados, excluir_id=p.get("id"), opcion=o)
        if mot:
            return mot
        n = sum(1 for q in publicados if q.get("id") != p.get("id") and str(q.get("enviado") or "")[:10] == dia
                and any(_partes(x)[0] == fid for x in sels(q)))
        if n >= maximo:
            return f"ya hay {n} cosas de ese partido hoy"
    return None


def manual_reciente(publicados, ahora, minutos=MINUTOS_MANUAL):
    """id de un post manual publicado hace menos de `minutos` (el bot espera), o None."""
    for q in publicados:
        if not es_manual(q) or not q.get("enviado"):
            continue
        try:
            t = datetime.fromisoformat(str(q["enviado"])[:16]).replace(tzinfo=ahora.tzinfo)
        except ValueError:
            continue
        if timedelta(0) <= ahora - t < timedelta(minutes=minutos):
            return q["id"]
    return None


def manual_tapa(p, cola_manual):
    """Si p es del bot y hay uno manual (publicado o pendiente, sin cancelar) del mismo partido y familia ese día."""
    if es_manual(p):
        return None
    dia = str(p.get("fecha") or "")[:10]
    mios = {(_partes(s)[0], familia_partido(*_partes(s)[1:])) for s in sels(p)}
    esc = bool(ESCALERA.match(p.get("id", "")))
    for q in cola_manual:
        if q.get("id") == p.get("id") or str(q.get("fecha") or "")[:10] != dia:
            continue
        if esc and ESCALERA.match(q.get("id", "")):
            return q["id"]   # la escalera puesta a mano manda sobre la del bot
        suyos = {(_partes(s)[0], familia_partido(*_partes(s)[1:])) for s in sels(q)}
        if mios & suyos:
            return q["id"]
    return None


def calidad(p):
    """Motivo si no pasa el listón de calidad, o None."""
    import sistema_picks as SP
    if ESCALERA.match(p.get("id", "")):
        import escalera as E
        cs = [float(c) for c in p.get("cuotas") or []]
        if not cs:
            return "escalera sin cuota"
        total = 1.0
        for c in cs:
            total *= c
        if len(cs) == 2:   # plan B (16/12 12:28): dos fáciles que se acerquen a doblar
            if not (E.PLAN_B_CUOTA[0] <= round(total, 2) <= E.PLAN_B_CUOTA[1]) or \
                    not all(E.PLAN_B_CUOTA_PATA[0] <= c <= E.PLAN_B_CUOTA_PATA[1] for c in cs):
                return f"escalera de 2 patas a @{total:.2f}: el plan B pide dos fáciles y juntas de {E.PLAN_B_CUOTA[0]} a {E.PLAN_B_CUOTA[1]}"
            return None
        if len(cs) > 2 or not (E.ESCALERA_CUOTA[0] <= round(total, 2) <= E.ESCALERA_CUOTA[1]):
            return f"escalera a @{total:.2f}: fuera de {E.ESCALERA_CUOTA[0]}-{E.ESCALERA_CUOTA[1]}"
        prob = p.get("prob_estimada")
        if prob is not None and not E.pasa_liston_escalera(prob, total):
            return f"escalera al {float(prob):.0%} con @{total:.2f}: no llega al 62 % y 8 puntos de ventaja"
        return None
    r = SP.evaluar_post(p)
    return None if r.get("ok") else (r.get("motivo") or "no pasa el listón")


def revisar(p, publicados, cola_manual=(), ahora=None):
    """La revisión común antes de publicar en Telegram un pick o una escalera.
    → ("ok", None) | ("espera", motivo) | ("no", motivo) | ("requiere_ok", motivo)."""
    if not sels(p):
        return ("ok", None)
    mot = escalera_duplicada(p, publicados) or mismo_partido(p, publicados)
    if mot:
        return ("no", mot)
    tapa = manual_tapa(p, cola_manual)
    if tapa:
        return ("no", f"lo puso Claude a mano ({tapa})")
    if ahora and not es_manual(p):
        rec = manual_reciente(publicados, ahora)
        if rec:
            return ("espera", f"hace menos de {MINUTOS_MANUAL} min salió uno a mano ({rec})")
    if p.get("ok_marcos") or p.get("pedida") or p.get("menor_confianza"):
        return ("ok", None)   # Marcos ya dijo que sí, o es el relleno del mínimo diario (11/12, ya decidido en plan_dia)
    mal = calidad(p)
    if mal:
        if es_manual(p) or p.get("origen") == "tipster":
            return ("requiere_ok", mal)
        return ("no", mal)
    return ("ok", None)
