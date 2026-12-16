"""16/12 (orden de Marcos, punto 3.1: «Registro obligatorio de cada pick»). Un solo registro de TODOS los picks de
Telegram (publicados o no) en datos/registro_telegram.json, con los campos de la orden:

    id, fecha, partido, mercado, cuota, prob_estimada, fuente_stats, publicado, resultado (verde/rojo/anulado/
    pendiente), cuota_correcta, borrado, notas
y además: sel, opcion, competicion, liga_id, familia, origen, mensaje_id, cancelado, motivo_no_publicado,
cuota_bet365 (la del feed cuando se miró), actualizado.

No depende de que nadie «lo apunte» al publicar (sistema_picks.apuntar existía pero no lo llamaba nadie y
calibracion_tg.json se quedó con 1 pick): se RECONSTRUYE leyendo la cola, auto.json, enviados.json, control.json
y borrados.json, y los resultados de los partidos (escalera.resultado → picks.evaluar_pick). Se puede correr
cuantas veces se quiera; lo que ya estaba (cuota_correcta, notas a mano) se conserva.
Uso: python3 registro_picks.py            (lo corre el bucle de Telegram como mucho una vez por hora)
"""
import json
import re
from datetime import datetime, timedelta

from bot import DATOS, MADRID, RAIZ, leer

REGISTRO = DATOS / "registro_telegram.json"
PUB = RAIZ / "publicaciones"
DESDE = "2026-12-11"          # desde el sistema de picks del 11/12
TOLERANCIA_CUOTA = 0.08       # la cuota publicada vale si no se aleja más de un 8 % de la de bet365
ES_PICK = re.compile(r"^\d{4}-\d\d-\d\d-(pick-|escalera(-r\d*)?$)")
CAMPOS = ("id", "fecha", "partido", "mercado", "opcion", "sel", "cuota", "prob_estimada", "fuente_stats", "publicado",
          "resultado", "cuota_correcta", "borrado", "notas")


def _posts():
    """Todos los posts de picks/escalera de Telegram desde DESDE: cola (manda) + auto con su estado de enviados."""
    cola = leer(PUB / "cola.json", []) or []
    cola = cola if isinstance(cola, list) else cola.get("posts", [])
    auto = leer(PUB / "auto.json", []) or []
    auto = auto if isinstance(auto, list) else auto.get("posts", [])
    env = leer(PUB / "enviados.json", {}) or {}
    por_id = {p["id"]: dict(p, **(env.get(p["id"]) or {}), _de="auto") for p in auto}
    por_id.update({p["id"]: dict(p, _de="cola") for p in cola})
    return [p for i, p in sorted(por_id.items()) if i[:10] >= DESDE and ES_PICK.match(i)
            and "verde" not in i and "rojo" not in i and (p.get("sel") or [])]


def fuente(p):
    o = p.get("origen") or ""
    if o == "tipster" or "-pick-tip-" in p["id"]:
        return "copia de tipster"
    if p.get("_de") == "auto" or p.get("_auto") or re.search(r"-pick-(seguro|extra)", p["id"]):
        return "bot (picks_datos / API-Football)"
    if o in ("claude", "analista") or "-pick-claude" in p["id"] or re.search(r"-escalera(-r\d*)?$", p["id"]):
        return "Claude (StatsHub + bet365)"
    return "bot (picks_datos / API-Football)"


def cuota_feed(sel):
    """Cuota de bet365 que trae el feed (datos/proximos) para esa selección, o None."""
    return linea_feed(sel)[0]


def linea_feed(sel):
    """(cuota, nota): la cuota del feed, o None con la nota de por qué falta. 16/12 (segunda orden, punto 4): si el
    partido está en el feed pero esa LÍNEA no, se dice cuál falta y qué trae («Fiorentina más de 2 córners»: el feed
    solo traía Over 3.5). Si el partido ya no está en el feed (archivo borrado tras jugarse), nota None."""
    try:
        fid, m, o = sel.split("|", 2)
        ruta = DATOS / "proximos" / f"{int(fid)}.json"
        if not ruta.exists():
            return None, None
        ex = leer(ruta, {}) or {}
        ops = (ex.get("cuotas") or {}).get(m)
        for oo, c in ops or []:
            if oo == o:
                return float(c), None
        if not ops:
            return None, f"el mercado {m} no viene en el feed de bet365"
        return None, f"la línea {o} de {m} no viene en el feed de bet365 (trae: {', '.join(x for x, _ in ops[:6])})"
    except Exception:
        return None, None


def resultado_sel(sel):
    """'verde' / 'rojo' / 'anulado' / 'pendiente' de una selección, con el resultado del partido."""
    try:
        import escalera
        fid, m, o = sel.split("|", 2)
        tipo = "jugador" if "Player" in m else "equipo"
        r = escalera.resultado({"partido_id": int(fid), "mercado": m, "opcion": o, "tipo": tipo})
    except Exception:
        return "pendiente"
    return {True: "verde", False: "rojo", "anulada": "anulado"}.get(r, "pendiente")


def resultado_post(sels):
    rs = [resultado_sel(s) for s in sels]
    if "rojo" in rs:
        return "rojo"
    if "pendiente" in rs:
        return "pendiente"
    if all(r == "anulado" for r in rs):
        return "anulado"
    return "verde"


def partido(sel):
    try:
        ex = leer(DATOS / "proximos" / f"{int(sel.split('|')[0])}.json", {}) or {}
        t = (ex.get("partido") or {}).get("teams") or {}
        if t:
            return f"{t['home']['name']} – {t['away']['name']}", (ex["partido"].get("league") or {})
        p = leer(DATOS / "partidos" / f"{int(sel.split('|')[0])}.json", {}) or {}
        if p:
            return f"{p['local']['nombre']} – {p['visitante']['nombre']}", {"id": p.get("liga")}
    except Exception:
        pass
    return None, {}


def construir(previo=None, ahora=None):
    import sistema_picks as SP
    ahora = ahora or datetime.now(MADRID)
    previo = previo if previo is not None else (leer(REGISTRO, {}) or {})
    control = leer(PUB / "control.json", {}) or {}
    borrados = set(leer(PUB / "borrados.json", []) or [])
    out = {}
    for p in _posts():
        sels = [s for s in p.get("sel") or [] if s]
        cuotas = list(p.get("cuotas") or [])
        viejo = previo.get(p["id"]) or {}
        sel = sels[0] if len(sels) == 1 else " + ".join(sels)
        _, m, o = sels[0].split("|", 2) if len(sels) == 1 else (None, "doble", " + ".join(s.split("|", 2)[2] for s in sels))
        cuota = cuotas[0] if len(cuotas) == 1 else (round(__import__("math").prod(float(c) for c in cuotas), 2) if cuotas else None)
        prob = p.get("prob_estimada")
        if prob is None and len(sels) == 1:
            try:
                prob = SP.prob_de_sel(sels[0])
            except Exception:
                prob = None
        publicado = bool(p.get("mensaje_id"))
        feed, falta = linea_feed(sels[0]) if len(sels) == 1 else (None, None)
        cc = viejo.get("cuota_correcta")
        if cc is None and feed and cuota:
            cc = abs(float(cuota) - feed) / feed <= TOLERANCIA_CUOTA
        if cc is None and falta:   # la línea existe en bet365 pero no en el feed: no se pudo comprobar con el feed
            cc = False
        nom, liga = partido(sels[0])
        motivo = p.get("caducada") or ("cancelado" if p["id"] in control.get("cancelados", []) else None) or \
            ("espera el OK de Marcos" if p.get("requiere_ok") and not publicado else None)
        notas = viejo.get("notas") or p.get("nota") or ""
        falta_ = viejo.get("linea_sin_feed") or falta
        if falta_ and falta_ not in notas:
            notas = (notas + " · " if notas else "") + falta_
        out[p["id"]] = {
            "id": p["id"], "fecha": p.get("fecha"), "partido": nom or viejo.get("partido"), "mercado": m, "opcion": o,
            "sel": sel, "cuota": cuota, "prob_estimada": prob, "fuente_stats": fuente(p), "publicado": publicado,
            "resultado": resultado_post(sels), "cuota_correcta": cc, "borrado": p["id"] in borrados, "notas": notas,
            # extra
            "mensaje_id": p.get("mensaje_id"), "cancelado": p["id"] in control.get("cancelados", []),
            "motivo_no_publicado": None if publicado else motivo, "origen": p.get("origen"),
            "competicion": liga.get("name") or viejo.get("competicion"), "liga_id": liga.get("id") or viejo.get("liga_id"),
            "familia": SP.familia(m, o) if len(sels) == 1 else "doble", "cuota_bet365": feed or viejo.get("cuota_bet365"),
            "linea_sin_feed": falta_,
            "actualizado": ahora.strftime("%Y-%m-%dT%H:%M")}
    # lo que ya no está en las colas (se limpian) se conserva tal cual
    for k, v in previo.items():
        out.setdefault(k, v)
    return dict(sorted(out.items()))


def debe_correr(ahora, estado):
    """Como mucho una vez por hora (el bucle de Telegram lo llama cada pocos minutos)."""
    ult = estado.get("registro")
    return not ult or datetime.fromisoformat(ult) <= ahora.replace(tzinfo=None) - timedelta(minutes=60)


def main():
    ahora = datetime.now(MADRID)
    est_f = DATOS / "registro_picks_estado.json"
    est = leer(est_f, {}) or {}
    if not debe_correr(ahora, est):
        return
    reg = construir(ahora=ahora)
    REGISTRO.write_text(json.dumps(reg, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    est["registro"] = ahora.strftime("%Y-%m-%dT%H:%M")
    est_f.write_text(json.dumps(est) + "\n", encoding="utf-8")
    from collections import Counter
    print(f"registro_picks: {len(reg)} picks · " + ", ".join(f"{k} {v}" for k, v in Counter(x['resultado'] for x in reg.values()).items()))
    try:
        import calibracion
        calibracion.main(ahora)
    except Exception as e:
        print("calibración:", str(e)[:200])


if __name__ == "__main__":
    main()
