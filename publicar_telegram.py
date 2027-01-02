"""
Publicador de Telegram para el canal Combilocas.

Lee publicaciones/cola.json y publica en el canal las que ya han llegado a su
hora. Cada publicación enviada se marca con el id del mensaje para que nunca
salga dos veces. Lo lanza GitHub Actions cada 15 minutos.

Formato de cada publicación en la cola:
{
  "id": "2026-10-27-picks-manana",      # único
  "fecha": "2026-10-27T23:00",          # hora de España
  "texto": "🔥 9 PICKS PARA MAÑANA ...",
  "foto": "publicaciones/fotos/x.jpg"   # opcional (o null)
}
"""

import json
import re
import os
import sys
import time
import uuid
from datetime import datetime, timedelta
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo
from incidencias import ambiguo

RAIZ = Path(__file__).resolve().parent
COLA = RAIZ / "publicaciones" / "cola.json"        # posts manuales (estado dentro)
# Regla (23/10): lo que sale en un sitio sale en todos (Threads, Instagram, Facebook y Telegram).
# Los posts automáticos de El Analista solo podrían ir a Telegram, así que no se publican solos:
# se usan como borrador y se programan a la vez en todas las redes.
AUTOS = [RAIZ / "publicaciones" / "auto.json"]   # posts del bot (plantillas.py); alineaciones.json ya no
ENVIADOS = RAIZ / "publicaciones" / "enviados.json"  # estado de los de auto.json
CONTROL = RAIZ / "publicaciones" / "control.json"    # decisiones desde el móvil (asistente)
MADRID = ZoneInfo("Europe/Madrid")
PIE = "🔞 +18 | Juega con responsabilidad"
MAX_RETRASO = timedelta(minutes=45)   # más tarde ya no se publica: podría haber empezado el partido
LIMITE_TEXTO = 4096
LIMITE_PIE_FOTO = 1024



def combi_no_pedida(p):
    """20/11 (Marcos: «no quiero combis en Telegram a no ser que te la pida o la suba yo»): en Telegram solo picks
    sueltos. Pasan: lo que sube él (boletos, origen marcos/asistente), lo que pidió (pedida=True), verdes, balances,
    listas y la escalera. Desde el 21/11 (lo de hoy ya publicado no se toca)."""
    import re as _re
    if str(p.get("fecha", "")) < "2026-11-21" or p.get("pedida") or p.get("origen") in ("marcos", "asistente"):
        return None
    if _re.search(r"verde|rojo|balance|boleto|lista|escalera|resumen|acertad", p.get("id", "")):
        return None
    patas = {s_ for s_ in p.get("sel") or [] if s_}
    # 24/11: las copias de tipster sin «sel» (p. ej. «Combinada para hoy… 🍀 Doble… 🍀 Doble…») también son combis
    lineas = sum(1 for l in (p.get("texto") or "").splitlines() if l.strip().startswith("🍀"))   # «otro pick 🍀» no cuenta
    # 25/11: «🍀 Crear apuesta: gana Barcelona + más de 2,5 + marca Raphinha» es una combi en una sola línea
    if re.search(r"crear apuesta|\S\s\+\s\S", " ".join(l for l in (p.get("texto") or "").splitlines()
                                                     if l.strip().startswith("🍀")), re.I):
        lineas = max(lineas, 2)
    if len(patas) > 1 or len(p.get("cuotas") or []) > 1 or lineas > 1 or "-combi-" in p.get("id", ""):
        return "combi: en Telegram solo picks sueltos (Marcos 20/11)"
    return None

ENVIOS_TG = {"sendMessage", "sendPhoto", "sendAnimation", "sendVideo", "sendDocument", "sendMediaGroup", "sendPoll",
             "sendSticker", "sendAudio", "sendVoice", "copyMessage", "forwardMessage"}
PERMITIR_CANAL = False   # solo lo pone a True el bucle de publicar_telegram.main (que ya filtra con pausa_contenido)


def canal_en_pausa_total():
    try:
        return bool(json.loads((RAIZ / "publicaciones" / "control.json").read_text(encoding="utf-8"))
                    .get("pausa_telegram_total"))
    except Exception:
        return False


def bloqueo_canal(metodo, datos):
    """23/12 (Marcos: «se sigue subiendo familia, buenos días… No quiero que se suba nada que no suba yo»): con la pausa
    total, NADA llega al canal desde ningún script (marca_tg, grandes_aciertos, avisos, asistente…). Solo pasa lo
    que publica publicar_telegram.main, que ya deja salir únicamente lo permitido."""
    canal = os.environ.get("TELEGRAM_CANAL")
    return bool(metodo in ENVIOS_TG and canal and str((datos or {}).get("chat_id")) in (str(canal), "@tipscombilocas")
                and not PERMITIR_CANAL and canal_en_pausa_total())


def api(token, metodo, datos=None, archivo=None, campo="photo", tipo="image/jpeg"):
    if bloqueo_canal(metodo, datos):
        raise RuntimeError("Telegram en pausa total: no se envía nada al canal (control.json)")
    url = f"https://api.telegram.org/bot{token}/{metodo}"
    if archivo:
        frontera = uuid.uuid4().hex
        cuerpo = b""
        for k, v in datos.items():
            cuerpo += (f"--{frontera}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n").encode()
        nombre = Path(archivo).name
        cuerpo += (f"--{frontera}\r\nContent-Disposition: form-data; name=\"{campo}\"; filename=\"{nombre}\"\r\n"
                   f"Content-Type: {tipo}\r\n\r\n").encode()
        cuerpo += Path(archivo).read_bytes() + f"\r\n--{frontera}--\r\n".encode()
        req = Request(url, data=cuerpo, headers={"Content-Type": f"multipart/form-data; boundary={frontera}"})
    else:
        req = Request(url, data=json.dumps(datos).encode(), headers={"Content-Type": "application/json"})
    for intento in range(3):
        try:
            with urlopen(req, timeout=60) as r:
                return json.load(r)
        except HTTPError as e:
            resp = json.loads(e.read() or b"{}")
            espera = resp.get("parameters", {}).get("retry_after")
            if e.code == 429 and espera:
                time.sleep(espera + 1)
                continue
            raise RuntimeError(f"Telegram {e.code}: {resp.get('description')}")
        except (URLError, TimeoutError):
            if metodo in ("sendMessage", "sendPhoto"):
                raise RuntimeError("Envío sin confirmación: comprueba el canal antes de repetir") from None
            time.sleep(5)
    raise RuntimeError("Telegram no responde")


CUOTA_ANIMACION = 3.0   # 12/11 (Marcos: «la del verde solo para buenas cuotas acertadas»)
ANIMACION_VERDE = RAIZ / "publicaciones" / "media" / "marca" / "verde.mp4"


def cuota_de_verde(p, texto):
    """Cuota de un verde («¡VERDE x3,42!»); None si no es un verde."""
    if not (p.get("resultado") == "verde" or p.get("verde_de") or "verde" in p.get("id", "")):
        return None
    m = re.search(r"VERDE\s*x\s*(\d+[.,]\d+)", texto, re.I) or re.search(r"Cuota\s*@?\s*(\d+[.,]\d+)", texto)
    return float(m.group(1).replace(",", ".")) if m else None


def solo_cuota_fuera(motivo, p):
    """20/12: el pick del Depor (ambos marcan, aprobado a @1,80) se tiró para siempre porque bet365 lo subió un rato a
    @1,91 («pata de más de 1,80»); a las 14:40 volvía a estar a @1,80. Si lo ÚNICO que falla es la cuota (alta o baja),
    el post espera y se vuelve a mirar en la siguiente vuelta (cuotas_frescas la refresca), sin caducar."""
    partes = [m.strip() for m in str(motivo).split(";") if m.strip()]
    return bool(partes) and all(re.match(r"(pata de más de|una pata a|cuota \d)", m) for m in partes)


def plan_b(p, cola):
    """21/12 (Marcos: «pon 2 jugadores ordenados por prioridad; si sale titular uno, que entre ese, y si no, el otro»).
    Un post con "solo_si_no_sale": "<id de la opción 1>" espera a que se sepa qué pasa con la opción 1: si la 1 sale,
    este caduca; si la 1 no sale (no es titular, caducada o cancelada), este sigue su camino normal (con su propia
    comprobación de alineación). None = no es un plan B."""
    uno = p.get("solo_si_no_sale")
    if not uno:
        return None
    o = next((x for x in cola if x.get("id") == uno), None)
    if o is None:
        return None
    if o.get("mensaje_id") or o.get("enviado"):
        return "caduca"
    if o.get("caducada"):
        return None
    return "espera"


def ok_de_marcos(p, control):
    """21/12: «Gana el Porto» (aprobado por Marcos) se tiró por «fuera de las 5 grandes». Si Marcos lo aprobó a mano
    (ok_marcos o control.aprobados), su OK manda sobre la regla de ligas del día."""
    return bool(p.get("ok_marcos") or (control.get("aprobados") or {}).get(p.get("id")))


def pausa_contenido(p, control):
    """16/12 13:00 (Marcos: «páralo todo y vamos a revisarlo con lo nuevo»). control.json «pausa_telegram»: true para
    el contenido NUEVO de Telegram (picks, escalera, combis, copias, buenos días…) pero no los verdes, rojos, resúmenes
    ni el directo de lo ya publicado. A diferencia de «pausa», no toca Threads/Instagram (van aparte)."""
    if control.get("pausa_telegram_total"):   # 22/12 (Marcos: «pausa todas las publicaciones de Telegram» hasta que vuelva
        # la liga): no sale NADA (ni verdes ni resúmenes) salvo lo que esté en «permitidos_en_pausa» (p. ej. el aviso)
        # 02/01 (Marcos: «revisa que luego el bot suba solo cuando acierte»): el verde de un post que él dejó salir,
        # también sale solo
        dejar = set(control.get("permitidos_en_pausa") or [])
        return p.get("id") not in dejar and not (p.get("verde_de") and p["verde_de"] in dejar)
    return bool(control.get("pausa_telegram")) and not ES_RESULTADO.search(p.get("id", "")) and not p.get("verde_de") \
        and not p.get("ok_marcos") \
        and not (control.get("aprobados") or {}).get(p.get("id"))   # lo que Marcos aprueba (chat o ✅) sí sale (17/12)


def ok_marcos_desde(p, ahora):
    """19/12 (Marcos: «arréglalo para que salga todo automático hoy»): un post con requiere_ok y "ok_marcos": true
    ya está aprobado; antes solo valía control.aprobados y la escalera se quedó esperando. Sale a su hora; si esa hora
    ya pasó, cuenta desde ahora (no caduca por el retraso del OK)."""
    if not p.get("ok_marcos"):
        return None
    f = datetime.fromisoformat(p["fecha"]).replace(tzinfo=MADRID)
    return (f if f > ahora else ahora).strftime("%Y-%m-%dT%H:%M")


def ok_automatico(p, ahora):
    """16/12 (orden de Marcos, punto 1: «Si a las 10:30 no he contestado, sale la tuya»): un post con requiere_ok y
    «ok_auto»: "HH:MM" (la escalera que propone Claude) sale solo a esa hora de su día si Marcos no ha dicho nada.
    Si lo cancela (control.json «cancelados») no sale. Devuelve la hora ISO de salida o None."""
    h = p.get("ok_auto")
    if not h or not re.match(r"^\d\d:\d\d$", str(h)):
        return None
    cuando = datetime.fromisoformat(f"{p['fecha'][:10]}T{h}").replace(tzinfo=MADRID)
    return cuando.strftime("%Y-%m-%dT%H:%M") if ahora >= cuando else None


def foto_de_marca(p, texto):
    """12/11 (Marcos: «activa todo menos el balance de la noche»): la escalera, el pick del día y los rojos, que
    salían sin foto en Telegram, llevan la imagen de la marca (publicaciones/media/marca)."""
    pid = p.get("id", "")
    if len(texto) > LIMITE_PIE_FOTO:
        return None
    nombre = ("hoy-no.jpg" if "rojo" in pid else "escalera.jpg" if re.search(r"-escalera(-r\d*)?$", pid)   # 16/12: la repuesta salió sin foto
              else "pick-del-dia.jpg" if pid.endswith("-pick-seguro") else None)
    if not nombre or (p.get("verde_de") and "rojo" not in pid):
        return None
    f = RAIZ / "publicaciones" / "media" / "marca" / nombre
    return str(f.relative_to(RAIZ)) if f.exists() else None


def animacion_verde(token, canal, p, texto):
    """Tras un verde de buena cuota (3,00 o más), el «¡VERDE! PARA DENTRO» animado (imagen de la marca)."""
    c = cuota_de_verde(p, texto)
    if not c or c < CUOTA_ANIMACION or not ANIMACION_VERDE.exists():
        return False
    try:
        api(token, "sendAnimation", {"chat_id": canal}, archivo=ANIMACION_VERDE, campo="animation", tipo="video/mp4")
        p["animacion"] = True
        return True
    except Exception as e:
        print(f"Animación del verde {p['id']}: {e}")
        return False


def preparar_texto(texto):
    # 27/10: sin el aviso de +18 (lo pidió Marcos)
    texto = texto.replace("jugarbien.es", "")
    texto = re.sub(r"\n*🔞 \+18 \| Jueg[ao] (?:con )?responsab\w*", "", texto).rstrip()
    from nombres import espanol   # 15/11: países en español y sin «el» delante
    return espanol(texto)


def comprobar(token, canal, ahora):
    """Guarda en publicaciones/estado.json si el bot funciona y es admin del canal."""
    estado = {"comprobado": ahora.strftime("%Y-%m-%d %H:%M")}
    try:
        yo = api(token, "getMe", {})["result"]
        estado["bot"] = "@" + yo["username"]
        miembro = api(token, "getChatMember", {"chat_id": canal, "user_id": yo["id"]})["result"]
        estado["rol"] = miembro.get("status")
        estado["puede_publicar"] = bool(miembro.get("can_post_messages"))
    except Exception as e:
        estado["error"] = str(e)
    ruta = RAIZ / "publicaciones" / "estado.json"
    anterior = json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else {}
    if {k: v for k, v in anterior.items() if k != "comprobado"} != {k: v for k, v in estado.items() if k != "comprobado"}:
        ruta.write_text(json.dumps(estado, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("Estado:", estado)


ES_RESULTADO = re.compile(r"verde|rojo|balance|resumen|resultado|directo|noche|pleno")
DESDE_BUENOS, HASTA_BUENOS = (1, 0), (10, 20)   # de 01:00 a 10:20: lo nuevo espera al «buenos días»


def espera_buenos_dias(p, ahora):
    """16/11 (Marcos: «antes de nada tienes que subir el buenos días y luego el contenido»; a las 03:11 salió una copia
    de tipster): de madrugada y por la mañana no sale nada nuevo hasta que se haya publicado el buenos días de hoy.
    Los resultados (verdes de la noche) sí. Lo que espera sale después del buenos días (no caduca)."""
    if ES_RESULTADO.search(p["id"]) or p.get("verde_de") or p.get("resultado"):
        return False
    ini = ahora.replace(hour=DESDE_BUENOS[0], minute=DESDE_BUENOS[1], second=0, microsecond=0)
    fin = ahora.replace(hour=HASTA_BUENOS[0], minute=HASTA_BUENOS[1], second=0, microsecond=0)
    if not ini <= ahora <= fin:
        return False
    try:
        est = json.loads((RAIZ / "datos" / "marca_tg.json").read_text(encoding="utf-8"))
    except Exception:
        est = {}
    return est.get("buenos_dias") != ahora.strftime("%Y-%m-%d")


def sin_porque(texto):
    return not re.search(r"👨‍💻|Por qué|^\s*•", texto or "", re.M)   # «🧠 Pensada con calma» es una etiqueta, no un porqué


# 23/11 (Marcos: «es por la mañana, todavía no han mandado ningún pick y ya pone "otro pick que nos gusta"… que tengan
# sentido, que vayan unas con otras: empezamos el día con este pick»): si es el primer pick del día en Telegram, la frase
# de «otro» se cambia por una de empezar; y una de empezar, si ya ha salido alguno, por una de «otro».
OTRO = re.compile(r"^(Otro pick|Vamos con otro|Os dejo otro|Este también|Seguimos con|Y otro|Otro más)", re.I)
EMPEZAR = re.compile(r"^(Empezamos|Arrancamos|Abrimos el día|Primer pick)", re.I)
FRASES_EMPEZAR = ["Empezamos el día con este pick, familia 👇", "Arrancamos el día con este 🔥", "Abrimos el día con este pick 🍀"]
EL_PICK = re.compile(r"\bel pick\b", re.I)
try:
    from plantillas import SALUDOS_PICK as _S
    from copiar_tipsters import ABRE_PICK as _A, ABRE_COMBI as _C
    SALUDOS = set(_S) | set(_A) | set(_C)
except Exception:
    SALUDOS = set()
FRASES_OTRO = ["Vamos con otro pick, familia 👇", "Seguimos con otro que nos gusta 🔥", "Os dejo otro pick que pinta muy bien 👀"]


HORA_MANANA = "21:00"   # 23/11 (Marcos: «¿por qué sube un pick para mañana si todavía no ha dado ni los de hoy?»)


def dia_del_pick(p):
    """El día (Madrid) del primer partido del pick, de datos/proximos; None si no se sabe."""
    from bot import EXTRA
    dias = []
    for s_ in p.get("sel") or []:
        try:
            ex = json.loads((EXTRA / f"{str(s_).split('|')[0]}.json").read_text(encoding="utf-8"))
            dias.append(datetime.fromisoformat(ex["partido"]["fixture"]["date"]).astimezone(MADRID).strftime("%Y-%m-%d"))
        except Exception:
            pass
    return min(dias) if dias else None


def espera_a_la_noche(p, ahora):
    """Un pick de un partido de otro día no sale hasta las 21:00 de la víspera (detrás de los de hoy)."""
    d = dia_del_pick(p) if es_pick(p) else None
    return bool(d and d > ahora.strftime("%Y-%m-%d") and ahora.strftime("%H:%M") < HORA_MANANA)


def borrados_tg():
    try:
        return set(json.loads((RAIZ / "publicaciones" / "borrados.json").read_text(encoding="utf-8")))
    except Exception:
        return set()


GOLES_RESULTADO = ("Match Winner", "Double Chance", "Total - Home", "Total - Away", "Goals Over/Under", "Both Teams Score",
                   "Results/Both Teams Score", "To Win Either Half", "Win Both Halves", "To Score In Both Halves By Teams",
                   "Asian Handicap", "Draw No Bet", "Goals Over/Under First Half", "Goals Over/Under - Second Half",
                   "Exact Score", "Win to Nil", "Clean Sheet")


def choque_partido(p, otros):
    """24/11: id del pick de hoy que impide sacar p: otro de goles/resultado del mismo partido si p también lo es
    («Marsella marca 2» + «gana el Marsella»), o ya hay 2 picks de ese partido. None si puede salir."""
    def partidos(q):
        return {x.split("|")[0] for x in q.get("sel") or []}
    def de_goles(q):
        return any(x.split("|")[1] in GOLES_RESULTADO for x in q.get("sel") or [] if x.count("|") >= 2)
    mios = partidos(p)
    mismos = [q for q in otros if mios & partidos(q)]
    if len(mismos) >= 2:
        return mismos[0]["id"]
    return next((q["id"] for q in mismos if de_goles(p) and de_goles(q)), None)


def es_pick(p):
    return bool(p.get("sel")) and not ES_RESULTADO.search(p["id"]) and "-verde" not in p["id"]


def primera_frase(p, texto, primero):
    lineas = texto.split("\n", 1)
    cab, resto = lineas[0], (lineas[1] if len(lineas) > 1 else "")
    n = sum(map(ord, p["id"]))
    c = cab.strip()
    # 23/11 12:37 (Marcos: «ha subido "Os dejo el pick, familia", ¿a qué se refiere con EL pick?»): cualquier saludo
    # genérico del primer pick pasa a «Empezamos el día…»; después, los de «el pick» pasan a «otro pick»
    saludo = c in SALUDOS or OTRO.search(c) or EMPEZAR.search(c)
    if primero and saludo and not EMPEZAR.search(c):
        cab = FRASES_EMPEZAR[n % len(FRASES_EMPEZAR)]
    elif not primero and (EMPEZAR.search(c) or EL_PICK.search(c)):
        cab = FRASES_OTRO[n % len(FRASES_OTRO)]
    return cab + ("\n" + resto if len(lineas) > 1 else "")


def con_porque(p, texto):
    """16/11 (Marcos: «en Telegram tiene que haber explicación… por qué coges cada pick o cosas de ese partido»): si un
    pick va sin porqué, se le añaden 1-3 razones (razones.py: forma, tabla, rachas) y qué se juega cada uno."""
    if ES_RESULTADO.search(p["id"]) or not p.get("sel") or not sin_porque(texto):
        return texto
    frases = []
    try:
        import picks as P
        import que_se_juegan
        import razones
        from bot import EXTRA
        from nombres import espanol
        hist = P.historial()
        # 08/12: si el pick es de los que el bot elige por datos (picks_datos), sus dos líneas de los últimos 10
        try:
            import picks_datos as PD
            for s_ in p["sel"][:3]:
                frases += PD.argumentos_sel(s_)
        except Exception as e:
            print("con_porque (datos):", e)
        for s_ in ([] if frases else p["sel"][:3]):
            fid, mercado, opcion = (str(s_).split("|") + ["", ""])[:3]
            ex = json.loads((EXTRA / f"{fid}.json").read_text(encoding="utf-8")) if (EXTRA / f"{fid}.json").exists() else {}
            pa = ex.get("partido") or {}
            if not pa:
                continue
            loc, vis = pa["teams"]["home"]["name"], pa["teams"]["away"]["name"]
            pk = {"partido_id": int(fid), "liga_id": pa["league"]["id"], "local": loc, "visitante": vis,
                  "mercado": mercado, "opcion": opcion, "texto": P.texto_pick(mercado, opcion, loc, vis)}
            for f in razones.razones(pk, hist, ex, maximo=2):
                frases.append(espanol(f))
            c = que_se_juegan.contexto(pa["league"]["id"], int(fid))
            if c:
                for lado in ("local", "visitante"):
                    if c[lado]["estado"] == "nada":
                        frases.append(espanol(f"{c[lado]['equipo']}: {c[lado]['texto']}, no se juega nada."))
                    elif c[lado]["estado"] == "se_juega":
                        g = next((x for x in c[lado]["texto"].split(" · ") if x.startswith("gana:")), "")
                        g = g.replace("gana:", "si gana, acaba").strip() if g else c[lado]["texto"]
                        m_ = re.search(r"entre (\d+)\.º y (\d+)\.º", g)
                        # 20/11 (escalera de Andorra: «puede acabar entre 1.º y 22.º» no dice nada): fuera si el
                        # margen es enorme o ya hay otra razón de ese equipo (p. ej. «está en descenso»)
                        if (m_ and int(m_.group(2)) - int(m_.group(1)) >= 8) or any(f.startswith(c[lado]["equipo"]) for f in frases):
                            continue
                        frases.append(espanol(f"{c[lado]['equipo']} se lo juega: {g}."))
    except Exception as e:
        print("porqué:", str(e)[:150])
    frases = list(dict.fromkeys(f for f in frases if f))[:3]
    if not frases:
        return texto
    return texto.rstrip() + "\n\n🧠 Por qué:\n" + "\n".join(f"👨‍💻 {f}" for f in frases)


def descancelar(p, control):
    """18/12: la escalera del Bayern se canceló a las 10:55, volvió a la cola y Marcos la aprobó a las 11:00, pero se
    quedó con «caducada: cancelado» y el bot la saltaba (ni esperaba al once). Si ya no está en control.cancelados y no
    salió, se le quita la marca para que vuelva a pasar por todo lo de siempre."""
    if p.get("caducada") == "cancelado" and p["id"] not in control.get("cancelados", []) \
            and not (p.get("enviado") or p.get("mensaje_id")):
        p.pop("caducada")
        return True
    return False


def estado_guardado(reg):
    """11/12: «fuera de las 5 grandes» no se queda pegado al id. El 09/12 se bloqueó bien un Almería–Albacete en el
    hueco 2026-12-11-pick-seguro; luego el bot metió ahí otro pick (Auxerre, Ligue 1) y heredó el bloqueo. Como esa
    comprobación es barata y se repite en cada vuelta, si el post no salió se vuelve a mirar con lo que lleva ahora."""
    reg = dict(reg)
    if (reg.get("caducada") == "fuera de las 5 grandes" or str(reg.get("caducada", "")).startswith("no pasa el listón")) \
            and not (reg.get("enviado") or reg.get("mensaje_id")):
        reg.pop("caducada")
    return reg


def main(objetivo=None):
    token = os.environ.get("TELEGRAM_TOKEN")
    canal = os.environ.get("TELEGRAM_CANAL")
    if not token or not canal:
        sys.exit("Faltan TELEGRAM_TOKEN o TELEGRAM_CANAL")
    ahora = datetime.now(MADRID)
    comprobar(token, canal, ahora)
    global PERMITIR_CANAL
    PERMITIR_CANAL = True   # aquí solo sale lo que pasa pausa_contenido (con pausa total: solo «permitidos_en_pausa»)
    cola = json.loads(COLA.read_text(encoding="utf-8")) if COLA.exists() else []
    auto = [p for ruta in AUTOS if ruta.exists() for p in json.loads(ruta.read_text(encoding="utf-8"))]
    enviados = json.loads(ENVIADOS.read_text(encoding="utf-8")) if ENVIADOS.exists() else {}
    for p in auto:  # el estado de los automáticos vive en enviados.json
        p.update(estado_guardado(enviados.get(p["id"], {})))
        p["_auto"] = True
    control = json.loads(CONTROL.read_text(encoding="utf-8")) if CONTROL.exists() else {}
    if control.get("pausa"):
        print("En pausa (desde el asistente): no se publica nada")
        return
    def guardar_estado():
        COLA.write_text(json.dumps(cola, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        for p in auto:
            estado = {k: p[k] for k in ("enviado", "mensaje_id", "caducada", "error", "foto_tg") if k in p}
            if p.get("doble_con") and p.get("mensaje_id"):   # 11/12: la doble publicada guarda sus dos patas (verdes)
                estado.update({k: p[k] for k in ("sel", "cuotas", "texto", "doble_con", "pedida") if k in p})
            if estado:
                enviados[p["id"]] = estado
        ENVIADOS.write_text(json.dumps(enviados, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    cambios = 0
    # correcciones de posts ya publicados: "editar_texto" en cola.json → se edita el mensaje del canal
    for p in cola:   # posts ya publicados que hay que quitar del canal: "borrar": true
        if not objetivo and p.get("borrar") and p.get("mensaje_id") and not p.get("borrado"):
            try:
                api(token, "deleteMessage", {"chat_id": canal, "message_id": p["mensaje_id"]})
                p["borrado"] = ahora.strftime("%Y-%m-%dT%H:%M")
                print(f"Borrado del canal: {p['id']}")
            except Exception as e:
                p["error_borrado"] = str(e)
            cambios += 1
    for p in cola:
        nuevo = p.get("editar_texto")
        if objetivo or not nuevo or not p.get("mensaje_id"):
            continue
        metodo, campo = ("editMessageCaption", "caption") if p.get("foto") or p.get("foto_tg") else ("editMessageText", "text")
        try:
            api(token, metodo, {"chat_id": canal, "message_id": p["mensaje_id"], campo: preparar_texto(nuevo)})
            p["texto"], p["editado"] = nuevo, ahora.strftime("%Y-%m-%dT%H:%M")
            p.pop("editar_texto")
            print(f"Editado en el canal: {p['id']}")
        except Exception as e:
            p["error_edicion"] = str(e)
            print(f"ERROR al editar {p['id']}: {e}")
        cambios += 1
    ids_cola = {p['id'] for p in cola}
    planes = {}   # 11/12: plan del día de la orden de picks (sistema_picks.plan_dia)
    for p in sorted(cola + [p for p in auto if p['id'] not in ids_cola], key=lambda x: x["fecha"]):
        if objetivo and (p['id'], 'telegram') != objetivo:
            continue
        if descancelar(p, control):
            cambios += 1
        if p.get("enviado") or p.get("mensaje_id") or p.get("caducada") or p.get("solo_redes") or p.get("borrar"):
            continue
        if p.get("solo_en") and "telegram" not in p["solo_en"]:   # 12/11: la combi de solo Threads salió en Telegram
            continue
        if ambiguo(p.get("error")):
            continue
        alt = plan_b(p, cola)
        if alt == "caduca":
            p["caducada"] = f"salió la opción 1 ({p['solo_si_no_sale']})"
            cambios += 1
            continue
        if alt == "espera":
            continue
        if not p.get("texto"):   # 16/12: un post sin texto (error al meterlo a mano) tumbaba TODO el bucle (KeyError)
            print(f"Sin texto, no sale: {p['id']}")
            continue
        if pausa_contenido(p, control):   # 16/12 (Marcos: «páralo todo y vamos a revisarlo»): solo Telegram
            continue
        try:   # 21/11 (Marcos): los días de las 5 grandes, en Telegram solo picks de ellas (nada de Eredivisie…)
            import grandes_ligas
            if grandes_ligas.fuera_de_grandes(p, p["fecha"][:10]) and not ok_de_marcos(p, control):
                p["caducada"] = "fuera de las 5 grandes"
                cambios += 1
                print(f"{p['id']}: no sale en Telegram (día de las 5 grandes y lleva otra liga)")
                continue
        except Exception as e:
            print("grandes_ligas:", e)
        # 13/12 (Marcos: «sube el resumen semanal después del diario… que no se vaya a subir algo acertado después»):
        # un post con «despues_de» espera a que esos posts hayan salido en Telegram
        if p.get("despues_de"):
            todos_ = {x["id"]: x for x in auto + cola}
            if not all((todos_.get(i) or {}).get("mensaje_id") for i in p["despues_de"]):
                continue
        if p["id"] in control.get("cancelados", []):
            p["caducada"] = "cancelado"
            cambios += 1
            continue
        try:   # 11/12 (Marcos, ORDEN_CLAUDE_SISTEMA_PICKS): los picks del bot pasan el listón; si no llegan al
            # mínimo del día (3 entre semana, 5 el finde), se completa con los mejores como «menor confianza»
            import sistema_picks as SP
            if SP.es_pick_auto(p) and p["fecha"][:10] >= "2026-12-12":
                dia_ = p["fecha"][:10]
                if dia_ not in planes:
                    del_dia = [x for x in cola + auto if str(x.get("fecha", ""))[:10] == dia_]
                    ya = [s for x in del_dia if x.get("mensaje_id") for s in x.get("sel") or []]
                    manuales = sum(1 for x in del_dia if "-pick-claude" in x.get("id", "") and not x.get("caducada")
                                   and x["id"] not in control.get("cancelados", []))
                    hechos = sum(1 for x in del_dia if SP.es_pick_auto(x) and x.get("mensaje_id"))
                    pend = [x for x in del_dia if SP.es_pick_auto(x) and not x.get("mensaje_id")
                            and x["id"] not in control.get("cancelados", [])]
                    planes[dia_] = SP.plan_dia(dia_, pend, ya, manuales + hechos)
                dec, mot = planes[dia_].get(p["id"], ("no", "sin plan"))
                if dec == "no":
                    p["caducada"] = f"no pasa el listón: {mot}"
                    cambios += 1
                    print(f"{p['id']}: no sale ({p['caducada']})")
                    continue
                if dec == "menor":
                    p["menor_confianza"] = True
                if dec == "doble":   # 11/12: dos buenos de menos de 1,40 juntos (Marcos)
                    otro = next((x for x in cola + auto if x["id"] == mot), None)
                    if otro and "doble_con" not in p:
                        p["texto"] = SP.texto_doble(p, otro)
                        p["sel"] = list(p.get("sel") or []) + list(otro.get("sel") or [])
                        p["cuotas"] = list(p.get("cuotas") or []) + list(otro.get("cuotas") or [])
                        p["pedida"] = True
                        p["doble_con"] = otro["id"]
        except Exception as e:
            print("sistema_picks:", e)
        cuando = datetime.fromisoformat(p["fecha"]).replace(tzinfo=MADRID)
        rel = (control.get("aprobados") or {}).get(p["id"])
        if rel and not p.get("requiere_ok"):   # 22/11: relanzar un post que caducó por retraso (el cron se saltó 3 h)
            cuando = max(cuando, datetime.fromisoformat(rel).replace(tzinfo=MADRID))
        if p.get("requiere_ok"):   # 09/11 (Marcos): los verdes solo salen cuando él le da a «✅ Publicar»
            ok = (control.get("aprobados") or {}).get(p["id"]) or ok_marcos_desde(p, ahora) or ok_automatico(p, ahora)
            if not ok:
                continue
            cuando = datetime.fromisoformat(ok).replace(tzinfo=MADRID)
        d_ = dia_del_pick(p) if es_pick(p) else None
        if d_ and d_ > cuando.strftime("%Y-%m-%d"):   # 23/11: de otro día → cuenta desde las 21:00 de la víspera
            vispera = datetime.fromisoformat(d_ + "T" + HORA_MANANA).replace(tzinfo=MADRID) - timedelta(days=1)
            cuando = max(cuando, vispera)
        # 06/12 (Marcos): los picks de jugador (remates, faltas…) esperan a la alineación y solo salen si es titular
        try:
            import alineacion_tg
            al = alineacion_tg.estado(p, ahora) if cuando <= ahora else None
        except Exception as e:
            # 06/12: el Merino salió sin mirar la alineación porque aquí falló (API sin clave) y se dejaba pasar.
            # Ahora, si es pick de jugador y no se puede mirar, NO sale (espera; a la hora del partido, caduca)
            print("alineacion_tg:", e)
            try:
                import alineacion_tg as _A
                al = ("espera", None) if _A.es_de_jugador(p) else None
            except Exception:
                al = ("espera", None)
        if al and al[0] == "espera":
            continue
        if al and al[0] == "no":
            p["caducada"] = al[1]
            cambios += 1
            print(f"{p['id']}: no sale ({al[1]})")
            try:   # 06/12 (Marcos: «y si no sale, que salga otra cosa»)
                import reemplazo_tg
                if not any(x.get("solo_si_no_sale") == p["id"] for x in cola):   # 21/12: si tiene plan B, sale el B
                    reemplazo_tg.reemplazar(p, cola, ahora)
            except Exception as e:
                print("reemplazo_tg:", e)
            continue
        if al and al[0] == "sale":
            cuando = ahora   # ha esperado a la alineación: no cuenta como retraso
        if cuando > ahora:
            continue
        if espera_buenos_dias(p, ahora):
            continue
        if cuando.hour < HASTA_BUENOS[0] and cuando.date() == ahora.date() and cuando.hour >= DESDE_BUENOS[0]:
            try:   # esperó al buenos días: cuenta desde que salió
                bd = json.loads((RAIZ / "datos" / "marca_tg.json").read_text(encoding="utf-8")).get("buenos_dias_hora")
                cuando = max(cuando, datetime.fromisoformat(bd).replace(tzinfo=MADRID)) if bd else cuando
            except Exception:
                pass
        if ahora - cuando > MAX_RETRASO:
            p["caducada"] = True
            cambios += 1
            print(f"Caducada (no se publica): {p['id']}")
            continue
        from bot import partido_caido
        from bot import cuota_baja
        from bot import mercado_prohibido
        from comprobar_post import bloquea   # 12/11: TODAS las reglas en un sitio (comprobar_post.py)
        from comprobar_post import resumen_incompleto
        ri = resumen_incompleto(p, control.get("textos", {}).get(p["id"]))
        if ri:   # 14/12: el resumen espera (no caduca) hasta que todo esté resuelto y la cuenta cuadre
            print(f"Resumen en espera {p['id']}: {ri}")
            continue
        motivo = combi_no_pedida(p) or partido_caido(p) or cuota_baja(p, control.get("textos", {}).get(p["id"])) \
            or mercado_prohibido(p) or bloquea(p, control.get("textos", {}).get(p["id"]), red="telegram")
        if motivo and solo_cuota_fuera(motivo, p):   # 20/12: la cuota se mueve; espera (no se tira) por si vuelve
            print(f"Cuota fuera de rango, espera {p['id']}: {motivo}")
            continue
        if motivo:   # 07/11: combi con un partido aplazado o ya jugado: no se publica (12/11: ni con cuota < 1,35)
            p["caducada"] = motivo
            cambios += 1
            print(f"No se publica {p['id']}: {motivo}")
            continue
        if p.get("tarjeta") and not (RAIZ / "publicaciones" / "media" / f"{p['id']}.tarjeta.jpg").exists():
            print(f"Esperando la foto del partido: {p['id']}")   # 28/10 (Marcos): combi de partido SIEMPRE con foto
            continue
        if es_pick(p):   # 16/12 (segunda orden): la revisión común para bot, Claude y tipsters (filtros.revisar)
            import filtros
            dia_ = ahora.strftime("%Y-%m-%d")
            bor_ = borrados_tg()
            publicados_ = [q for q in cola + auto if q is not p and q.get("mensaje_id")
                           and str(q.get("enviado", ""))[:10] == dia_ and q["id"] not in bor_]
            publicados_ = [dict(q, _de="cola") if any(q is c for c in cola) else q for q in publicados_]
            manuales_ = [dict(q, _de="cola") for q in cola if filtros.es_manual(dict(q, _de="cola"))
                         and q["id"] not in control.get("cancelados", []) and q["id"] not in bor_ and not q.get("caducada")]
            aprobado_ = bool((control.get("aprobados") or {}).get(p["id"])) or bool(ok_automatico(p, ahora))
            de_ = "cola" if any(p is c for c in cola) else "auto"
            res_, mot_ = filtros.revisar(dict(p, _de=de_, ok_marcos=p.get("ok_marcos") or aprobado_), publicados_, manuales_, ahora)
            if res_ == "espera":
                print(f"{p['id']}: espera ({mot_})")
                continue
            if res_ == "no":
                p["caducada"] = mot_
                cambios += 1
                print(f"No se publica {p['id']}: {mot_}")
                continue
            if res_ == "requiere_ok":
                p["requiere_ok"], p["aviso"] = True, f"🧐 No pasa nuestro filtro ({mot_}). Solo sale si le das a Publicar."
                cambios += 1
                print(f"{p['id']}: espera tu OK ({mot_})")
                continue
        if es_pick(p):   # 23/11 (Marcos: «no puede haber el mismo día "Marsella marca 2" y "gana el Marsella"»)
            # 24/11 (Marcos: «ajústalo»): solo se frenan dos de goles/resultado del mismo partido, o un 3.º pick del partido.
            # Antes se frenaba cualquier 2.º pick y se perdieron Dortmund remates (12) y ambos marcan Madrid–PSV (5-1).
            dia_ = ahora.strftime("%Y-%m-%d")
            hoy_q = [q for q in cola + auto if q is not p and es_pick(q) and q.get("mensaje_id")
                     and str(q.get("enviado", ""))[:10] == dia_ and q["id"] not in borrados_tg()]
            otro = choque_partido(p, hoy_q)
            if otro:
                p["caducada"] = f"mismo partido que {otro}"
                cambios += 1
                print(f"{p['id']}: no sale, ya ha salido hoy un pick de ese partido ({otro})")
                continue
        if espera_a_la_noche(p, ahora):
            print(f"{p['id']}: es de otro día, espera a las {HORA_MANANA}")
            continue
        texto = preparar_texto(con_porque(p, control.get("textos", {}).get(p["id"], p["texto"])))
        if p.get("menor_confianza"):   # 11/12: relleno hasta el mínimo del día, marcado
            import sistema_picks as SP
            texto = SP.con_etiqueta(texto)
        if es_pick(p):   # 23/11: «empezamos el día» / «otro pick» según haya salido ya alguno hoy
            hoy_ = ahora.strftime("%Y-%m-%d")
            primero = not any(es_pick(q) and q.get("mensaje_id") and str(q.get("enviado", ""))[:10] == hoy_
                              for q in cola + auto if q is not p)
            texto = primera_frase(p, texto, primero)
        foto = p.get("foto") or foto_de_marca(p, texto)
        # 27/10 (Marcos): las combis de un partido también van con su foto (escudos y hora) en Telegram
        tarjeta = RAIZ / "publicaciones" / "media" / f"{p['id']}.tarjeta.jpg"
        if not foto and p.get("tarjeta") and tarjeta.exists() and len(texto) <= LIMITE_PIE_FOTO:
            foto = str(tarjeta.relative_to(RAIZ))
            p["foto_tg"] = foto
        if not foto and not p.get("sin_tarjeta"):   # 15/11 sin_tarjeta = solo texto con el porqué entero. 13/11 (Marcos: «más fotos, no tanto texto»): tarjeta con banderas/escudos y texto corto
            import tarjeta_tg
            t = tarjeta_tg.hacer(p, texto, cola + auto)
            corto = texto if p.get("origen") == "tipster" else tarjeta_tg.texto_corto(texto)   # 15/11 (Marcos): las copias llevan el porqué
            if t and len(corto) <= LIMITE_PIE_FOTO:
                foto, texto = t, corto
                p["foto_tg"] = foto
        # 16/11 (Marcos: «arregla»): una copia sin «sel» no se sigue sola (verde/rojo ni resumen): aviso para ponérsela
        if p.get("origen") == "tipster" and not p.get("sel") and not p.get("aviso_sin_sel"):
            p["aviso_sin_sel"] = True
            try:
                import alineaciones_posts
                alineaciones_posts.dm(f"🔎 {p['id']} sale sin mercado reconocido: no contará en verdes ni en el resumen hasta que Claude le ponga la «sel».")
            except Exception as e:
                print(f"Aviso sin sel: {e}")
        # 16/11 (Marcos: «programalo todo bien»): un pick o una copia NUNCA sale sin su foto de banderas/escudos
        if not foto and not p.get("sin_tarjeta") and (re.search(r"-(pick|combi)-|-combi$", p.get("id", "")) or p.get("origen") == "tipster"):   # 18/11: las combis tampoco
            print(f"Sin foto, no sale: {p['id']}")
            if not p.get("aviso_sin_foto"):
                p["aviso_sin_foto"] = True
                try:
                    import alineaciones_posts
                    alineaciones_posts.dm(f"⏸️ {p['id']} no sale: no se pudo hacer su foto con banderas/escudos. Lo mira Claude.")
                except Exception as e:
                    print(f"Aviso sin foto: {e}")
            continue
        try:
            if foto:
                if len(texto) > LIMITE_PIE_FOTO:
                    raise RuntimeError(f"pie de foto de {len(texto)} caracteres (máx {LIMITE_PIE_FOTO})")
                r = api(token, "sendPhoto", {"chat_id": canal, "caption": texto}, archivo=RAIZ / foto)
            else:
                if len(texto) > LIMITE_TEXTO:
                    raise RuntimeError(f"texto de {len(texto)} caracteres (máx {LIMITE_TEXTO})")
                r = api(token, "sendMessage", {"chat_id": canal, "text": texto,
                                                "link_preview_options": {"is_disabled": True}})
        except Exception as e:
            p["error"] = str(e)
            cambios += 1
            print(f"ERROR en {p['id']}: {e}")
            guardar_estado()
            continue
        p["enviado"] = ahora.strftime("%Y-%m-%dT%H:%M")
        p["mensaje_id"] = r["result"]["message_id"]
        p.pop("error", None)
        if p.get("fijar"):   # 18/12 (Marcos: «como fijado»): el «📌 EMPIEZA AQUÍ» se fija en el canal al salir
            try:
                api(token, "pinChatMessage", {"chat_id": canal, "message_id": p["mensaje_id"], "disable_notification": True})
                p["fijado"] = True
            except Exception as e:
                print(f"No se pudo fijar {p['id']}: {e}")
        try:   # 11/12: calibración (cada pick de Telegram con su % estimado)
            import sistema_picks as SP
            if any(k in p["id"] for k in SP.AUTO_TG + ("-pick-claude", "-escalera")):
                SP.apuntar(p, ahora)
        except Exception as e:
            print("calibración:", e)
        animacion_verde(token, canal, p, texto)
        cambios += 1
        print(f"Publicada: {p['id']}")
        guardar_estado()
        time.sleep(2)
    if cambios:
        guardar_estado()
    print(f"Hecho. Cambios: {cambios}")


if __name__ == "__main__":
    main()
