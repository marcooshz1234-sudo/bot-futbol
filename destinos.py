"""16/12 (orden de Marcos, punto 4: «Limpieza y separación de notificaciones»). Un solo sitio para decidir A DÓNDE va
cada aviso privado:

| Destino                | Uso                     | Qué llega                                                        |
|------------------------|-------------------------|------------------------------------------------------------------|
| Canal principal        | Contenido serio         | Solo picks, escalera, verdes, resumen (esto NO pasa por aquí)    |
| Privado «Operaciones»  | Decisiones del día      | Tabla de la mañana + todo lo que tiene `requiere_ok` + decisiones |
| Privado «Técnico»      | Errores y mantenimiento | Fallos de publicación, API, fotos, Threads, Instagram, claves    |

Cómo se configuran los dos privados (lo hace Marcos, sin tokens: un chat_id no es una clave):
  1. Crea dos grupos de Telegram («Combilocas Operaciones» y «Combilocas Técnico») y mete al bot en los dos.
  2. En cada grupo escribe /operaciones o /tecnico: el asistente guarda el chat en publicaciones/control.json
     («chats»: {"operaciones": id, "tecnico": id}).
  (También vale el secreto TELEGRAM_CHAT_OPERACIONES / TELEGRAM_CHAT_TECNICO de GitHub, si lo prefiere.)
Mientras no estén, todo sigue llegando a su chat privado con el bot, pero con la etiqueta delante
(«🟢 OPERACIONES ·» / «🔧 TÉCNICO ·») para distinguirlos. Nunca se manda nada de esto al canal.
"""
import json
import os
import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
CONTROL = RAIZ / "publicaciones" / "control.json"
OPERACIONES, TECNICO = "operaciones", "tecnico"
ETIQUETA = {OPERACIONES: "🟢 OPERACIONES · ", TECNICO: "🔧 TÉCNICO · "}
ENV = {OPERACIONES: "TELEGRAM_CHAT_OPERACIONES", TECNICO: "TELEGRAM_CHAT_TECNICO"}

# claves de aviso (avisos.py, vigilante…) que son técnicas; el resto es de Operaciones
TECNICAS = re.compile(r"^(fallo-|api-|claves?-|redes-|bucle-|retraso-|foto-|ig-|threads-|buffer-|x-|meta-|error-)")
TEXTO_TECNICO = re.compile(r"(?i)^(⚠️ fallo|🚨 el bucle|🚨 no ha salido|🔑|💳|⚠️ api|⚠️ aviso de las redes|🛠️)")
FRASES_TECNICAS = re.compile(r"(?i)no se pudo hacer su foto|sin mercado reconocido|no consigue guardar|API-Football|Buffer|"
                             r"token|caduca|Chromium|error|traceback")


def _control():
    try:
        return json.loads(CONTROL.read_text(encoding="utf-8"))
    except Exception:
        return {}


def configurado(tipo, control=None):
    """chat_id del privado de ese tipo, o None si Marcos aún no lo ha creado."""
    c = (control if control is not None else _control()).get("chats") or {}
    v = c.get(tipo) or os.environ.get(ENV[tipo])
    try:
        return int(v) if v not in (None, "") else None
    except (TypeError, ValueError):
        return None


def tipo_de(clave="", texto=""):
    """'tecnico' u 'operaciones' para un aviso, por su clave o por cómo empieza el texto."""
    t = str(texto or "").lstrip()
    if re.match(r"^(tabla-manana-|calibracion-|sin-escalera-|tiro-)", str(clave or "")):
        return OPERACIONES
    if TECNICAS.search(str(clave or "")) or TEXTO_TECNICO.search(t) or FRASES_TECNICAS.search(t[:300]):
        return TECNICO
    return OPERACIONES


def destino(tipo, duenio, control=None):
    """(chat_id, etiqueta): el grupo de ese tipo si existe; si no, el privado de Marcos con la etiqueta delante."""
    chat = configurado(tipo, control)
    return (chat, "") if chat else (duenio, ETIQUETA[tipo])


def duenio_de(token, canal):
    from publicar_telegram import api
    admins = api(token, "getChatAdministrators", {"chat_id": canal})["result"]
    return next(a["user"]["id"] for a in admins if a["status"] == "creator")


def enviar(token, canal, tipo, texto, duenio=None, metodo="sendMessage", **extra):
    """Manda un aviso al privado de su tipo. `extra` va tal cual a la API (reply_markup, archivo…)."""
    from publicar_telegram import api
    if tipo not in ETIQUETA:
        raise ValueError(f"tipo de aviso desconocido: {tipo}")
    chat, etq = destino(tipo, duenio or duenio_de(token, canal))
    if str(chat) == str(canal):   # nunca al canal principal
        raise ValueError("un aviso privado no puede ir al canal")
    archivo = extra.pop("archivo", None)
    campo = "caption" if metodo in ("sendPhoto", "sendAnimation", "sendDocument") else "text"
    datos = {"chat_id": chat, campo: (etq + texto)[:4096 if campo == "text" else 1024], **extra}
    if campo == "text":
        datos.setdefault("link_preview_options", {"is_disabled": True})
    return api(token, metodo, datos, archivo=archivo) if archivo else api(token, metodo, datos)


def guardar_chat(tipo, chat_id):
    """/operaciones o /tecnico escrito por Marcos en un grupo: se apunta ese grupo como destino."""
    c = _control()
    c.setdefault("chats", {})[tipo] = int(chat_id)
    CONTROL.write_text(json.dumps(c, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return c
