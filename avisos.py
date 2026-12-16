"""
Avisos al móvil por Telegram (privado, solo al dueño del canal):
  - combi en verde (todo lo publicado) y escalera en verde
  - fallos del bot al publicar en Telegram o Threads
Lo ya avisado se guarda en datos/avisos.json. Se ejecuta en el bucle cada ~10 min.
"""
import json
import os
import re
from datetime import datetime, timedelta

from bot import DATOS, MADRID, RAIZ, leer
from publicar_telegram import api

ESTADO = DATOS / "avisos.json"
NOMBRE = {"segura": "COMBI DE DATOS", "cuota_3": "COMBI CUOTA 3", "loca": "COMBI LOCA"}


def main():
    token, canal = os.environ.get("TELEGRAM_TOKEN"), os.environ.get("TELEGRAM_CANAL")
    if not (token and canal):
        return
    ahora = datetime.now(MADRID)
    hecho = set(leer(ESTADO, []) or [])
    avisos = []
    reg = leer(DATOS / "registro_aciertos.json", {}) or {}
    clave = lambda p: f"{p['partido_id']}|{p['mercado']}|{p['opcion']}"
    desde = (ahora - timedelta(days=2)).strftime("%Y-%m-%d")
    control = leer(RAIZ / "publicaciones" / "control.json", {}) or {}

    # 27/10: aciertos de todo lo publicado (combis de partido, x3, loca, escalera…), en cuanto la app los da por verdes
    app = leer(RAIZ / "docs" / "datos.json", {}) or {}
    import re
    for p in app.get("publicados_hoy", []):
        if p.get("estado") != "verde" or "verde-auto" in p["id"] or not re.search(r"-combi-|escalera|-boleto-", p["id"]):
            continue
        import privado
        if privado.solo_telegram() and not privado.es_tg(p):   # 18/11 (Marcos): solo avisos de Telegram
            continue
        k = f"verde-{p['id']}"
        if k in hecho:
            continue
        cuota = f" x{p['cuota']:.2f}".replace(".", ",") if p.get("cuota") else ""
        avisos.append((k, f"✅💚 ¡VERDE{cuota}! {p['titulo']}\n\n" + "\n".join(f"✅ {x['texto']}" for x in p.get("picks", []))
                       + "\n\nEl post de verde sale ahora en el canal y en redes."))
    # 13/12 (Marcos): pick de tiros de jugador que la fuente deja a uno de la línea con tiros sin dueño (bloqueados)
    for k, txt in tiros_dudosos(app.get("publicados_hoy", [])):
        if k not in hecho:
            avisos.append((k, txt))
    esc = leer(DATOS / "escalera.json", {}) or {}
    falta = sin_escalera_hoy(esc, ahora)
    if falta and f"sin-escalera-{falta}" not in hecho:   # 11/12 (Marcos): todos los días tiene que haber escalera
        avisos.append((f"sin-escalera-{falta}", "🪜⚠️ HOY NO HAY ESCALERA: el bot no ha encontrado ningún pick que valga."
                       "\n\nPídele a Claude que la ponga a mano (todos los días tiene que haber escalera)."))
    for h in (esc.get("historial") or [])[-3:]:
        k = f"escalera-{h['dia']}"
        if h.get("resultado") == "verde" and k not in hecho and h["dia"] >= desde:
            avisos.append((k, f"🪜 Escalera día {h['escalon']}: ✅ VERDE, mañana se sube de escalón 🚀"))
    enviados = leer(RAIZ / "publicaciones" / "enviados.json", {}) or {}

    est_redes = leer(RAIZ / "publicaciones" / "enviados_redes.json", {}) or {}
    cola_ = leer(RAIZ / "publicaciones" / "cola.json", []) or []
    ids_cola_ = {x["id"] for x in cola_}
    # 28/10: si un post está en la cola (subido a mano), el del bot con el mismo id no sale: no es un fallo
    for p in cola_ + [
            dict(x, **enviados.get(x["id"], {}), **est_redes.get(x["id"], {})) for x in leer(RAIZ / "publicaciones" / "auto.json", []) or []
            if x["id"] not in ids_cola_]:
        if p["fecha"][:10] < desde:
            continue
        # 27/10: nada de falsas alarmas: un post quitado o cancelado a propósito, o que aún no le toca, no es un fallo
        # (esa mañana saltó «no salió a su hora» con dos combis que se habían quitado a mano)
        if (p["id"] in (control.get("cancelados") or []) or p.get("caducada") in ("quitada", "cancelado")
                or "quitada" in str(p.get("nota", "")) or p["fecha"] > ahora.strftime("%Y-%m-%dT%H:%M")):
            continue
        fallos = dict(p.get("errores_redes") or {})
        if p.get("error"):
            fallos["telegram"] = p["error"]
        if p.get("caducada") is True:
            fallos["telegram"] = "no salió a su hora"
        import privado
        for red, e in fallos.items():
            import destinos
            tecnico = destinos.configurado(destinos.TECNICO)   # 16/12: con el privado «Técnico», también Threads/IG
            if red not in ("telegram", "threads") and not tecnico:   # 27/10: solo Telegram y Threads
                continue
            if red != "telegram" and privado.solo_telegram() and not tecnico:   # 18/11 (Marcos): solo avisos de Telegram
                continue
            k = f"fallo-{p['id']}-{red}"
            if k not in hecho:
                lineas = p["texto"].splitlines()
                avisos.append((k, f"⚠️ Fallo publicando en {red} (post de las {p['fecha'][11:16]}):\n{lineas[0][:60]}\n"
                                  + (f"{lineas[1][:60]}\n" if len(lineas) > 1 and lineas[1].strip() else "")
                                  + f"{str(e)[:200]}"))

    # 27/10 (Marcos): a las 10:00, las 2 combis «Crear apuesta» del día para que las monte en bet365
    k = f"boletos-{ahora:%Y-%m-%d}"
    if ahora.hour >= 10 and k not in hecho:
        try:
            import combis_dia
            bs = combis_dia.boletos(f"{ahora:%Y-%m-%d}", desde=f"{ahora:%Y-%m-%d}T12:00")
            (DATOS / "boletos.json").write_text(json.dumps({"dia": f"{ahora:%Y-%m-%d}", "boletos": bs},
                                                           ensure_ascii=False, default=str), encoding="utf-8")
            for i, b in enumerate(bs, 1):
                avisos.append((f"{k}-{i}", combis_dia.texto_boleto(b, i)
                               + "\n\n🎯 Para tu combinada personal de hoy: móntala en bet365 y mándame la captura aquí. Recorto el dinero y te pregunto antes de subirla."))
            if not bs:
                avisos.append((k, "🎯 Hoy no encuentro partidos para proponerte la combinada personal. Pídesela a Claude o móntala tú y mándame la captura."))
            hecho.add(k)
        except Exception as e:
            print("boletos:", e)
    # 27/10: revisión de cuotas antes de publicar. Si la cuota que pone el texto no cuadra con la real de bet365
    # (patas del mismo partido en «Crear apuesta»), aviso con tiempo para corregirla.
    try:
        import combis_dia
        limite = (ahora + timedelta(hours=24)).strftime("%Y-%m-%dT%H:%M")
        cola_r = leer(RAIZ / "publicaciones" / "cola.json", []) or []
        ids_r = {x["id"] for x in cola_r}
        textos_r = (control.get("textos") or {})
        for p in cola_r + [x for x in leer(RAIZ / "publicaciones" / "auto.json", []) or [] if x["id"] not in ids_r]:
            if p["id"] in textos_r:   # 28/10: si Marcos ya ha editado el texto, la cuota la ha puesto él
                continue
            if p.get("enviado") or p.get("caducada") or not (ahora.strftime("%Y-%m-%dT%H:%M") < p["fecha"] <= limite):
                continue
            real = p.get("cuota_bet365") or combis_dia.cuota_real_sel(p.get("sel"), p.get("cuotas") or [])
            m = re.search(r"(?:Cuota total aprox\.:|CUOTA|Cuota @|x)\s*(\d+,\d+)", p["texto"]) \
                or re.search(r"^🍀 [^\n]*@(\d+,\d+)", p["texto"], re.M)   # 10/11: pick del día con el estilo nuevo
            if not real or not m:
                continue
            pone = float(m.group(1).replace(",", "."))
            k = f"cuota-{p['id']}-{pone}"
            if abs(pone - real) / real > 0.10 and k not in hecho:
                avisos.append((k, f"⚠️ Cuota que no cuadra ({p['fecha'][11:16]}):\n{p['texto'].splitlines()[0][:60]}\n"
                                  f"{p['texto'].splitlines()[1][:60] if len(p['texto'].splitlines()) > 1 else ''}\n"
                                  f"Pone {pone:.2f} y en bet365 saldría ~{real:.2f}. Díselo a Claude o cancélala."))
    except Exception as e:
        print("revisión de cuotas:", e)
    # 15/11 (Marcos): la info «top» de los canales (historias sin pick claro que el bot no sabe copiar solo) → aviso
    # al móvil con el texto, para reenviársela a Claude solo si interesa (sin gastar créditos)
    TOP = re.compile(r"INFORMACI[OÓ]N TOP|INFO TOP|BOMBAZO|STAKAZO|STAKE ?10|TOP TOP|ESPECIAL|M[AÁ]XIMA CONFIANZA", re.I)
    hace = (ahora - timedelta(hours=3)).strftime("%Y-%m-%dT%H:%M")
    for canal_, ms in (leer(DATOS / "tipsters_raw.json", {}) or {}).items():
        for m in ms:
            t = m.get("texto") or ""
            if m.get("fecha", "") >= hace and TOP.search(t) and not re.search(r"click aqu[ií]|adquirirla|bit\.ly", t, re.I):
                k = f"top-{m.get('id') or canal_ + m.get('fecha', '')}"
                if k not in hecho:
                    avisos.append((k, f"🚨 INFO TOP en {canal_} ({m.get('fecha', '')[11:16]})\n\n{t[:3000]}\n\n"
                                      "👉 Si te gusta, reenvíasela a Claude y la sube al momento."))
    # 20/11 (Marcos): combis de un partido por pata (~@1,50) con el dato del jugador, con días de antelación
    # (viernes: el finde; martes: entre semana). Él las monta, manda la captura y se suben (combis_semana.py)
    try:
        import combis_semana as CS
        rango = CS.de_hoy(ahora)
        k = f"combis-semana-{ahora:%Y-%m-%d}"
        if rango and ahora.hour >= 10 and k not in hecho:
            cs = CS.refrescar(ahora).get("combis") or []
            for i, c in enumerate(cs, 1):
                avisos.append((f"{k}-{i}", CS.texto_aviso(c, i, len(cs))))
            hecho.add(k)
    except Exception as e:
        print("combis semana:", e)
    # 22/11: si API-Football responde «plan» (suscripción caducada → plan gratis), aviso al móvil una vez al día
    plan = leer(DATOS / "api_plan.json", {}) or {}
    if plan.get("hora", "")[:10] == ahora.strftime("%Y-%m-%d") and f"api-plan-{plan['hora'][:10]}" not in hecho:
        avisos.append((f"api-plan-{plan['hora'][:10]}",
                       "⚠️ API-Football está en el PLAN GRATIS: el bot no ve marcadores ni resultados (no salen verdes, "
                       "resúmenes ni el directo de la app). Mira la suscripción en dashboard.api-football.com."))
    # 22/11 (Marcos: «la próxima avisa antes»): una vez al día, cuándo caduca la suscripción (endpoint /status, no gasta
    # cuota); si quedan 3 días o menos, aviso al móvil (uno por día hasta que se renueve)
    try:
        aviso_caducidad(ahora, hecho, avisos)
    except Exception as e:
        print("caducidad API:", e)
    # 16/12 (orden de Marcos, punto 1): la tabla de la mañana, una sola, entre las 10:00 y las 10:25 → «Operaciones»
    try:
        import tabla_manana
        x = tabla_manana.que_mandar(ahora, enviada=f"tabla-manana-{ahora:%Y-%m-%d}" in hecho)
        if x:
            avisos.insert(0, x)
    except Exception as e:
        print("tabla de la mañana:", str(e)[:200])
    # 16/12 (orden de Marcos, punto 3.2): el resumen de cada calibración (calibracion.py) → «Operaciones»
    try:
        cal = leer(DATOS / "calibracion_estado.json", {}) or {}
        inf = DATOS / "calibracion_informe.md"
        if cal.get("hora") and inf.exists() and f"calibracion-{cal['hora']}" not in hecho:
            avisos.append((f"calibracion-{cal['hora']}", inf.read_text(encoding="utf-8")[:3900]))
    except Exception as e:
        print("calibración (aviso):", str(e)[:200])
    # avisos sueltos que dejo yo a mano (p. ej. una prueba): datos/avisos_manuales.json = [{"k", "texto"}]
    for x in leer(DATOS / "avisos_manuales.json", []) or []:
        if x["k"] not in hecho:
            avisos.append((x["k"], x["texto"]))
    if not ESTADO.exists():   # primera vez: no se avisa de lo viejo
        hecho |= {k for k, _ in avisos}
        avisos = []
    if not avisos:
        ESTADO.write_text(json.dumps(sorted(hecho)[-1000:]), encoding="utf-8")
        return
    admins = api(token, "getChatAdministrators", {"chat_id": canal})["result"]
    duenio = next(a["user"]["id"] for a in admins if a["status"] == "creator")
    import destinos   # 16/12 (orden de Marcos, punto 4): técnico → «Técnico»; decisiones → «Operaciones»
    for k, texto in avisos[:8]:
        try:
            destinos.enviar(token, canal, destinos.tipo_de(k, texto), texto, duenio=duenio)
            hecho.add(k)
        except Exception as e:
            print("aviso no enviado:", e)
    ESTADO.write_text(json.dumps(sorted(hecho)[-1000:]), encoding="utf-8")
    print(f"Avisos enviados: {len(avisos[:8])}")


AVISO_DIAS = 3


def aviso_caducidad(ahora, hecho, avisos, api_get=None):
    hoy = ahora.strftime("%Y-%m-%d")
    est = leer(DATOS / "api_suscripcion.json", {}) or {}
    if est.get("mirado") != hoy:
        if api_get is None:
            clave = os.environ.get("API_FOOTBALL_KEY")
            if not clave:
                return
            from bot import API
            api_get = API(clave).get
        r = api_get("status")
        sub = (r or {}).get("subscription") if isinstance(r, dict) else None
        if not sub:
            return
        est = {"mirado": hoy, "plan": sub.get("plan"), "fin": str(sub.get("end") or "")[:10], "activa": sub.get("active")}
        (DATOS / "api_suscripcion.json").write_text(json.dumps(est, ensure_ascii=False) + "\n", encoding="utf-8")
    if not est.get("fin"):
        return
    quedan = (datetime.fromisoformat(est["fin"]).date() - ahora.date()).days
    if quedan <= AVISO_DIAS and f"api-caduca-{hoy}" not in hecho:
        cuando = "HOY" if quedan <= 0 else "mañana" if quedan == 1 else f"en {quedan} días"
        avisos.append((f"api-caduca-{hoy}", f"💳 La suscripción de API-Football ({est.get('plan')}) caduca {cuando} ({est['fin']}). "
                       "Renuévala en dashboard.api-football.com o el bot se queda sin marcadores, verdes ni resúmenes."))


def tiros_dudosos(publicados):
    """13/12: picks de tiros de jugador con el partido acabado que siguen sin resolver (picks.tiro_dudoso): la fuente
    no le da el tiro, pero su equipo tiene tiros bloqueados sin dueño. Se avisa para mirarlo en bet365/SofaScore."""
    out = []
    for p in publicados:
        for x in p.get("picks") or []:
            if x.get("estado") in ("verde", "rojo", "anulada") or x.get("estado_partido") not in ("FT", "AET", "PEN"):
                continue
            if "tiro" not in (x.get("texto") or "").lower():
                continue
            out.append((f"tiro-dudoso-{p['id']}-{x.get('texto')}",
                        f"🔎 REVISA ESTE TIRO: {x.get('texto')} ({x.get('partido')})\n\nEl partido ha acabado y la fuente no le "
                        "da el tiro, pero su equipo tiene tiros bloqueados sin dueño. bet365 los paga. Míralo en bet365 o "
                        "SofaScore y díselo a Claude: si tuvo el tiro → verde; si no → rojo. Hasta entonces no cuenta."))
    return out


def sin_escalera_hoy(esc, ahora, hora="10:30"):
    """11/12 (Marcos: «tiene que haber todos los días una escalera, que es un buen gancho»). Devuelve el día de hoy
    si a partir de las 10:30 no hay escalera para hoy (ni preparada, ni jugada, ni puesta a mano en la cola)."""
    hoy = ahora.strftime("%Y-%m-%d")
    if ahora.strftime("%H:%M") < hora:
        return None
    if (esc.get("actual") or {}).get("dia") == hoy or any(h.get("dia") == hoy for h in esc.get("historial") or []):
        return None
    if hoy in (esc.get("rechazadas") or []):   # 16/12 tarde: la rechazó Marcos con ❌; no se pide otra
        return None
    cola = leer(RAIZ / "publicaciones" / "cola.json", []) or []
    if any(x.get("id") == f"{hoy}-escalera" for x in cola):
        return None
    return hoy


if __name__ == "__main__":   # 16/12: al final (estaba en medio y main() caía: tiros_dudosos sin definir)
    main()
