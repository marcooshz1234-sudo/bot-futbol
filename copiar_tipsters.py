"""11/11 07:19 (Marcos: «que esté pendiente al Pérez, a TipsAnalistas y a Pablo Analista, a ver qué suben, y
copiárselo»). Opciones que eligió: Telegram + redes, directo (sin esperar su OK), también las combinadas.

Cada pick suyo apuntado en datos/tipsters.json (lo apunta el bot solo si viene en texto claro —tipsters_auto.py— o
Claude en sus revisiones si viene en foto) sale como un pick NUESTRO: sin su nombre ni su boleto, con nuestro estilo
(«🍀 pick @cuota», «👨‍💻 argumento», stake) y la foto CL del pick del día. Las combinadas salen como combi nuestra.

- Solo partidos que aún no han empezado (al menos 35 min antes) y de hoy o mañana.
- Sale a los 20 min (da tiempo a que imagenes.py haga la foto).
- Registro de lo ya copiado: datos/tipsters_copiados.json.
"""
import json
import re
from datetime import datetime, timedelta

from bot import DATOS, MADRID, leer

COPIAR = ("TipsAnalistas", "Tipster Pérez", "PABLO ANALISTA")   # los primeros; desde el 12/11, todos los de fútbol
# 12/11 (Marcos: «siempre que podamos, los picks que suban los canales de Telegram que seguimos, que se los copiemos…
# la mayoría los aciertan»): se copian los de TODOS los canales que seguimos, menos los de baloncesto y tenis
NO_FUTBOL = re.compile(r"nba|basquet|basket|tenis|tennis", re.I)
CUOTA_SOLA = 1.35   # por debajo, un pick suelto NUNCA sale solo (Marcos 12/11: «¿quién va a coger eso?»): se junta
#                    con otros en una combi que llegue a 1,35; si no tiene con quién, no se sube
ESPERA_PAREJA = timedelta(hours=3)   # los bajos esperan a juntarse hasta 3 h antes del primer partido


def _norm(t):
    import unicodedata
    t = unicodedata.normalize("NFKD", str(t or "")).encode("ascii", "ignore").decode().lower()
    return " ".join(w for w in t.replace("-", " ").split() if w not in ("fc", "cf", "cd", "ud", "sd", "rcd", "club"))


def mismo_pick(x):
    """El mismo pick aunque venga de dos canales con nombres distintos (Almería / Almeria, «FC Andorra»)."""
    return f"{x.get('dia')}|{_norm(x.get('local'))}|{_norm(x.get('visitante'))}|{x.get('mercado')}|{x.get('opcion')}"


def picks_ya_publicados(dia):
    """Los picks de canales que ya han salido como post ese día (por si el registro no los tiene)."""
    out = set()
    for x in leer(DATOS / "tipsters.json", []) or []:
        if x.get("dia") == dia and x.get("publicado_en"):
            out.add(mismo_pick(x))
    return out


def es_de_futbol(tipster):
    return bool(tipster) and not NO_FUTBOL.search(tipster)


def sel_de(x):
    return f"{x['partido_id']}|{x.get('mercado')}|{x.get('opcion')}" if x.get("partido_id") else None


VARIAS = re.compile(r"crear apuesta|mymatch|bet ?builder", re.I)
PROHIBIDO_TEXTO = re.compile(r"1ª parte|1a parte|primera parte|1er tiempo|primer tiempo|\b1T\b|descanso|medio tiempo"
                             r"|fuera de juego|tiros totales|remates totales", re.I)


def motivo_no(x, usos):
    """12/11: por qué NO se copia esta pata (o None): choca con lo nuestro de ese partido («nunca chocar»), ya va en
    2 posts (máx. 2) o va a favor de un equipo al que le falta su estrella (Mbappé)."""
    s = sel_de(x)
    if not s:
        return None
    from plantillas import choca
    if choca(s, list(usos)):
        return "choca con un post nuestro de ese partido"
    if usos[s] >= 1:   # 19/11 (Marcos): en Telegram el mismo pick nunca dos veces (sí otra cosa del mismo partido)
        return "ya salió hoy en Telegram"
    try:
        import revision
        sin = revision.lados_sin_estrella(x["partido_id"])
        if any(revision.favorece(s, lado) for lado in sin):
            return "a su equipo le falta una estrella (prensa)"
    except Exception as e:
        print("copiar_tipsters (estrellas):", e)
    return None
# 16/11 (Marcos: «coge para el Telegram las que te gusten: ahora lo importante está en Telegram, tenemos que coger
# buenos picks y fallar lo menos posible»): ya no se copia todo, solo lo que pasa este filtro de calidad
PROB_MIN_SUELTO = 0.55      # (umbral de la nota: ver nota_pick)
# 16/11 10:29 (Marcos: «también depende del porcentaje de acierto de cada tipster: que pese más sobre si coger el pick
# o no, aunque no sea tan bueno»): nota = 40 % lo que ve bet365 + 60 % lo que acierta ese tipster (suavizado: con
# pocos picks cuenta como un 50 %). Si lo dan 2 canales, +0,10. Se copia con nota ≥ 0,55.
PESO_BET365, PESO_TIPSTER, EXTRA_CONSENSO, NOTA_MIN = 0.40, 0.60, 0.10, 0.55
PROB_SUELO = 0.33           # ni el mejor tipster: nada que bet365 vea por debajo del 33 %


def clave_tipster(nombre):
    """16/11: el mismo canal llega con y sin emojis («TRADER FOOTBALL || FREE👨🏼‍💻» / «TRADER FOOTBALL || FREE»,
    «𝐌𝐀𝐗 𝐀𝐍𝐀𝐋𝐈𝐒𝐓𝐀 ⚜️» / «MAX ANALISTA»): su acierto salía partido en dos. Clave = solo letras y números."""
    import unicodedata
    t = unicodedata.normalize("NFKD", str(nombre or ""))
    return "".join(c for c in t if c.isalnum() and c.isascii()).lower()


def acierto_tipster(nombre):
    """Acierto suavizado del tipster: (verdes + 2) / (resueltos + 4). Sin historial, 0,5. Suma todas las formas
    de escribir su nombre (16/11)."""
    k = clave_tipster(nombre)
    v = r = 0
    for n, a in ((leer(DATOS / "tipsters_aprendizaje.json", {}) or {}).get("tipster", {}) or {}).items():
        if clave_tipster(n) == k:
            v, r = v + a.get("verdes", 0), r + a.get("rojos", 0)
    return (v + 2) / (v + r + 4)


# 16/11 (Marcos: «la de Tipster Pérez… me gusta mucho»): sus picks se copian siempre (sin nota ni tope de 1,80);
# solo se frena lo que bet365 ve por debajo del suelo y lo que va a favor de un equipo que no se juega nada
FAVORITOS = {"tipsterperez", "tipsanalistas", "pabloanalista"}   # 06/12: los tres que nombró el 11/11


def favorito(nombre):
    return clave_tipster(nombre) in FAVORITOS


TIPSTER_BUENO = 0.70   # 16/11 10:41 (Marcos: «a los tipsters buenos les dejamos pasar del 1,8»)


def tipster_bueno(x):
    """¿Acierta lo bastante (suavizado ≥ 70 %: INSIDER, Lafiebredelpick, MAX ANALISTA…) para saltarse el tope de 1,80?"""
    return acierto_tipster(x.get("tipster", "")) >= TIPSTER_BUENO


def nota_pick(x, cu, lista):
    otros = {clave_tipster(y["tipster"]) for y in lista if mismo_pick(y) == mismo_pick(x)
             and clave_tipster(y["tipster"]) != clave_tipster(x["tipster"])}
    prob = (x.get("analisis") or {}).get("prob_cuota") or (1 / float(cu) / 1.05)
    nota = PESO_BET365 * prob + PESO_TIPSTER * acierto_tipster(x["tipster"]) + (EXTRA_CONSENSO if otros else 0)
    return round(nota, 3), prob, otros


def calidad_no(x, cu, lista):
    """Por qué un pick de un canal NO es bastante bueno para nuestro Telegram (o None)."""
    nota, prob, otros = nota_pick(x, cu, lista)
    from bot import CUOTA_MAXIMA_PATA
    fav = favorito(x.get("tipster"))
    if not x.get("combinada") and float(cu) > CUOTA_MAXIMA_PATA and not tipster_bueno(x) and not fav:
        return f"cuota {cu} > {CUOTA_MAXIMA_PATA} y {x['tipster']} no está entre los buenos (≥ {TIPSTER_BUENO:.0%})"
    if prob < PROB_SUELO:
        return f"demasiado arriesgado ({prob:.0%} según bet365)"
    if not x.get("combinada") and nota < NOTA_MIN and not fav:
        return (f"nota {nota:.2f} < {NOTA_MIN} (bet365 {prob:.0%}, {x['tipster']} acierta "
                f"{acierto_tipster(x['tipster']):.0%}{', y lo da otro canal' if otros else ''})")
    try:   # a favor de un equipo que no se juega nada contra uno que sí (que_se_juegan)
        import que_se_juegan
        from combis_dia import lado
        s = sel_de(x)
        if s:
            fid, m, o = s.split("|")[:3]
            la = {"Home/Draw": "local", "Draw/Away": "visitante"}.get(o) if m == "Double Chance" else \
                lado({"mercado": m, "opcion": o, "texto": x.get("texto", "")})
            if la in ("local", "visitante"):
                c = que_se_juegan.de_partido(int(fid))
                otro = "visitante" if la == "local" else "local"
                if c and c[la]["estado"] == "nada" and c[otro]["estado"] == "se_juega":
                    return "su equipo no se juega nada y el rival sí"
    except Exception as e:
        print("copiar_tipsters (motivación):", str(e)[:100])
    return None


REGISTRO = DATOS / "tipsters_copiados.json"
COLA = DATOS.parent / "publicaciones" / "cola.json"
MARGEN = timedelta(minutes=15)
ESPERA = timedelta(minutes=2)   # 11/11 15:37 (Marcos: «subirlo rápido, las casas bajan la cuota»): la foto la hace este mismo script


ABRE_PICK = ["Otro pick que nos gusta mucho familia 🔥", "Vamos con otro pick, familia 👇", "Este nos encanta para hoy 🔥",
             "Os dejo otro pick que pinta muy bien 👀", "Pick que no podía faltar hoy ⚽"]
ABRE_COMBI = ["Combinada que nos gusta mucho familia 🔥", "Vamos con una combinada cortita 👇",
              "Os dejo una combinada que pinta bien 👀", "Combinada para hoy, con cabeza ⚽"]


def abrir(lista, semilla, cola=None):
    """11/11 (Marcos: «no quiero un canal repetitivo»): la primera frase cambia de un post a otro.
    15/11 («"Este nos encanta para hoy" lo has puesto tres veces seguidas, no lo vuelvas a hacer»): nunca una frase
    usada en los últimos posts del día."""
    import hashlib
    usadas = recientes(cola)
    libres = [x for x in lista if x not in usadas] or lista
    return libres[int(hashlib.sha1(semilla.encode()).hexdigest(), 16) % len(libres)]


def recientes(cola=None, n=6):
    """Las primeras líneas de los últimos n posts de hoy (cola.json)."""
    from datetime import datetime as _dt
    if cola is None:
        cola = leer(COLA, []) or []
    hoy = _dt.now(MADRID).strftime("%Y-%m-%d")
    hoy_ = [p for p in cola if p.get("id", "").startswith(hoy) and not p.get("caducada")]
    return {(p.get("texto") or "").split("\n", 1)[0].strip() for p in sorted(hoy_, key=lambda p: p.get("fecha", ""))[-n:]}


def coma(c):
    return f"{float(c):.2f}".replace(".", ",")


def inicio(pk):
    """Hora de inicio (Madrid) del partido del pick, de nuestros datos."""
    fid = pk.get("partido_id")
    if not fid:   # 11/11: partidos que no seguimos (EFL Trophy…): la hora que apunta Claude («hora»: "20:00")
        if pk.get("hora") and pk.get("dia"):
            return datetime.fromisoformat(f"{pk['dia']}T{pk['hora']}").replace(tzinfo=MADRID)
        return None
    pa = (leer(DATOS / "proximos" / f"{fid}.json", {}) or {}).get("partido") or {}
    f = (pa.get("fixture") or {}).get("date")
    if not f:
        for c in DATOS.glob("calendario_*.json"):
            x = next((x for x in leer(c, []) or [] if x["fixture"]["id"] == fid), None)
            if x:
                f = x["fixture"]["date"]
                break
    return datetime.fromisoformat(f).astimezone(MADRID) if f else None


def cuota_bet365(pk):
    """11/11 (Marcos: «comprueba las cuotas, no te fíes de lo que pongan ellos»): la de bet365 que tenemos ahora
    (datos/cuotas_frescas.json o la del partido), si la hay; si no, la suya."""
    fid = str(pk.get("partido_id") or "")
    if VARIAS.search(pk.get("texto") or ""):   # 12/11: un «Crear apuesta» no es la cuota de su primera pata (1,54 ≠ 1,27)
        return pk.get("cuota"), False
    if fid:
        for c in ((leer(DATOS / "cuotas_frescas.json", {}) or {}).get(fid, {}).get("cuotas"),
                  ((leer(DATOS / "proximos" / f"{fid}.json", {}) or {}).get("cuotas") or {})):
            try:
                v = float((c or {})[pk["mercado"]][pk["opcion"]])
                if 1.01 < v < 50:
                    return v, True
            except (KeyError, TypeError, ValueError):
                pass
    return pk.get("cuota"), False


# 13/11 (Marcos: «¿por qué pone lo de MyMatch en la publicación? Eso no lo vuelvas a poner»): nada de nombres de otras
# casas ni notas internas («pata de su …») en lo que se publica
NOTAS = re.compile(r"\s*\((?:[^()]*\b(?:MyMatch|Bet ?Builder|pata de su|su combinada|su boleto)\b[^()]*)\)", re.I)
OTRAS_CASAS = re.compile(r"\bMyMatch\b|\bBet ?Builder\b", re.I)


def limpiar(t):
    t = NOTAS.sub("", t)
    t = re.sub(r"(?<=\d)\.(?=\d\b)", ",", t)   # 07/12: «Más de 2.5 goles» → 2,5, como en todo el canal
    return re.sub(r"\s+", " ", OTRAS_CASAS.sub("Crear apuesta", t)).strip()


def texto_pata(pk):
    t = limpiar(pk["texto"])
    return f"🍀 {t} @{coma(pk['cuota'])}" if pk.get("cuota") else f"🍀 {t}"


def stake(pk):
    s = pk.get("stake")
    return s if isinstance(s, int) and 1 <= s <= 5 else 2


def post_suelto(pk, ini, ahora, n):
    from plantillas import etiqueta
    # 13/11 (Marcos): fuera el «Sin argumento: solo el pick»
    # 16/11 (Marcos: «en Telegram tiene que haber explicación»): hasta 3 razones, no solo la primera
    # 16/11 10:53 (Marcos: «el motivo del analista puedes ponerlo, pero con otras palabras, no su mismo texto»): sus
    # frases tal cual NO salen; solo las reescritas por Claude («argumento_propio»). Si no hay, el porqué lo pone el
    # bot al publicar (publicar_telegram.con_porque: forma, tabla, rachas, qué se juega).
    args = [a for a in pk.get("argumento") or [] if len(a) > 25 and not re.match(r"sin argumento", a, re.I)][:3] \
        if pk.get("argumento_propio") else []
    # 07/12 (Marcos: «que salgan solos pero con argumentos»): una copia sin sel (partido que el bot no tiene) no
    # recibe el porqué al publicar; si no trae argumentos propios, se sacan con los últimos 10 de cada equipo
    if not args and not pk.get("partido_id") and not VARIAS.search(pk.get("texto") or ""):
        try:
            import datos_copia
            args = datos_copia.lineas(pk, ahora=ahora)
        except Exception as e:
            print("copiar_tipsters (datos_copia):", str(e)[:150])
    try:
        from combis_dia import nombre_es
    except Exception:
        nombre_es = str
    dia = "hoy" if ini.date() == ahora.date() else "mañana" if (ini.date() - ahora.date()).days == 1 else f"{ini:%d/%m}"
    et = etiqueta("cabeza", f"{pk['dia']}-pick-tip-{n}")   # 11/11: no siempre la misma etiqueta
    lineas = [abrir(ABRE_PICK, f"{pk['dia']}-pick-tip-{n}")] + ([et] if et else []) + ["", texto_pata(pk), "",
              f"⚽ {nombre_es(pk['local'])} – {nombre_es(pk['visitante'])} · {dia} {ini:%H:%M}"]
    if args:
        lineas += [""] + [f"👨‍💻 {a}" for a in args]
    if stake(pk) != 2:   # 12/11 (Marcos): el «Stake 2/10» en todos no queda bien; solo si el suyo dice algo
        lineas += ["", f"🧠 Stake {stake(pk)}/10"]
    return {"id": f"{pk['dia']}-pick-tip-{n}", "fecha": (ahora + ESPERA).strftime("%Y-%m-%dT%H:%M"),
            "texto": re.sub(r"(?<=[A-Za-zÀ-ÿ]) W(?=[\s–\-,.)!]|$)", " (fem.)", "\n".join(lineas), flags=re.M),
            "foto": None, "origen": "tipster", "directo": True, "forzar": True, "tipster_bueno": tipster_bueno(pk),
            # 12/11: un «Crear apuesta»/MyMatch (gana Inglaterra + goles en la 1ª parte…) lleva varias condiciones y
            # solo tenemos una apuntada: sin sel, para que no salga el verde con una pata (lo corrige Claude a mano)
            "sel": [f"{pk['partido_id']}|{pk.get('mercado')}|{pk.get('opcion')}"]
                   if pk.get("partido_id") and not VARIAS.search(pk.get("texto") or "") else [],
            "cuotas": [pk.get("cuota")] if pk.get("partido_id") and pk.get("cuota")
                      and not VARIAS.search(pk.get("texto") or "") else [],   # sin cuotas la app no lo corrige
            "nota": "copiado de un tipster (Marcos 11/11: sí o sí, sin su nombre)",
            **sin_seguir(pk, con_argumentos=bool(args)), **filtro_copia(pk)}


def filtro_copia(pk):
    """15/12 (Marcos: «sí» a que las copias pasen por el filtro, «como hoy la del Betis y la de los córners, que la hemos
    hecho tú y yo… pero la del Málaga malísima»): una copia suelta solo sale sola si pasa la orden del 11/12 (listón,
    cuota 1,40-1,80…). Si no, espera su «✅ Publicar» con el motivo; Claude las revisa con Marcos y saca las buenas."""
    if not pk.get("partido_id") or VARIAS.search(pk.get("texto") or ""):
        return {}   # eso ya lo para sin_seguir()
    try:
        import sistema_picks as SP
        r = SP.evaluar_post({"sel": [f"{pk['partido_id']}|{pk.get('mercado')}|{pk.get('opcion')}"],
                             "cuotas": [pk.get("cuota")]})
    except Exception as e:
        print("filtro_copia:", e)
        return {}
    if r.get("ok"):
        return {}
    return {"requiere_ok": True,
            "aviso": f"🧐 Copia que NO pasa nuestro filtro ({r.get('motivo')}). Solo sale si le das a Publicar."}


def sin_seguir(pk, con_argumentos=True):
    """19/11 (Marcos: «revisa que no falta nada»; las copias del 18/11 y la de las 13:42 del 19/11 salieron sin sel):
    lo que el bot no puede seguir (no encuentra el partido, o un «Crear apuesta» de varias condiciones) no sale
    solo: espera el OK de Marcos, porque si sale no tendrá verde automático ni contará en el resumen."""
    if pk.get("partido_id") and not VARIAS.search(pk.get("texto") or ""):
        return {}
    # 06/12 (Marcos: «lo más importante es copiar para el Telegram las sueltas de los canales potentes, que aciertan
    # mucho»): de 26 copias desde el 29/11 solo salieron 6; 18 se quedaron esperando su OK, casi todas sueltas de
    # partidos que el bot no tiene en sus calendarios (Copa, Turquía…). Las SUELTAS de un canal bueno (≥ 70 % o de los
    # que él nombró) salen solas; su verde va a mano. Los «Crear apuesta» siguen esperando su OK
    # 07/12 (Marcos: «que salgan solos pero con argumentos»): sin argumentos (ni suyos ni con datos) espera su OK
    # 07/12 23:19 (Marcos, tras el «5 de 5» que no contaba Hibernian ni Wisla: «vuelvo a hacer el botón copias…
    # que no la admita si no tiene 5 grandes ligas o tiene buenos datos»): sin partido en los datos del bot ya no sale
    # sola, NUNCA: espera su botón. Claude se las cuenta cuando hable con él («el bot quiere subir estas»)
    por = ("es un «Crear apuesta» de varias condiciones" if VARIAS.search(pk.get("texto") or "")
           else "no encuentra el partido en sus calendarios" + ("" if con_argumentos else " y no tiene argumentos"))
    return {"requiere_ok": True,
            "aviso": f"⚠️ El bot no puede seguir esta copia ({por}): si sale, su verde y el resumen van a mano."}


def post_combi(patas, ahora, n):
    from plantillas import etiqueta
    patas = sorted(patas, key=lambda x: x["_ini"])   # Marcos: siempre por hora
    total = 1.0
    for p in patas:
        total *= float(p["cuota"]) if p.get("cuota") else 1
    et = etiqueta("cabeza", f"{patas[0]['dia']}-combi-tip-{n}")
    lineas = [abrir(ABRE_COMBI, f"{patas[0]['dia']}-combi-tip-{n}")] + ([et] if et else []) + [""] + [texto_pata(p) for p in patas]
    if all(p.get("cuota") for p in patas):
        lineas += ["", f"📈 Cuota @{coma(total)}"]
    return {"id": f"{patas[0]['dia']}-combi-tip-{n}", "fecha": (ahora + ESPERA).strftime("%Y-%m-%dT%H:%M"),
            "texto": re.sub(r"(?<=[A-Za-zÀ-ÿ]) W(?=[\s–\-,.)!]|$)", " (fem.)", "\n".join(lineas), flags=re.M),
            "foto": None, "origen": "tipster", "directo": True, "forzar": True, "tipster_bueno": all(tipster_bueno(x) for x in patas),
            # 11/11: si alguna pata es de un partido que no seguimos, NADA de corrección automática: con patas a medias
            # el verde saldría aunque la pata sin seguir fallase (el verde/rojo lo prepara Claude a mano)
            "sel": [f"{p['partido_id']}|{p.get('mercado')}|{p.get('opcion')}" for p in patas]
                   if all(p.get("partido_id") for p in patas) else [],
            "cuotas": [p.get("cuota") for p in patas]
                      if all(p.get("partido_id") and p.get("cuota") for p in patas) else [],
            "nota": "combinada copiada de un tipster (Marcos 11/11: sí o sí, sin su nombre)",
            **next((sin_seguir(p) for p in patas if sin_seguir(p)), {})}


def main(ahora=None):
    ahora = ahora or datetime.now(MADRID)
    hoy, manana = ahora.strftime("%Y-%m-%d"), (ahora + timedelta(days=1)).strftime("%Y-%m-%d")
    hechos = set(leer(REGISTRO, []) or [])
    lista = [x for x in leer(DATOS / "tipsters.json", []) or []
             if es_de_futbol(x.get("tipster")) and x.get("dia") in (hoy, manana) and (x.get("partido_id") or x.get("hora"))]
    from combis_dia import ya_publicadas
    usos = {d: ya_publicadas(d, red="telegram") for d in (hoy, manana)}   # 19/11: las copias van a Telegram   # lo nuestro de ese día (publicado y programado)
    clave = lambda x: f"{x.get('fuente') or x['tipster'] + '|' + x['dia'] + '|' + x['local']}|{x.get('mercado')}|{x.get('opcion')}"
    sueltos, combis = [], {}
    rotas = set()
    # 13/11: un post de un canal se copia UNA vez (el «Crear apuesta» de TipsPro salió como pick y, partido en patas por
    # otra IA, otra vez como combi con @1,54 en cada pata → cuota falsa 2,37)
    fuentes_hechas = {h.split("|")[0] for h in hechos}
    # 14/11: «Gana el Almería» de STAKE REAL y «Gana el Almeria» de TipsAnalistas salieron los dos (11:12 y 12:36):
    # el mismo pick de dos canales se copia UNA vez (aunque el partido no esté en nuestros datos y no tenga sel)
    ya_pick = {mismo_pick(x) for x in lista if clave(x) in hechos and x.get("_copiado", True)}
    ya_pick |= picks_ya_publicados(hoy) | picks_ya_publicados(manana)
    for x in lista:
        if clave(x) in hechos:
            continue
        if mismo_pick(x) in ya_pick:
            print(f"Copiar tipsters: {x['texto']} no (ese pick ya se ha copiado de otro canal)")
            hechos.add(clave(x))
            continue
        if x.get("fuente") and x["fuente"] in fuentes_hechas and not x.get("combinada"):
            hechos.add(clave(x))
            continue
        if x.get("combinada") and x["combinada"] in fuentes_hechas:
            hechos.add(clave(x))
            continue
        # 12/11 (Marcos: «esos mercados sí los puedes usar, y más si lo dicen ellos»): lo de los canales se copia
        # aunque sea más de 2,5 goles, 1ª parte, descanso… (los prohibidos son solo para las combis del bot)
        ini = inicio(x)
        if not ini or ini - ahora < MARGEN + ESPERA:
            hechos.add(clave(x))   # ya empezado o muy justo: no se copia (y no se vuelve a mirar)
            continue
        por = motivo_no(x, usos[x["dia"]])
        if por:
            print(f"Copiar tipsters: {x['texto']} no ({por})")
            hechos.add(clave(x))
            if x.get("combinada"):   # 12/11: sin una pata ya no es su combinada (y su cuota conjunta no vale): fuera entera
                rotas.add(f"{x['tipster']}|{x['combinada']}")
            continue
        cu, comprobada = cuota_bet365(x)
        if not cu:   # 12/11: sin cuota no se sube (podría ser un 1,12); se vuelve a mirar en la siguiente pasada
            print(f"Copiar tipsters: {x['texto']} sin cuota, espera")
            continue
        from bot import CUOTA_MINIMA_PATA, CUOTA_PATA_ELITE, pata_de_elite
        elite = x.get("combinada") and float(cu) >= CUOTA_PATA_ELITE and pata_de_elite(x)   # «España gana es muy, muy buena»
        if float(cu) < CUOTA_MINIMA_PATA and not elite:   # 12/11 (Marcos): ni sola ni en combi por debajo de 1,20
            print(f"Copiar tipsters: {x['texto']} no (cuota {cu} < {CUOTA_MINIMA_PATA})")
            hechos.add(clave(x))
            if x.get("combinada"):
                rotas.add(f"{x['tipster']}|{x['combinada']}")
            continue
        mal = calidad_no(x, cu, lista)
        if mal:   # 16/11: solo lo bueno va a nuestro Telegram
            print(f"Copiar tipsters: {x['texto']} no ({mal})")
            hechos.add(clave(x))
            if x.get("combinada"):
                rotas.add(f"{x['tipster']}|{x['combinada']}")
            continue
        if comprobada and x.get("cuota") and cu < float(x["cuota"]) - 0.001:
            print(f"Cuota bajada en bet365: {x['texto']} {x['cuota']} → {cu}")
        x = dict(x, _ini=ini, cuota=cu, cuota_comprobada=comprobada)
        if x.get("combinada"):
            combis.setdefault(f"{x['tipster']}|{x['combinada']}", []).append(x)
        else:
            sueltos.append(x)
    cola = leer(COLA, []) or []
    ids = {p["id"] for p in cola}
    nuevos = []

    def siguiente(base):
        n = 1
        while f"{base}-{n}" in ids:
            n += 1
        ids.add(f"{base}-{n}")
        return n
    from plantillas import choca
    # 12/11 (Marcos: «si ves que son pocas cosas o picks bajos, que los combines; si no, los subes como ellos»):
    # los de cuota baja (< 1,35) se juntan en UNA combi de partidos distintos y sin chocar (hasta 4 patas). Se espera
    # a tener 3, o a que falten menos de 3 h para el primero; entonces se juntan los que haya (mínimo 2 y @1,35)
    bajos = sorted([x for x in sueltos if x.get("cuota") and float(x["cuota"]) < CUOTA_SOLA and sel_de(x)],
                   key=lambda x: x["_ini"])
    usados = set()
    for dia_ in sorted({x["dia"] for x in bajos}):
        grupo = []
        for x in (x for x in bajos if x["dia"] == dia_):
            if len(grupo) < 4 and all(x["partido_id"] != g["partido_id"] for g in grupo) \
                    and not choca(sel_de(x), [sel_de(g) for g in grupo]):
                grupo.append(x)
        tot = 1.0
        for g in grupo:
            tot *= float(g["cuota"])
        listo = len(grupo) >= 3 or (grupo and grupo[0]["_ini"] - ahora <= ESPERA_PAREJA)
        if len(grupo) >= 2 and tot >= CUOTA_SOLA and listo:
            usados |= {id(g) for g in grupo}
            nuevos.append(post_combi(grupo, ahora, siguiente(f"{dia_}-combi-tip")))
            hechos.update(clave(g) for g in grupo)
            for g in grupo:
                usos[dia_][sel_de(g)] += 1
    # 15/11 (Marcos: «si tienes 2-3 cosas nuevas haces una combi, pero si hay uno suelto ya subido no lo mezcles»):
    # los picks nuevos de esta pasada (que salen solos, @1,35 o más) de partidos distintos y sin chocar, si son 2 o 3,
    # salen JUNTOS en una combi en vez de sueltos. Lo que ya salió suelto nunca entra en una combi.
    for dia_ in sorted({x["dia"] for x in sueltos}):
        nuevos_dia = sorted([x for x in sueltos if x["dia"] == dia_ and id(x) not in usados and sel_de(x)
                             and x.get("cuota") and float(x["cuota"]) >= CUOTA_SOLA], key=lambda x: x["_ini"])
        grupo = []
        for x in nuevos_dia:
            if len(grupo) < 3 and all(x["partido_id"] != g["partido_id"] for g in grupo) \
                    and not choca(sel_de(x), [sel_de(g) for g in grupo]):
                grupo.append(x)
        if len(grupo) >= 2:
            usados |= {id(g) for g in grupo}
            nuevos.append(post_combi(grupo, ahora, siguiente(f"{dia_}-combi-tip")))
            hechos.update(clave(g) for g in grupo)
            for g in grupo:
                usos[dia_][sel_de(g)] += 1
    for x in sueltos:
        if id(x) in usados:
            continue
        if x in bajos or (x.get("cuota") and float(x["cuota"]) < CUOTA_SOLA):
            print(f"Copiar tipsters: {x['texto']} espera pareja (cuota {x['cuota']}, sola no sale)")
            continue   # no se apunta en «hechos»: si sale otra de cuota baja, se juntan
        p = post_suelto(x, x["_ini"], ahora, siguiente(f"{x['dia']}-pick-tip"))
        nuevos.append(p)
        hechos.add(clave(x))
        if sel_de(x):
            usos[x["dia"]][sel_de(x)] += 1
    for nombre_combi, patas in combis.items():
        from bot import CUOTA_MINIMA_POST
        if nombre_combi in rotas:
            print(f"Copiar tipsters: combinada {nombre_combi} no (le falta una pata)")
            hechos.update(clave(x) for x in patas)
            continue
        partidos = [x.get("partido_id") or f"{x.get('local')}|{x.get('visitante')}" for x in patas]
        if len(set(partidos)) < len(partidos):   # 13/11: dos patas del mismo partido = «Crear apuesta»: no se multiplica
            print(f"Copiar tipsters: combinada {nombre_combi} no (patas del mismo partido: su cuota no se multiplica)")
            hechos.update(clave(x) for x in patas)
            continue
        tot = 1.0
        for x in patas:
            tot *= float(x.get("cuota") or 0) or 1
        from bot import COMBI_CON_ELITE, CUOTA_MINIMA_PATA
        bajas_ = [x for x in patas if x.get("cuota") and float(x["cuota"]) < CUOTA_MINIMA_PATA]
        if bajas_ and (len(bajas_) > 1 or tot < COMBI_CON_ELITE):   # la de élite, una y en combis de 1,50 o más
            print(f"Copiar tipsters: combinada @{tot:.2f} no (pata de élite baja en combi corta o más de una)")
            hechos.update(clave(x) for x in patas)
            continue
        if tot < CUOTA_MINIMA_POST:   # 12/11: una combinada suya (o lo que queda de ella) por debajo de 1,35, no
            print(f"Copiar tipsters: combinada @{tot:.2f} no (menos de {CUOTA_MINIMA_POST})")
            hechos.update(clave(x) for x in patas)
            continue
        if len(patas) == 1:   # una sola pata apuntada de la combinada: sale como pick suelto
            p = post_suelto(patas[0], patas[0]["_ini"], ahora, siguiente(f"{patas[0]['dia']}-pick-tip"))
        else:
            p = post_combi(patas, ahora, siguiente(f"{patas[0]['dia']}-combi-tip"))
        nuevos.append(p)
        hechos.update(clave(x) for x in patas)
    if nuevos:
        cola += nuevos
        COLA.write_text(json.dumps(cola, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        try:   # foto y reel al momento (Instagram no espera a la pasada de imagenes.py); solo en el bot de GitHub
            import os
            if os.environ.get("GITHUB_ACTIONS") != "true":
                raise RuntimeError("fuera del bot: las fotos las hará imagenes.py")
            import imagenes
            from playwright.sync_api import sync_playwright
            with sync_playwright() as pw:
                nav = pw.chromium.launch()
                pg = nav.new_page()
                for p in nuevos:
                    imagenes.generar(p, pg)
                    (imagenes.MEDIA / f"{p['id']}.huella").write_text(imagenes.huella(p))
                nav.close()
        except Exception as e:
            print("copiar_tipsters (fotos):", e)
        for p in nuevos:
            print(f"Copiado de tipster: {p['id']} a las {p['fecha'][11:]} · {p['texto'].splitlines()[3]}")
    REGISTRO.write_text(json.dumps(sorted(hechos)[-2000:], ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Copiar tipsters: {len(nuevos)} posts nuevos")
    return nuevos


if __name__ == "__main__":
    main()
