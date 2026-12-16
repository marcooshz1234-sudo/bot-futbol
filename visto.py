"""16/12 tarde (órdenes de Marcos para arreglar Telegram, puntos 1, 2 y 9).

1. «Nada sale en Telegram sin que yo lo haya visto antes… solo se sube lo que yo marque. Lo que metas tú se me enseña
   siempre antes, con la foto del post.» Todo pick, escalera, copia de tipster o combi necesita su ✅ (control.json →
   aprobados) o «ok_marcos» (Marcos lo aprobó en el chat). publicar_telegram prepara la vista previa (texto final y
   tarjeta) y el asistente se la manda a «Operaciones» con ✅/❌.
2. «La escalera no sale sola»: ya no hay salida automática a una hora (ok_auto) ni nada sin su ✅.
9. «Si se corrige un dato de un post que yo ya aprobé (el 8→9 de la Fiorentina), se me enseña otra vez»: cada post
   guarda la huella del texto que se aprobó; si cambia, la aprobación ya no vale y se le vuelve a enseñar.
   La huella no cuenta las cuotas (@1,85, 20,00€ → 37,00€): la cuota la corrige sola cuota_al_salir (punto 6).
"""
import hashlib
import re
from datetime import datetime

HORA_PREVIA = "10:25"   # después de la tabla de la mañana (10:00-10:25), las vistas previas con su ✅/❌
RESULTADO = re.compile(r"verde|rojo|balance|resumen|ganadores|acierto|-nulo|semanal|buenos-dias|marca-tg")
ETIQUETAS = (re.compile(r"^\s*🔞\s*Juega con cabeza\s*$\n?", re.M),
             re.compile(r"^\s*🟡\s*Pick de menor confianza\s*$\n?", re.M),
             re.compile(r"^.*menor confianza.*$\n?", re.M | re.I))


def huella(texto):
    """md5 del texto sin cuotas (dos decimales) ni espacios de más: lo que Marcos aprobó."""
    t = re.sub(r"\d+[,.]\d\d", "C", str(texto or ""))
    t = re.sub(r"\s+", " ", t).strip()
    return hashlib.md5(t.encode("utf-8")).hexdigest()[:12]


def necesita_visto(p):
    """Picks, escalera (la del bot y las repuestas), copias de tipsters y combis. No los verdes/rojos, el resumen,
    los ganadores ni los posts que no van a Telegram."""
    pid = p.get("id", "")
    if p.get("verde_de") or p.get("resultado") or RESULTADO.search(pid):
        return False
    if p.get("solo_redes") or (p.get("solo_en") and "telegram" not in p["solo_en"]):
        return False
    return bool(p.get("sel")) or p.get("origen") == "tipster" or "-tip-" in pid or "escalera" in pid \
        or bool(re.search(r"-(pick|combi)-|-combi$", pid))


def registrar(p, ahora):
    """Apunta la huella del texto. Devuelve True si ha cambiado algo (para guardar)."""
    h = huella(p.get("texto"))
    iso = ahora.strftime("%Y-%m-%dT%H:%M")
    if "visto_hash" not in p:
        p["visto_hash"], p["visto_desde"] = h, ""   # la primera vez vale cualquier OK que ya hubiera
        if p.get("ok_marcos"):
            p["ok_hash"] = h
        return True
    if p["visto_hash"] != h:
        p["visto_hash"], p["visto_desde"] = h, iso
        p["cambiado"] = iso
        p["aviso"] = "✏️ Ha cambiado desde que lo aprobaste. Revísalo: solo sale si le das a ✅ Publicar."
        return True
    return False


def invalidar(p, ahora, aviso):
    """Que la aprobación que hubiera deje de valer (p. ej. la cuota de la escalera ha caído fuera de 1,80-2,20)."""
    p["visto_desde"] = ahora.strftime("%Y-%m-%dT%H:%M")
    p["ok_hash"] = None
    p["previa_hash"] = None
    p["aviso"] = aviso
    p["requiere_ok"] = True


def aprobado(p, control):
    """¿Lo ha visto y aprobado Marcos con este texto? (✅ después del último cambio, o ok_marcos con la misma huella)."""
    h = p.get("visto_hash") or huella(p.get("texto"))
    if p.get("ok_marcos") and p.get("ok_hash", h) == h and not p.get("visto_desde"):
        return True
    ap = (control.get("aprobados") or {}).get(p.get("id"))
    return bool(ap) and str(ap) >= str(p.get("visto_desde") or "")


def toca_previa(p, ahora, dia_post=None):
    """La vista previa se prepara el día del post: las del bot desde las 10:25 (tras la tabla); las que mete Claude
    a mano o las copias, en cuanto entran."""
    dia = dia_post or str(p.get("fecha", ""))[:10]
    if dia != ahora.strftime("%Y-%m-%d"):
        return False
    manual = p.get("origen") in ("claude", "marcos", "tipster") or re.search(r"-pick-claude|-escalera-r|-tip-", p.get("id", ""))
    return bool(manual) or ahora.strftime("%H:%M") >= HORA_PREVIA


def ya_enseniado(p):
    return bool(p.get("previa_hash")) and p.get("previa_hash") == p.get("visto_hash")


def quitar_etiquetas(texto):
    """Punto 10: fuera «🔞 Juega con cabeza» y cualquier etiqueta de «menor confianza»."""
    for rx in ETIQUETAS:
        texto = rx.sub("", texto)
    return re.sub(r"\n{3,}", "\n\n", texto).strip()


def clave_aviso(p):
    """Para el asistente: el aviso se repite si el texto ha cambiado (otra huella)."""
    return f"{p['id']}#{p['previa_hash']}" if p.get("previa_hash") else p["id"]
