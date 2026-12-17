"""
El Publicador en redes · Threads, Instagram y Facebook directos (sin Metricool).

Se ejecuta en el mismo bucle que publicar_telegram.py (cada minuto). Para cada post
de publicaciones/cola.json con "directo": true que ya ha llegado a su hora:
  - Threads: solo texto (máx. 500 caracteres).
  - Instagram: la imagen publicaciones/media/<id>.jpg y, REEL_TRAS minutos después, el
    reel <id>.mp4 (si existe).
  - Facebook: foto o texto, según "facebook": "foto" | "texto" (si no se dice, alterna).
El estado de cada red se guarda dentro del post: p["redes"] = {"threads": id, ...}.
Si una red falla, se apunta el error y se reintenta en la siguiente vuelta (hasta
MAX_RETRASO); las demás siguen. Las imágenes se sirven desde GitHub (repo público).

Claves (GitHub → Settings → Secrets): THREADS_TOKEN, INSTAGRAM_TOKEN, FACEBOOK_TOKEN
(token de página) y FACEBOOK_PAGINA. Si falta la de una red, esa red se salta.
"""

import json
import hashlib
import re
import os
import time
from datetime import datetime, timedelta
from pathlib import Path
from urllib.error import HTTPError
from incidencias import ambiguo
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

RAIZ = Path(__file__).resolve().parent
COLA = RAIZ / "publicaciones" / "cola.json"
AUTO = RAIZ / "publicaciones" / "auto.json"            # posts del bot (plantillas.py)
ESTADO_AUTO = RAIZ / "publicaciones" / "enviados_redes.json"   # su estado en redes
CONTROL = RAIZ / "publicaciones" / "control.json"
CAMPOS = ("redes", "errores_redes", "facebook_tipo")
MADRID = ZoneInfo("Europe/Madrid")
RAW = "https://raw.githubusercontent.com/marcooshz1234-sudo/bot-futbol/main/publicaciones/media/"
PIE = "🔞 +18 | Juego responsable"
MAX_RETRASO = timedelta(minutes=45)
REEL_TRAS = timedelta(minutes=10)
INSTAGRAM_SOLO_REEL = True
FACEBOOK_ACTIVO = False   # 26/10: pausado a petición del dueño; poner True para volver a publicar
INSTAGRAM_HISTORIAS = ("verde", "picks-manana", "datos-manana", "combi-partido", "combi-500")   # 26/10: estos también como historia
MAX_THREADS_DIA = 999     # 07/12 (Marcos: «en Threads, contenido a punta pala como antes»): sin tope otra vez
PRIORITARIOS = ("verde", "balance", "picks-manana", "datos-manana", "combi-loca", "combi-doble", "combi-partido",
                "datos-rachas", "datos-finde")   # salen aunque se llegue al tope (los de fútbol sin apuesta, para que sean ~30 %)
LIMITE_THREADS = 500
CORTO = ((r" hace más de ", " +"), (r" ve más de ", " +"), (r" comete (\d+)\+ faltas", r" \1+ faltas"),
         (r": (\d+)\+ tiros a puerta", r" \1+ a puerta"), (r": (\d+)\+ tiros", r" \1+ tiros"), (r"Borussia ", ""))
BANDERA = re.compile("(?:[\U0001F1E6-\U0001F1FF]{2}|\U0001F3F4[\U000E0020-\U000E007F]+) ?")
TEMA_THREADS = None   # 26/10: con etiqueta de apuestas los posts se veían 3-10 veces menos; sin etiqueta

THREADS = "https://graph.threads.net/v1.0"
INSTAGRAM = "https://graph.instagram.com/v21.0"
FACEBOOK = "https://graph.facebook.com/v21.0"


def llamar(metodo, url, params):
    datos = urlencode(params).encode()
    req = Request(url if metodo == "POST" else f"{url}?{datos.decode()}",
                  data=datos if metodo == "POST" else None, method=metodo)
    try:
        with urlopen(req, timeout=90) as r:
            return json.load(r)
    except HTTPError as e:
        cuerpo = e.read().decode(errors="replace")
        try:
            msg = json.loads(cuerpo).get("error", {}).get("message", cuerpo)
        except ValueError:
            msg = cuerpo
        raise RuntimeError(f"{e.code}: {msg[:300]}") from None


def texto_final(p):
    t = p["texto"].replace("jugarbien.es", "")
    from nombres import espanol   # 15/11: países en español y sin «el» delante
    return espanol(re.sub(r"\n*🔞 \+18 \| Jueg[ao] (?:con )?responsab\w*", "", t).rstrip())   # 27/10: sin +18


_PAGINA = {}


def pagina_facebook(token_usuario, pagina=None):
    """Con el token de usuario (larga duración) saca la página y su token de página.
    Si no se dice qué página, coge la primera que administra (Combilocas)."""
    if "id" not in _PAGINA:
        cuentas = llamar("GET", f"{FACEBOOK}/me/accounts", {"fields": "id,name,access_token", "access_token": token_usuario})
        lista = cuentas.get("data", [])
        if pagina:
            lista = [c for c in lista if c["id"] == str(pagina)] or lista
        if not lista:
            raise RuntimeError("el token no administra ninguna página de Facebook")
        _PAGINA.update(id=lista[0]["id"], nombre=lista[0]["name"], token=lista[0]["access_token"])
    return _PAGINA["id"], _PAGINA["token"]


def url_archivo(ruta):
    """URL pública de un archivo de publicaciones/media por su ruta (o None si no existe)."""
    f = RAIZ / ruta
    if not f.exists() or not str(ruta).startswith("publicaciones/media/"):
        return None
    return f"{RAW}{f.name}?v={int(f.stat().st_mtime)}"


def url_media(p, ext):
    f = RAIZ / "publicaciones" / "media" / f"{p['id']}.{ext}"
    if not f.exists() and ext == "jpg" and str(p.get("foto") or "").startswith("publicaciones/media/") \
            and str(p["foto"]).endswith(".jpg") and (RAIZ / p["foto"]).exists():
        # 13/12: los posts a mano llevan «foto» con otro nombre (el semanal no salió en Instagram: «falta la imagen»)
        f = RAIZ / p["foto"]
        return f"{RAW}{f.name}?v={int(f.stat().st_mtime)}"
    if not f.exists():
        return None
    if p.get("_texto_cambiado"):
        huella = RAIZ / "publicaciones" / "media" / f"{p['id']}.huella"
        from marca import DISENO   # 11/11: la misma huella que imagenes.huella (si no, nunca coincidía)
        esperada = hashlib.sha1((p["texto"] + str(p.get("foto")) + DISENO).encode()).hexdigest()[:12]
        if not huella.exists() or huella.read_text().strip() != esperada:
            return None  # La imagen anterior no debe contradecir el texto corregido.
    return f"{RAW}{p['id']}.{ext}?v={int(f.stat().st_mtime)}"   # cambia si se regenera


# ------------------------------------------------------------------ cada red

CUOTON = 5.0   # 17/11 (Marcos: «en Threads, si no es una combi mínimo x5 no se sube»; antes 10)


def pick_suelto(p):
    """16/11 (Marcos: «en Instagram y Threads no quiero un pick solo con explicación: sobre todo combinadas, texto,
    muchas cosas, fotos con muchos escudos»): un post de una sola pata (pick suelto, copia de tipster) es solo Telegram."""
    pid = p.get("id", "")
    if re.search(r"ganadores|lista|loca-th|escalera|verde|rojo|balance|resumen", pid) or p.get("tarjeta"):
        return False
    if "-boleto-" in pid:   # 09/12: los boletos de Marcos van a Threads con su captura aunque sean de una pata (16/11)
        return False
    if not p.get("sel") and (p.get("origen") == "tipster" or "-tip-" in pid):
        # 16/11: copia de un canal sin sel (Crear apuesta de un partido): salió en Threads e Instagram
        try:
            import tarjeta_tg
            return len(tarjeta_tg.patas(p.get("texto") or "")) == 1
        except Exception:
            return False
    return len(set(p.get("sel") or [])) == 1


def resultado_sin_cuoton(p):
    """16/11 (Marcos: «en Threads no quiero ni que subas cuánto hemos acertado durante el día… solo si aciertas un
    cuotón bueno, mínimo 10: "señores, acertamos tal"»): verdes, rojos, balances y resúmenes NO salen en Threads ni en
    Instagram (ni como comentario), salvo un verde de cuota CUOTON o más (17/11: x5). Threads e Instagram son las combis locas."""
    pid = p.get("id", "")
    if p.get("de_telegram"):   # 17/12 (Marcos): el verde de Telegram SÍ va a Threads, con su foto y el enlace
        return False
    es_resultado = bool(p.get("resultado") or p.get("verde_de")) or bool(
        re.search(r"-(verde|rojo|balance|resumen|resultado)(-|$)", pid))
    if not es_resultado:
        return False
    # 04/12 (Marcos: «sí a todo»): el «9 de 13» de la semana fue el 2.º post más visto (25.400). El resumen del día va
    # también a Threads cuando es bueno: 3 o más en verde y al menos el 60 %
    m = re.search(r"(\d+) de (\d+)", p.get("texto") or "", re.I)   # 07/12: «6 DE 7» en mayúsculas no salía
    if re.search(r"-(balance|resumen)(-|$)", pid) and m and int(m.group(1)) >= 3 and int(m.group(1)) >= 0.6 * int(m.group(2)):
        return False
    if (p.get("resultado") == "verde" or "verde" in pid) and "rojo" not in pid:
        cs = [float(c.replace(",", ".")) for c in re.findall(r"(?:@|\bx)\s*(\d+(?:[.,]\d+)?)", p.get("texto") or "")]
        if cs and max(cs) >= CUOTON:
            return False
    return True


def verde_en_su_hilo(p):
    """18/11 (Marcos: «cuando aciertes una de threads lo vas a poner en el comentario de la misma publicación»):
    un verde (no rojo ni balance) de un post que salió en Threads va como comentario de ese post, sea cual sea la cuota."""
    pid = p.get("id", "")
    if not p.get("verde_de") or p.get("rojo_de") or re.search(r"-(rojo|balance|resumen)(-|$)", pid):
        return False
    return bool(hilo_original(p))


def foto_threads(p):
    """12/11 (Marcos: «pick del día y ganadores»): la única foto que lleva un post en Threads (o None)."""
    if p.get("sin_foto"):   # 16/11 (Marcos: «súbela sin foto, si son tantas cosas no hace falta»)
        return None
    if p.get("ganadores_img") or "-ganadores" in p["id"]:
        return url_media(p, "tarjeta.jpg")
    if re.search(r"-pick-seguro$", p["id"]):
        return url_media(p, "jpg")
    if p.get("foto_en_threads") and p.get("foto"):   # 14/11 (Marcos): la foto de los dos escudos también en Threads
        return url_archivo(p["foto"])   # 15/11: por su ruta (la de «…-1446-e» se llama «…-1446.escudos.jpg» y salía sin foto)
    if "-boleto-" in p["id"] and p.get("foto"):   # 14/11 (Marcos): el boleto sin su captura no se entiende (el texto no lleva las patas)
        # 16/11: la captura por su ruta (la de «de 1€ a 176€» salió sin foto: se buscaba «<id>.tarjeta.jpg»)
        if isinstance(p["foto"], str) and p["foto"].startswith("publicaciones/media/") and (RAIZ / p["foto"]).exists():
            return url_archivo(p["foto"])
        return url_media(p, "tarjeta.jpg")
    # 15/11 (Marcos: «solo a texto cuando son muchas cosas»): lo demás también con foto, salvo las listas largas
    if muchas_cosas(p.get("texto_threads") or p.get("texto") or ""):
        return None
    if p.get("tarjeta"):   # combis de un partido: la de los dos escudos
        return url_media(p, "tarjeta.jpg") or url_media(p, "jpg")
    if isinstance(p.get("foto"), str) and p["foto"].startswith("publicaciones/media/"):
        return url_archivo(p["foto"])
    return url_media(p, "jpg")   # la de Instagram


ITEM = re.compile(r"^\s*(?:🍀|✅|❌|⏳|\d+[.)]|[\U0001F1E6-\U0001F1FF]{2}|🏴)", re.M)


def muchas_cosas(texto, maximo=4):
    """Más de 4 patas/picks/filas en el post → en Threads va solo el texto (la foto no se lee)."""
    return len(ITEM.findall(texto)) > maximo


def threads(p, token):
    t = texto_final(dict(p, texto=p.get("texto_threads") or p["texto"]))   # 28/10: versión corta si la hay
    from estilo_threads import estilo
    t = estilo(t, p.get("id", ""))   # 12/11 (Marcos): más 🔥, más ✅ y los 10 €, como los posts que más vistas tenían
    if len(t) > LIMITE_THREADS:   # sin la frase del dato si no cabe
        t = "\n".join(l for l in t.split("\n") if not l.startswith("📊")).replace("\n\n\n", "\n\n")
    if len(t) > LIMITE_THREADS:   # 31/10 (de 1€ a 500€, 689): sin las banderas de las patas (🏴󠁧󠁢󠁥󠁮󠁧󠁿 ocupa 7)
        t = "\n".join(BANDERA.sub("", l) if l.startswith("✅") else l for l in t.split("\n"))
    if len(t) > LIMITE_THREADS:   # frases más cortas en las patas
        for a, b in CORTO:
            t = re.sub(a, b, t)
    if len(t) > LIMITE_THREADS:   # y si aún no cabe, sin la última línea de cierre
        lineas = t.rstrip().split("\n")
        if len(lineas) > 3 and not lineas[-1].startswith("✅"):
            t = "\n".join(lineas[:-1]).rstrip()
    if len(t) > LIMITE_THREADS:
        raise RuntimeError(f"{len(t)} caracteres (máx. {LIMITE_THREADS})")
    datos = {"media_type": "TEXT", "text": t, "access_token": token}
    # 12/11 (Marcos: «no pongas tanta foto en Threads» → «pick del día y ganadores»): en Threads solo llevan foto
    # el pick del día (el de las 10:30) y los GANADORES; lo demás (picks, copias, combis de partido…), solo texto
    foto = foto_threads(p)
    if (p.get("resultado") or p.get("verde_de") or re.search(r"-(verde|rojo)-auto-", p["id"])) and not p.get("foto_en_threads"):
        foto = None   # 10/11 (Marcos): los verdes y rojos en Threads, solo el texto
    if foto:
        datos = {"media_type": "IMAGE", "image_url": foto, "text": t, "access_token": token}
    origen = hilo_original(p)
    if origen:   # 12/11 (Marcos): el verde/rojo va como primer comentario del post de la combi, no como post nuevo
        datos["reply_to_id"] = origen
    if TEMA_THREADS and not origen:
        datos["topic_tag"] = TEMA_THREADS   # el tema que sale al lado del nombre: combilocas › Apuestas deportivas
    try:
        c = llamar("POST", f"{THREADS}/me/threads", datos)
    except RuntimeError as e:
        if "topic" not in str(e).lower():
            raise
        datos.pop("topic_tag")   # si Threads rechaza el tema, se publica igual sin él
        c = llamar("POST", f"{THREADS}/me/threads", datos)
    time.sleep(25 if foto else 3)   # con imagen, Threads necesita unos segundos para procesarla
    return llamar("POST", f"{THREADS}/me/threads_publish", {"creation_id": c["id"], "access_token": token})["id"]


# 28/10 (Marcos): en los verdes y en el balance del día en positivo, primer comentario con el canal de Telegram
# (solo en Threads: en Instagram no hace falta, Marcos 28/10)
ENLACE_TELEGRAM = "https://t.me/tipscombilocas"
TEXTO_ENLACE = f"💚 ¿Quieres más combis así? Únete GRATIS a nuestro canal de Telegram 👇\n{ENLACE_TELEGRAM}"


TEXTO_ENLACE_COMBI = f"🍀 Todas las combis antes que nadie y GRATIS en nuestro canal de Telegram 👇\n{ENLACE_TELEGRAM}"
# 29/10 (Marcos): el enlace a Telegram en el primer comentario de más posts de Threads, no solo en los verdes
DESDE_ENLACE = "2026-10-29T18:00"
CON_ENLACE = ("combi-partido", "picks-manana", "combi-tres", "combi-loca", "escalera", "ganadores", "boleto")


# 12/11 (Marcos: «pon más el enlace de Telegram en Threads»): como sale en más posts, la frase cambia (no repetitiva)
ENLACES_COMBI = [TEXTO_ENLACE_COMBI,
                 f"📲 Lo que subimos aquí sale antes en Telegram, y es GRATIS 👇\n{ENLACE_TELEGRAM}",
                 f"🔔 Picks y combis cada día en nuestro Telegram (gratis) 👇\n{ENLACE_TELEGRAM}",
                 f"⚽ ¿Te unes? Canal de Telegram gratis con todo lo del día 👇\n{ENLACE_TELEGRAM}"]
ENLACES_VERDE = [TEXTO_ENLACE,
                 f"✅ Estas las damos antes en Telegram. Entra gratis 👇\n{ENLACE_TELEGRAM}",
                 f"💸 La próxima, cógela a tiempo: canal de Telegram gratis 👇\n{ENLACE_TELEGRAM}"]


def texto_enlace(p):
    import hashlib
    lista = ENLACES_VERDE if "verde" in p.get("id", "") or "balance" in p.get("id", "") else ENLACES_COMBI
    return lista[int(hashlib.sha1(p.get("id", "").encode()).hexdigest(), 16) % len(lista)]


# 02/11 (Marcos): «quiero que crezca primero en Threads»: el enlace en menos posts. Desde esta hora, solo en los verdes
# (como mucho 2 al día) y en la loca de las 16:00. Lo demás, sin comentario.
DESDE_MENOS = "2026-11-02T12:45"
VERDES_DIA = 2
# 12/11 (Marcos: «pon más el enlace de Telegram en Threads»): en todos los verdes y en los posts principales del día
DESDE_MAS = "2026-11-12T13:55"
CON_ENLACE_MAS = ("pick-seguro", "escalera", "combi-tres", "combi-multi", "combi-loca", "combi-partido", "pick-tip",
                  "combi-tip", "pick-th", "combi-nations")


def verdes_con_enlace(dia, sin=None):
    n = 0
    for f in (AUTO, COLA):
        try:
            lista = json.loads(f.read_text(encoding="utf-8")) if f.exists() else []
        except Exception:
            lista = []
        for x in lista or []:
            if "verde" in x.get("id", "") and x.get("fecha", "")[:10] == dia and x.get("id") != sin \
                    and (x.get("redes") or {}).get("threads_enlace"):
                n += 1
    return n


def lleva_enlace(p):
    """Verdes (combis, escalera, boletos), balance del día con más acertados que fallados y, desde el 29/10,
    las combis, listas y boletos. Desde el 02/11: solo verdes (2 al día) y la loca."""
    pid = p.get("id", "")
    if "enlace_telegram" in p:   # 16/11: las locas de Threads lo dicen ellas (1 de cada 4)
        return bool(p["enlace_telegram"])
    if p.get("fecha", "") >= DESDE_MAS:   # 12/11 (Marcos: «pon más el enlace de Telegram en Threads»)
        if "verde" in pid:
            return True
        if "balance" in pid:
            m = re.search(r"✅ (\d+) acertad[oa]s · ❌ (\d+) fallad[oa]s", p.get("texto", ""))
            return bool(m) and int(m.group(1)) > int(m.group(2))
        from panel_datos import ajustes
        return any(k in pid for k in CON_ENLACE_MAS) and bool(ajustes()["enlace_threads"])
    if p.get("fecha", "") >= DESDE_MENOS:
        if "verde" in pid:
            return verdes_con_enlace(p["fecha"][:10], pid) < VERDES_DIA
        if "combi-loca" in pid:
            from panel_datos import ajustes
            return bool(ajustes()["enlace_threads"])
        return False
    if "verde" in pid:
        return True
    if any(k in pid for k in CON_ENLACE) and p.get("fecha", "") >= DESDE_ENLACE:   # los ya publicados, no
        from panel_datos import ajustes
        return bool(ajustes()["enlace_threads"])   # 30/10: se puede apagar desde el panel
    if "balance" in pid:
        m = re.search(r"✅ (\d+) acertad[oa]s · ❌ (\d+) fallad[oa]s", p.get("texto", ""))
        return bool(m) and int(m.group(1)) > int(m.group(2))
    return False


def hilo_original(p):
    """12/11: id de Threads del post del que este es el verde/rojo (verde_de / rojo_de), si salió en Threads."""
    import json as _json
    # 16/11 (Marcos: «pon en los comentarios la foto» de los boletos que salieron sin captura): «comentario_de»
    orig = p.get("verde_de") or p.get("rojo_de") or p.get("comentario_de")
    if not orig:
        return None
    base = Path(__file__).parent / "publicaciones"
    try:
        cola = _json.loads((base / "cola.json").read_text(encoding="utf-8"))
        meta = _json.loads((base / "enviados_redes.json").read_text(encoding="utf-8"))
    except Exception:
        return None
    # 03/12: el partidazo Newcastle–United estaba en cola.json (sin el id de Threads) y en auto.json (con él): se miran
    # los dos, no solo el primero que aparece; si no, su verde no encontraba el hilo y no salía en Threads
    r1 = next((x.get("redes") for x in cola if x["id"] == orig), None) or {}
    r2 = (meta.get(orig) or {}).get("redes") or {}
    return id_publicado(r1.get("threads")) or id_publicado(r2.get("threads"))


def id_publicado(v):
    return v if v and str(v) not in ("ya-publicado", "confirmado") else None


def comentar_texto(p, token, texto):
    c = llamar("POST", f"{THREADS}/me/threads", {"media_type": "TEXT", "text": texto[:490],
                                                 "reply_to_id": id_publicado(p["redes"]["threads"]), "access_token": token})
    time.sleep(3)
    return llamar("POST", f"{THREADS}/me/threads_publish", {"creation_id": c["id"], "access_token": token})["id"]


def comentar_threads(p, token):
    c = llamar("POST", f"{THREADS}/me/threads", {"media_type": "TEXT", "text": texto_enlace(p),
                                                 "reply_to_id": id_publicado(p["redes"]["threads"]), "access_token": token})
    time.sleep(3)
    return llamar("POST", f"{THREADS}/me/threads_publish", {"creation_id": c["id"], "access_token": token})["id"]


def esperar_contenedor(base, cid, token, intentos=40):
    for _ in range(intentos):
        st = llamar("GET", f"{base}/{cid}", {"fields": "status_code,status", "access_token": token})
        if st.get("status_code") == "FINISHED":
            return
        if st.get("status_code") in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"contenedor {st.get('status_code')}: {st.get('status')}")
        time.sleep(6)
    raise RuntimeError("el vídeo no terminó de procesarse a tiempo")


def instagram(p, token, reel=False):
    url = url_media(p, "mp4" if reel else "jpg")   # la tarjeta es muy apaisada para Instagram: solo en Threads
    if not url:
        raise RuntimeError("falta la imagen/vídeo en publicaciones/media")
    # 04/11: el pie de foto de Instagram tampoco lleva dinero (norma de Marcos; la escalera sí)
    from imagenes import sin_dinero
    pie = texto_final(p) if "escalera" in p.get("id", "") else sin_dinero(texto_final(p))
    params = {"caption": pie, "access_token": token}
    params.update({"media_type": "REELS", "video_url": url, "share_to_feed": "true",
                   "thumb_offset": "500"}   # portada = el post entero (primer fotograma)
                  if reel else {"image_url": url})
    c = llamar("POST", f"{INSTAGRAM}/me/media", params)
    esperar_contenedor(INSTAGRAM, c["id"], token, 40 if reel else 10)
    return llamar("POST", f"{INSTAGRAM}/me/media_publish", {"creation_id": c["id"], "access_token": token})["id"]


def instagram_story(p, token):
    url = url_media(p, "story.jpg")
    if not url:
        raise RuntimeError("falta la imagen de la historia en publicaciones/media")
    c = llamar("POST", f"{INSTAGRAM}/me/media", {"media_type": "STORIES", "image_url": url, "access_token": token})
    esperar_contenedor(INSTAGRAM, c["id"], token, 10)
    return llamar("POST", f"{INSTAGRAM}/me/media_publish", {"creation_id": c["id"], "access_token": token})["id"]


def facebook(p, token_usuario, pagina, con_foto):
    pagina, token = pagina_facebook(token_usuario, pagina)
    if con_foto and url_media(p, "jpg"):
        r = llamar("POST", f"{FACEBOOK}/{pagina}/photos",
                   {"url": url_media(p, "jpg"), "caption": texto_final(p), "access_token": token})
        return r.get("post_id") or r["id"]
    return llamar("POST", f"{FACEBOOK}/{pagina}/feed", {"message": texto_final(p), "access_token": token})["id"]


def _titulo(t):
    """Huella para no publicar dos veces lo mismo. 28/10: las 2 primeras líneas (antes solo la 1ª): Bayern y
    Leverkusen empiezan igual («✅ COMBI LOCAS | DFB-POKAL») y el Leverkusen no salió en Threads ni Instagram."""
    import re as _re
    # 12/11: 3 primeras líneas CON texto: todos los verdes empiezan «PARA DENTRO SEÑORES ✅🤑» + línea en blanco y
    # el del Accrington hizo que los de la escalera y el Lyon se dieran por «ya publicados» sin salir
    lineas = [x for x in (t or "").strip().split("\n") if x.strip()][:3]
    return _re.sub(r"\W+", "", " ".join(lineas)).lower()[:120]


_RECIENTES = {}


def ya_esta(red, p, claves, pagina):
    """¿Hay ya en esa red una publicación con el mismo título en las últimas 3 horas? (evita dobles,
    también los que vienen de Metricool o de otra herramienta)."""
    from datetime import timezone
    if red not in _RECIENTES:
        if red == "threads":
            r = llamar("GET", f"{THREADS}/me/threads", {"fields": "text,timestamp", "limit": 15, "access_token": claves["threads"]})
            _RECIENTES[red] = [(x.get("timestamp"), x.get("text")) for x in r.get("data", [])]
        elif red == "instagram":
            r = llamar("GET", f"{INSTAGRAM}/me/media", {"fields": "caption,timestamp,media_type", "limit": 15, "access_token": claves["instagram"]})
            _RECIENTES[red] = [(x.get("timestamp"), x.get("caption")) for x in r.get("data", [])]
        else:
            pag, tok = pagina_facebook(claves["facebook"], pagina)
            r = llamar("GET", f"{FACEBOOK}/{pag}/posts", {"fields": "message,created_time", "limit": 15, "access_token": tok})
            _RECIENTES[red] = [(x.get("created_time"), x.get("message")) for x in r.get("data", [])]
    limite = datetime.now(timezone.utc) - timedelta(hours=3)
    mio = _titulo(p["texto"])
    if red == "threads":   # 12/11: en Threads el texto sale con estilo_threads (cabecera en mayúsculas, ✅…)
        from estilo_threads import estilo
        mio = _titulo(estilo(texto_final(p), p.get("id", "")))
    for ts, texto in _RECIENTES[red]:
        try:
            t = datetime.fromisoformat((ts or "").replace("+0000", "+00:00"))
        except ValueError:
            continue
        if t >= limite and mio and _titulo(texto) == mio:
            return True
    return False


# ------------------------------------------------------------------ bucle

RESPUESTAS = RAIZ / "publicaciones" / "respuestas_threads.json"


def responder_threads(token):
    """29/10 (Marcos): respuestas a comentarios de seguidores en Threads, puestas por el bot.
    publicaciones/respuestas_threads.json: [{"post": id del post, "usuario": "walter", "texto": "…"}].
    Busca el comentario de ese usuario en el post y le responde; apunta el resultado en la misma entrada."""
    lista = json.loads(RESPUESTAS.read_text(encoding="utf-8")) if RESPUESTAS.exists() else []
    cambios = False
    for r in lista:
        if r.get("hecho") or r.get("intentos", 0) >= 3:
            continue
        r["intentos"] = r.get("intentos", 0) + 1
        cambios = True
        try:
            dest = r.get("comentario")
            if not dest:
                rep = llamar("GET", f"{THREADS}/{r['post']}/replies", {"fields": "id,username,text", "access_token": token})
                dest = next((x["id"] for x in rep.get("data", []) if x.get("username", "").lower() == r["usuario"].lower()), None)
            if not dest:
                r["error"] = "no encuentro su comentario"
                continue
            c = llamar("POST", f"{THREADS}/me/threads", {"media_type": "TEXT", "text": r["texto"], "reply_to_id": dest,
                                                         "access_token": token})
            time.sleep(3)
            r["hecho"] = llamar("POST", f"{THREADS}/me/threads_publish", {"creation_id": c["id"], "access_token": token})["id"]
            r.pop("error", None)
            print(f"Threads: respondido a {r['usuario']}")
        except Exception as e:
            r["error"] = str(e)[:200]
            print("Threads: no se pudo responder a", r.get("usuario"), r["error"])
    if cambios:
        RESPUESTAS.write_text(json.dumps(lista, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


COMENTARIOS = RAIZ / "datos" / "comentarios_threads.json"
CADA_COMENTARIOS = timedelta(minutes=15)
SUGERENCIAS = [   # 30/10 (Marcos): respuestas cortas, en plan chaval, sin tildes
    # 09/11 (Marcos): a una persona se le habla a ella («tio», «crack»), nada de «familia»; y con lo que ha pasado de
    # verdad en ESE post (ver sugerir)
    (("roja", "rojo", "perd", "fall", "falt", "casi", "por poco", "joder", "pena", "palo", "mierda", "que mal"),
     ["Si tio, esta no entro 😩 Mañana la sacamos 💪", "Nos dolio a todos crack 💔 A por la siguiente"]),
    (("?", "recomiend", "meto", "meterias", "sale ", "crees", "que opinas", "vale la pena", "entro", "stake"),
     ["Yo voy con ella tio 🍀", "Stake pequeño y a disfrutar crack 🧠", "Esa yo no la tocaria 🙅‍♂️"]),
    (("verde", "gan", "dentro", "crack", "maquina", "gracias", "grande", "bien", "toma", "cobr", "vamos"),
     ["Para dentro tio 🤑", "A por la siguiente crack 💚", "Asi se hace 🔥"]),
]
GENERICAS = ["Vamos tio 💪", "Gracias crack 💚", "🔥🔥"]


def sugerir(texto, post=None):
    """Respuestas sugeridas a un comentario. post: el nuestro (id, estado, picks con marcador) para hablar de lo que
    ha pasado de verdad: «Si tio, el Sabadell se quedo en 0-0 😩 Mañana empezamos otra escalera desde 20€ 💪»."""
    t = (texto or "").lower()
    estado = (post or {}).get("estado")
    picks = (post or {}).get("picks") or []
    fallo = next((x for x in picks if x.get("estado") == "rojo"), None)
    marcador, quien = "", ""
    if fallo and isinstance(fallo.get("marcador"), list) and len(fallo["marcador"]) == 2:
        marcador = f"{fallo['marcador'][0]}-{fallo['marcador'][1]}"
        m = re.match(r"Gana (?:el |la |los )?(.+)$", fallo.get("texto", ""))
        quien = m.group(1) if m else ""
    escalera = "escalera" in (post or {}).get("id", "")
    for claves, frases in SUGERENCIAS:
        if not any(k in t for k in claves):
            continue
        if claves is SUGERENCIAS[0][0] and estado == "rojo":
            base = (f"Si tio, el {quien} no paso del {marcador} 😩" if quien and marcador else
                    f"Si tio, acabo {marcador} y no entro 😩" if marcador else "Si tio, esta no entro 😩")
            return [base + (" Mañana empezamos otra escalera desde 20€ 💪" if escalera else " Mañana la sacamos 💪"),
                    "Nos dolio a todos crack 💔 A por la siguiente"]
        if claves is SUGERENCIAS[0][0] and estado == "verde":
            return ["Esta entro tio, mira bien 😅✅", "Verde crack, para dentro 🤑"]
        if claves is SUGERENCIAS[2][0] and estado == "rojo":
            return ["Esta no entro tio 😩 Mañana la sacamos", "A por la siguiente crack 💪"]
        return frases
    return GENERICAS


def leer_comentarios(token, posts, ahora):
    """30/10: comentarios nuevos de los posts de Threads de las últimas 48 h, para contestarlos desde el panel.
    No se guardan los nuestros ni los ya contestados. Cada 10 minutos como mucho."""
    lista = json.loads(COMENTARIOS.read_text(encoding="utf-8")) if COMENTARIOS.exists() else []
    marca = COMENTARIOS.with_suffix(".visto")
    try:   # 09/11: el 03/11 se quedó con marcas de conflicto de git y desde entonces no se leía ningún comentario
        visto = datetime.fromisoformat(marca.read_text().strip()) if marca.exists() else None
    except ValueError:
        visto = None
    if visto and ahora - visto < CADA_COMENTARIOS:
        return
    marca.write_text(ahora.isoformat())
    ya = {c["id"] for c in lista}
    try:   # 09/11: cómo acabó cada post (para responder con lo que pasó de verdad)
        estados = {x["id"]: x for x in (json.loads((RAIZ / "docs" / "datos.json").read_text(encoding="utf-8"))
                                        .get("publicados_hoy") or [])}
    except Exception:
        estados = {}
    desde = (ahora - timedelta(hours=48)).strftime("%Y-%m-%dT%H:%M")
    nuevos = 0
    for p in posts:
        tid = id_publicado((p.get("redes") or {}).get("threads"))
        if not tid or p["fecha"] < desde:
            continue
        try:
            r = llamar("GET", f"{THREADS}/{tid}/replies", {"fields": "id,username,text,timestamp", "access_token": token})
        except Exception as e:
            print("comentarios:", str(e)[:120])
            continue
        l = [x for x in (p.get("texto") or "").strip().splitlines() if x.strip()]
        post = (l[1] if l and "COMBI LOCAS" in l[0].upper() and len(l) > 1 else (l[0] if l else p["id"]))[:60]
        for x in r.get("data", []):
            if x["id"] in ya or (x.get("username") or "").lower() == "combilocas" or not x.get("text"):
                continue
            lista.append({"id": x["id"], "post_id": tid, "post": post, "usuario": x.get("username"), "texto": x["text"][:400],
                          "fecha": (x.get("timestamp") or "")[:16], "sugerencias": sugerir(x["text"], estados.get(p["id"]))})
            nuevos += 1
    COMENTARIOS.write_text(json.dumps(lista[-300:], ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    if nuevos:
        print(f"Threads: {nuevos} comentarios nuevos")


def main(objetivo=None):
    control = json.loads(CONTROL.read_text(encoding="utf-8")) if CONTROL.exists() else {}
    if control.get("pausa"):
        print("Redes: publicaciones en pausa desde el asistente")
        return
    claves = {"threads": os.environ.get("THREADS_TOKEN"), "instagram": os.environ.get("INSTAGRAM_TOKEN"),
              "facebook": os.environ.get("FACEBOOK_TOKEN")}
    pagina = os.environ.get("FACEBOOK_PAGINA")
    if not any(claves.values()):
        print("Redes: sin claves de Meta todavía (se publica solo en Telegram)")
        return
    if claves["threads"] and not objetivo and os.environ.get("GITHUB_ACTIONS") == "true":   # no en las pruebas
        try:
            responder_threads(claves["threads"])
        except Exception as e:
            print("respuestas Threads:", str(e)[:150])
    cola = json.loads(COLA.read_text(encoding="utf-8"))
    auto = json.loads(AUTO.read_text(encoding="utf-8")) if AUTO.exists() else []
    est_auto = json.loads(ESTADO_AUTO.read_text(encoding="utf-8")) if ESTADO_AUTO.exists() else {}
    for p in auto:
        p.update(est_auto.get(p["id"], {}))
    ids_cola = {p["id"] for p in cola}
    cola_total = cola + [p for p in auto if p["id"] not in ids_cola]
    if claves["threads"] and not objetivo and os.environ.get("GITHUB_ACTIONS") == "true":   # 30/10: para el panel
        try:
            leer_comentarios(claves["threads"], cola_total, datetime.now(MADRID))
        except Exception as e:
            print("comentarios Threads:", str(e)[:150])
    ahora = datetime.now(MADRID)
    ultimo_fb = next((p.get("facebook_tipo") for p in sorted(cola_total, key=lambda x: x["fecha"], reverse=True)
                      if p.get("facebook_tipo")), "texto")
    def guardar_estado():
        COLA.write_text(json.dumps(cola, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        for p in auto:
            if any(k in p for k in CAMPOS):
                est_auto[p["id"]] = {k: p[k] for k in CAMPOS if k in p}
        ESTADO_AUTO.write_text(json.dumps(est_auto, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    hoy = ahora.strftime("%Y-%m-%d")
    # 05/12: el tope de 15 cuenta desde las 08:00 (los GANADORES de madrugada no se comen el cupo de la tarde)
    threads_hoy = sum(1 for x in cola_total if x["fecha"][:10] == hoy and x["fecha"][11:16] >= "08:00"
                      and (x.get("redes") or {}).get("threads") not in (None, "ya-publicado"))
    cambios = 0
    for p in sorted(cola_total, key=lambda x: x["fecha"]):
        if objetivo and p['id'] != objetivo[0]:
            continue
        if p["id"] in control.get("cancelados", []):
            continue
        if not p.get("directo") or p.get("caducada") or p.get("borrar"):
            continue
        original = p
        texto = control.get("textos", {}).get(p["id"], p["texto"])
        p = dict(p, texto=texto, _texto_cambiado=texto != p["texto"])
        cuando = datetime.fromisoformat(p["fecha"]).replace(tzinfo=MADRID)
        if p.get("requiere_ok"):   # 09/11 (Marcos): los verdes solo salen cuando él le da a «✅ Publicar»
            ok = (control.get("aprobados") or {}).get(p["id"])
            if not ok:
                continue
            cuando = datetime.fromisoformat(ok).replace(tzinfo=MADRID)
        if cuando > ahora or ahora - cuando > MAX_RETRASO + REEL_TRAS:
            continue
        from bot import partido_caido
        if not (p.get("redes") or {}) and partido_caido(p):   # 07/11: partido aplazado o ya jugado
            continue
        from bot import cuota_baja
        if not (p.get("redes") or {}) and cuota_baja(p, p["texto"]):   # 12/11: nada con cuota < 1,35
            continue
        from bot import mercado_prohibido
        from comprobar_post import bloquea
        motivo_ = None if (p.get("redes") or {}) else (mercado_prohibido(p) or bloquea(p, p["texto"]))
        if motivo_:   # 12/11: TODAS las reglas (comprobar_post.py): si falla una grave, no sale
            print(f"No sale {p['id']}: {motivo_}")
            continue
        import ganadores_win
        if p.get("ganadores_img") and not (p.get("redes") or {}).get("threads") and not ganadores_win.tarjeta_al_dia(p):
            continue   # 07/11: el GANADORES WIN nunca sin su foto (13/11: ni con una vieja; se espera a imagenes.py)
        if p.get("tarjeta") and (p.get("solo_en") or []) != ["threads"] \
                and not (RAIZ / "publicaciones" / "media" / f"{p['id']}.tarjeta.jpg").exists():
            continue   # 28/10: combi de partido SIEMPRE con su foto (12/11: la de solo Threads ya va sin foto, no espera)
        hecho = p.setdefault("redes", {})
        errores = p.setdefault("errores_redes", {})
        tareas = []
        solo = p.get("solo_en")   # p. ej. ["threads"]: este post solo va a esas redes
        if resultado_sin_cuoton(p) or pick_suelto(p):   # 16/11 (Marcos): en Threads/IG nada de aciertos (salvo cuotón ≥ 10) ni picks sueltos
            solo = ["telegram"]
            if verde_en_su_hilo(p):   # 18/11 (Marcos): el acierto de un post de Threads, en el comentario de ese post
                solo = ["telegram", "threads"]
        if solo:
            for red in ("threads", "instagram", "instagram_reel", "instagram_story", "facebook"):
                if red not in solo and red not in hecho:
                    hecho[red] = None
        if claves["threads"] and "threads" not in hecho:
            if (threads_hoy >= MAX_THREADS_DIA and not p.get("forzar") and not objetivo and not hilo_original(p)
                    and not any(k in p["id"] for k in PRIORITARIOS)):
                hecho["threads"] = None   # no sale en Threads (no es un fallo: no se avisa ni se reintenta)
                print(f"threads: {p['id']} no sale (tope diario)")
            else:
                tareas.append(("threads", lambda: threads(p, claves["threads"])))
        if claves["instagram"] and "instagram" not in hecho and not p.get("sin_instagram"):
            # Instagram: SOLO REEL (25/10: foto + reel se veían dobles en el perfil). Sin vídeo, la foto.
            if INSTAGRAM_SOLO_REEL and url_media(p, "mp4"):
                hecho.setdefault("instagram_reel", None)
                tareas.append(("instagram", lambda: instagram(p, claves["instagram"], reel=True)))
            else:
                tareas.append(("instagram", lambda: instagram(p, claves["instagram"])))
        if (not INSTAGRAM_SOLO_REEL and claves["instagram"] and "instagram_reel" not in hecho and url_media(p, "mp4")
                and ahora >= cuando + REEL_TRAS and hecho.get("instagram")):
            tareas.append(("instagram_reel", lambda: instagram(p, claves["instagram"], reel=True)))
        if (claves["instagram"] and "instagram_story" not in hecho and not p.get("sin_instagram")
                and any(k in p["id"] for k in INSTAGRAM_HISTORIAS) and url_media(p, "story.jpg")):
            tareas.append(("instagram_story", lambda: instagram_story(p, claves["instagram"])))
        if FACEBOOK_ACTIVO and claves["facebook"] and "facebook" not in hecho:
            tipo = p.get("facebook") or ("foto" if ultimo_fb == "texto" else "texto")
            tareas.append(("facebook", lambda tipo=tipo: facebook(p, claves["facebook"], pagina, tipo == "foto")))
        if lleva_enlace(p):   # 28/10: el comentario va cuando el post ya está publicado (la vuelta siguiente)
            if claves["threads"] and "threads_enlace" not in hecho and id_publicado(hecho.get("threads")):
                tareas.append(("threads_enlace", lambda: comentar_threads(p, claves["threads"])))
        # 15/11 (Marcos: «el escudo arriba»): en Threads la foto sale DEBAJO del texto; con «porque_threads» el post
        # lleva solo el pick (texto corto → los escudos quedan arriba) y el porqué va en el primer comentario
        if p.get("porque_threads") and claves["threads"] and "threads_porque" not in hecho and id_publicado(hecho.get("threads")):
            tareas.append(("threads_porque", lambda: comentar_texto(p, claves["threads"], p["porque_threads"])))
        for red, hacer in tareas:
            if objetivo and red != objetivo[1]:
                continue
            if red in ("threads", "instagram", "facebook") and not p.get("forzar"):   # forzar: corrección de un post
                try:
                    if ya_esta(red, p, claves, pagina):
                        hecho[red] = "ya-publicado"
                        errores.pop(red, None)
                        print(f"{red}: {p['id']} ya estaba publicado (mismo título en las últimas 3 h); no se repite")
                        cambios += 1
                        continue
                except Exception as e:
                    print(f"{red}: no se pudo comprobar duplicados ({e})")
            if ambiguo(errores.get(red)):
                continue
            if ahora - cuando > MAX_RETRASO and red not in ("instagram_reel", "threads_enlace", "instagram_enlace", "threads_porque"):
                errores[red] = "caducado: no salió a tiempo"
                hecho[red] = None
                cambios += 1
                continue
            try:
                hecho[red] = hacer()
                errores.pop(red, None)
                if red == "threads":
                    threads_hoy += 1
                if red == "facebook":
                    p["facebook_tipo"] = ultimo_fb = p.get("facebook") or ("foto" if ultimo_fb == "texto" else "texto")
                print(f"{red}: publicado {p['id']}")
            except Exception as e:
                errores[red] = str(e)
                print(f"{red}: ERROR en {p['id']}: {e}")
            cambios += 1
            for campo in CAMPOS:
                if campo in p:
                    original[campo] = p[campo]
                else:
                    original.pop(campo, None)
            guardar_estado()
        if not errores:
            p.pop("errores_redes", None)
        for campo in CAMPOS:
            if campo in p:
                original[campo] = p[campo]
            else:
                original.pop(campo, None)
    if cambios:
        guardar_estado()
    print(f"Redes: {cambios} cambios")


if __name__ == "__main__":
    main()
