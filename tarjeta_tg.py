"""13/11 (Marcos: «en Telegram sube un poco más de fotos, no tanto texto» → eligió «tarjeta con escudos» y dio el
visto bueno al ejemplo de la combi de la noche).

Los posts que salían en Telegram solo con texto (copias de tipsters, picks, cuotazas, combis de varios partidos) van
con una tarjeta nuestra (plantilla «estadio»: logo, título con la cuota, una fila por pata con bandera/escudo y la
apuesta corta, y la hora abajo) y un texto corto: la entrada, las patas y la cuota (la hora y el partido ya van en
la foto; el argumento largo se queda para Threads).

No toca: combis de un partido (su tarjeta de escudos), verdes, rojos, escalera y pick del día (imagen de marca),
balances y resúmenes.
"""
import json
import re

from bot import RAIZ

MEDIA = RAIZ / "publicaciones" / "media"
CON_TARJETA = re.compile(r"-(pick-tip|pick-extra|cuotaza|combi-[a-z]+|combi|pick)(-|$)")   # 18/11 (Marcos: «algún pick de hoy también ha salido sin escudo»): TODAS las combis de Telegram   # 18/11: la combi del día también con foto
NO = re.compile(r"verde|rojo|balance|resumen|escalera|pick-seguro$|ganadores|marcador|exactos|lista|boleto|directo")
CUOTA = re.compile(r"@\s*(\d+[.,]\d+)")
MAX_NOMBRE = 20
MAX_SEGUIDAS = 3   # 13/11 (Marcos: «me gusta más con foto, pero no siempre: que el canal no esté solo con fotos»)
PATA = re.compile(r"\s*(🍀|[\U0001F1E6-\U0001F1FF]|🏴|\d+[.)] )")   # las patas empiezan por 🍀 o una bandera


def toca(p):
    pid = p.get("id", "")
    return bool(CON_TARJETA.search(pid)) and not NO.search(pid) and not p.get("tarjeta") and not p.get("verde_de")


def _pais(nombre):
    """Selección en español → país en inglés (para la bandera dibujada)."""
    import semana
    from combis_dia import nombre_es
    for k in semana.BANDERAS:
        if nombre.lower() in (k.lower(), nombre_es(k).lower()):
            return k
    return None


_ESCUDOS = None


def _sin_tildes(t):
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD", t) if unicodedata.category(c) != "Mn")


def escudo_club(nombre):
    """13/11 (Marcos: «sí» a poner el escudo de los clubes): ruta del escudo guardado (escudos.py) del equipo, buscando
    su nombre (en inglés o en español) en los partidos de hoy y los próximos."""
    global _ESCUDOS
    if _ESCUDOS is None:
        import json
        from pathlib import Path
        from combis_dia import nombre_es
        _ESCUDOS = {}
        pares = []
        try:
            for x in json.loads((RAIZ / "datos" / "fixtures_dia.json").read_text(encoding="utf-8")).get("partidos", []):
                pares += [(x.get("local"), x.get("logo_l")), (x.get("visitante"), x.get("logo_v"))]
        except Exception:
            pass
        for f in (RAIZ / "datos" / "proximos").glob("*.json"):
            try:
                t = (json.loads(f.read_text(encoding="utf-8")).get("partido") or {}).get("teams") or {}
                pares += [(t[k]["name"], t[k].get("logo")) for k in ("home", "away") if k in t]
            except Exception:
                continue
        for n, url in pares:
            if n and url:
                for clave in (n, nombre_es(n)):
                    _ESCUDOS.setdefault(_sin_tildes(clave.lower()), url)
                    # 18/11: «Häcken (fem.) marca» no encontraba «Häcken W» (la combi salió sin escudo)
                    _ESCUDOS.setdefault(_sin_tildes(re.sub(r"\s+(w|\(fem\.\))$", "", clave.lower())), url)
    n = _sin_tildes(nombre.lower())   # 14/11: «Almería» no encontraba «Almeria» (salía sin escudo)
    url = _ESCUDOS.get(n) or _ESCUDOS.get(re.sub(r"^(el|la|los|las) ", "", n))
    if not url:
        return ""
    from pathlib import Path
    ruta = MEDIA / "escudos" / Path(url).name
    if not ruta.exists():   # en el bot de GitHub hay red: se descarga y se guarda (imagenes.escudo)
        try:
            from imagenes import escudo
            escudo(url, nombre)
        except Exception:
            pass
    return str(ruta) if ruta.exists() else ""


def fila(pata, partido=None, partido_ok=False):
    """('Gana Suiza (Eslovenia – Suiza)', cuota) → {'nombre': 'Suiza', 'pick': 'GANA', …}."""
    t = re.sub(r"\s*\([^)]*\)\s*", " ", pata).strip()
    # 07/12 (Marcos: foto de la copia Hibernian–Rangers con «EL PARTIDO» en vez del partido): «… en el partido» es el
    # partido entero, no un equipo que se llame «el partido»; y la coma decimal como en el texto
    t = re.sub(r"\s+en (?:el|este) partido$", "", t, flags=re.I)
    t = re.sub(r"(?<=\d)\.(?=5\b)", ",", t)
    reglas = ((r"^(?:Gana )?(.+?)(?: gana)? por (\d+) o más goles$", lambda m: f"GANA DE {m.group(2)}+"),   # 16/11: hándicap
              (r"^(.+?) gana alguna (?:de las dos )?partes?$", lambda m: "GANA UNA PARTE"),
              (r"^Gana (?:el |la |los |las )?(.+)$", lambda m: "GANA"),
              (r"^(.+?) gana$", lambda m: "GANA"),
              (r"^(.+?) marca (\d+) o más$", lambda m: f"{m.group(2)}+ GOLES"),
              (r"^(.+?) marca$", lambda m: "MARCA"),
              (r"^(.+?) (?:marca o asiste|anotará o asistirá)$", lambda m: "GOL O ASIST."),
              (r"^(.+?) no pierde$", lambda m: "NO PIERDE"),
              (r"^(.+?) más de (\d+[,.]5) remates(?: totales)?$", lambda m: f"+{m.group(2)} REMATES"),
              (r"^(.+?) más de (\d+[,.]5) córners$", lambda m: f"+{m.group(2)} CÓRNERS"),
              (r"^(.+?) no marca (\d+)$", lambda m: f"NO MARCA {m.group(2)}"),
              (r"^(.+?) (?:más de (\d+[,.]5) goles|marca 2 o más)$", lambda m: f"+{m.group(2) or '1,5'} GOLES"))
    if re.search(r"crear apuesta", pata, re.I) and not partido_ok:
        return None   # se trata en filas(): una fila por condición
    nom = "Partido"   # 14/11: condiciones del partido entero (el partido va abajo, en la cinta)
    for patron, pick in ((r"^(?:Partido )?más de (\d+[,.]5) (goles|córners|tarjetas)$", lambda m: f"+{m.group(1)} {m.group(2).upper()}"),
                         (r"^(?:Partido )?(?:hay )?gol en la 1ª parte$", lambda m: "GOL 1ª PARTE"),
                         (r"^(?:Partido )?ambos marcan$", lambda m: "AMBOS MARCAN")):
        m = re.match(patron, t, re.I)
        if m:
            r = {"nombre": nom, "pick": pick(m), "pais": None, "bandera": "⚽", "seleccion": False, "escudo": ""}
            return con_equipos(r, partido) if partido and " – " in str(partido) else r   # 07/12: con sus 2 escudos
    for patron, pick, n in ((r"^Menos de (\d+[,.]5) (goles|córners|tarjetas) en la 1ª parte del? (.+)$",
                             lambda m: f"-{m.group(1)} {m.group(2).upper()} 1ªP", 3),
                            (r"^Más de (\d+[,.]5) (goles|córners|tarjetas) en la ([12])ª parte del? (.+)$",   # 18/11: también la 2ª
                             lambda m: f"+{m.group(1)} {m.group(2).upper()} {m.group(3)}ªP", 4),
                            (r"^Menos de (\d+[,.]5) (goles|córners|tarjetas) en (?:el )?(.+)$",
                             lambda m: f"-{m.group(1)} {m.group(2).upper()}", 3),
                            (r"^Más de (\d+(?:[,.]5)?) (remates a puerta|goles|córners|tarjetas|remates) en (.+)$",
                             lambda m: f"+{m.group(1)} {m.group(2).upper().replace('REMATES A PUERTA', 'A PUERTA')}", 3),
                            (r"^Ambos marcan en (.+)$", lambda m: "AMBOS MARCAN", 1)):
        m = re.match(patron, t, re.I)
        if m:
            p = re.sub(r"\s*–\s*", " – ", re.sub(r" Sub-(\d\d)", r" S\1", m.group(n)))
            r = {"nombre": p if len(p) <= 26 else p[:25].rstrip() + "…", "pick": pick(m), "pais": None,
                 "bandera": "⚽", "seleccion": False, "escudo": ""}
            if " – " in p:   # 16/11 (Marcos: «banderas o escudos siempre»): las 2 banderas/escudos del partido
                c = con_equipos(dict(r, nombre="Partido"), p)
                if c.get("pais2") or c.get("escudo2"):
                    return c
            return r
    for patron, pick in reglas:
        m = re.match(patron, t, re.I)
        if m and len(m.group(1)) <= MAX_NOMBRE:
            nombre = m.group(1).strip()
            pais = _pais(nombre)
            import semana
            return {"nombre": nombre, "pick": pick(m), "pais": pais, "bandera": semana.BANDERAS.get(pais, "⚽"),
                    "seleccion": bool(pais), "escudo": "" if pais else escudo_club(nombre)}
    c = CUOTA.search(pata)
    # 16/11 (Marcos: «banderas o escudos siempre»): si no se entiende el pick, al menos la bandera del partido
    eq = con_equipos({"nombre": "Partido"}, partido) if partido and " – " in str(partido) else {}
    corto = t if len(t) <= 40 else t[:39].rstrip() + "…"   # 13/11 (Marcos): el pick tiene que verse en la foto
    r = {"nombre": corto, "pick": f"@{c.group(1)}" if c else "✓", "pais": None, "bandera": "⚽", "seleccion": False,
         "escudo": ""}
    for k in ("pais", "bandera", "seleccion", "escudo", "pais2", "escudo2"):
        if eq.get(k):
            r[k] = eq[k]
    return r


def condiciones(pata):
    """«Serbia más de 6,5 remates y más de 1,5 goles en el partido (Crear apuesta)» → cada condición."""
    t = re.sub(r"\s*\((?:[^)]*Crear apuesta[^)]*)\)\s*", "", pata, flags=re.I).strip()
    t = re.sub(r"\s+en (?:el )?[A-ZÁÉÍÓÚ][^–]*?\s*–\s*[^,]+$", "", t)   # 14/11: «… en Noruega–Gales» (el partido va abajo)
    # 14/11: también «y gol en la 1ª parte», «y ambos marcan» (antes iba todo en una fila cortada y con «✓»)
    partes = [x.strip(" .") for x in re.split(r",\s+|\s+y\s+(?=[a-záéíóú]*\s*(?:más|menos|gana|no |marca|gol |ambos|[A-ZÁÉÍÓÚ]))", t) if x.strip()]
    sujeto = None
    out = []
    for x in partes:
        m = re.match(r"^([A-ZÁÉÍÓÚ][\wÁÉÍÓÚáéíóúñ]+(?: [A-ZÁÉÍÓÚ][\wáéíóúñ]+)?) ", x)
        if m and not re.match(r"^(Más|Menos|Ambos|Gana)\b", x):
            sujeto = m.group(1)
        elif re.match(r"^más de \d+[,.]5 goles", x, re.I):
            x = "Partido " + x[0].lower() + x[1:]
        elif sujeto and re.match(r"^(más|menos|gana|marca|no )", x, re.I):
            x = f"{sujeto} {x}"
        out.append(re.sub(r" en el partido$", "", x))
    return out


def con_equipos(r, partido):
    """16/11 (Marcos: «banderas o escudos siempre»): una fila del partido entero lleva las 2 banderas (selecciones)
    o los 2 escudos (clubes) del partido, en vez de «PARTIDO» solo."""
    eq = [x.strip() for x in re.split(r"\s*[–-]\s*", partido, maxsplit=1)]
    if len(eq) != 2:
        return r
    pl, pv = _pais(eq[0]), _pais(eq[1])
    if pl and pv:
        import semana
        r.update(pais=pl, pais2=pv, seleccion=True, bandera=semana.BANDERAS.get(pl, "⚽"))
    else:
        el, ev = escudo_club(eq[0]), escudo_club(eq[1])
        if el and ev:
            r.update(escudo=el, escudo2=ev)
    return r


def filas(ps, partido=None):
    out = []
    for x in ps:
        if re.search(r"crear apuesta", x, re.I):
            m = re.search(r"\sen (?:el )?([A-ZÁÉÍÓÚ][^–(]*?\s*–\s*[^(,]+?)(?:\s*\(|$)", x)
            pn = re.sub(r"\s*–\s*", " – ", m.group(1).strip()) if m else partido
            for c in condiciones(x):
                r = fila(c, partido=pn, partido_ok=True)
                if r and r.get("nombre") == "Partido" and pn:
                    con_equipos(r, pn)
                out.append(r)
        else:
            out.append(fila(x, partido))
    return out[:8]


def patas(texto):
    """Las líneas de pata (con @cuota) del texto, sin el emoji del principio ni la cuota."""
    out = []
    for l in texto.splitlines():
        if re.match(r"^\W*cuota\b", l, re.I):   # 13/12: «🍀 Cuota total @1,70» no es una pata (la doble no tenía foto y caducó)
            continue
        if CUOTA.search(l) and PATA.match(l):
            limpio = re.sub(r"^[^\wÀ-ÿ¡¿]+", "", CUOTA.sub("", l)).strip(" ·-")
            if "→" in limpio:   # 13/12: «Mainz – Friburgo · 15:30 → Gol en la 1.ª parte»: el partido ya va en los escudos
                limpio = limpio.split("→", 1)[1].strip()
            if limpio:
                out.append(limpio)
    return out


PATA_SIN_CUOTA = re.compile(r"\s*(⚽|🏆|🛡️|🛡|🎯|🚩|🔥|🟨|🅰️|✅)\s*")


def patas_sin_cuota(texto):
    """18/11: las combis de Telegram escriben las patas sin su @cuota («🏆 Gana el Real Madrid (fem.) · vs Inter · 18:45»)
    y salían sin foto. Líneas que empiezan por el emoji de un mercado, sin la línea del partido («Israel – Austria · hoy»)."""
    out = []
    for l in texto.splitlines():
        if PATA_SIN_CUOTA.match(l) and " – " not in l and not re.search(r"cuota|por qué", l, re.I):
            limpio = re.sub(r"^[^\wÀ-ÿ¡¿]+", "", l).split(" · ")[0].strip(" ·-")   # «· vs Inter · 18:45» fuera
            if limpio:
                out.append(limpio)
    return out


def _ruta_escudo(url, nombre):
    """Ruta local del escudo (lo que pinta la tarjeta); se descarga si falta."""
    if not url:
        return ""
    from pathlib import Path
    ruta = MEDIA / "escudos" / Path(url).name
    if not ruta.exists():
        try:
            from imagenes import escudo
            escudo(url, nombre)
        except Exception:
            pass
    return str(ruta) if ruta.exists() else ""


def escudos_por_sel(fs, sels):
    """20/11 (Marcos: «siempre revisa» los escudos): si una fila no trae escudo ni bandera («Oporto marca 3 o más vs
    Paredes», «Bayern Múnich gana…»), se coge del partido de su «sel»: el escudo del equipo del pick (el local si el
    mercado es de los dos) y, si es del partido entero, los dos."""
    if not sels or len(sels) != len(fs):
        return fs
    out = []
    for f, s in zip(fs, sels):
        if f and not (f.get("escudo") or f.get("pais")):
            try:
                fid, mercado, opcion = str(s).split("|", 2)
                j = json.load(open(RAIZ / "datos" / "proximos" / f"{fid}.json", encoding="utf-8"))
                t = j["partido"]["teams"]
                fuera = "Away" in mercado or opcion.startswith("Away") or opcion == "Draw/Away"
                eq, otro = (t["away"], t["home"]) if fuera else (t["home"], t["away"])
                f = dict(f, escudo=_ruta_escudo(eq.get("logo"), eq.get("name")))
                if re.search(r"Both Teams|Goals Over|Total Corners|^Corners", mercado):
                    f["escudo2"] = _ruta_escudo(otro.get("logo"), otro.get("name"))
            except Exception:
                pass
        out.append(f)
    return out


def titulo(p, texto):
    pid = p["id"]
    m = re.search(r"Cuota\s*@?\s*(\d+[.,]\d+)", texto) or (CUOTA.search(texto) if len(patas(texto)) == 1 else None)
    cuota = f" · @{m.group(1).replace('.', ',')}" if m else ""
    crear = any(re.search(r"crear apuesta", x, re.I) for x in patas(texto))
    nombre = ("CREAR APUESTA" if crear else "CUOTAZA" if "cuotaza" in pid else "COMBI DE LA NOCHE" if "noche" in pid
              else "COMBINADA" if "combi" in pid else "PICK")
    return nombre + cuota


def lema(texto):
    m = re.search(r"(?:hoy|mañana|\d\d/\d\d)?\s*(\d{1,2}:\d\d)", texto)
    return f"HOY {m.group(1)}" if m and re.search(r"\bhoy\b|esta noche", texto, re.I) else (m.group(1) if m else None)


def texto_corto(texto):
    """Lo que va debajo de la foto: sin partido/hora (ya están en la foto). El porqué (👨‍💻, 🧠) SIEMPRE se queda."""
    fuera = re.compile(r"^\s*(⚽|⏰|🕘|🕗|🕙)")   # 16/11 (Marcos: «en Telegram tiene que haber explicación»): el 👨‍💻 se queda
    lineas = [l for l in texto.splitlines() if not fuera.match(l)]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lineas)).strip()


def racha_fotos(todos):
    """Cuántos de los últimos posts del canal salieron seguidos con foto."""
    hechos = sorted((p for p in todos or [] if p.get("enviado") and p.get("mensaje_id")), key=lambda p: p["enviado"])
    n = 0
    for p in reversed(hechos):
        if not (p.get("foto") or p.get("foto_tg")):
            break
        n += 1
    return n


def liga_de(p, texto):
    """Id de la competición (para su logo, Marcos 13/11: «acuérdate de poner el logo de la competición»).
    Por los partidos del post (sel) o por los nombres de los equipos del texto; si hay varias, ninguna."""
    import json
    from combis_dia import nombre_es
    ligas = set()
    fids = {s.split("|")[0] for s in p.get("sel") or []}
    nombres = re.findall(r"(?:⚽\s*|\()([^()·\n]+?)\s*[–-]\s*([^()·\n]+?)\s*(?:·|\))", texto)
    for f in (RAIZ / "datos" / "proximos").glob("*.json"):
        try:
            d = json.loads(f.read_text(encoding="utf-8")).get("partido") or {}
        except Exception:
            continue
        if not d.get("league"):
            continue
        if f.stem in fids:
            ligas.add(d["league"]["id"])
            continue
        h, a = d["teams"]["home"]["name"], d["teams"]["away"]["name"]
        for l, v in nombres:
            if {l.strip().lower(), v.strip().lower()} <= {h.lower(), a.lower(), nombre_es(h).lower(), nombre_es(a).lower()}:
                ligas.add(d["league"]["id"])
    return ligas.pop() if len(ligas) == 1 else None


def hora_partidos(p):
    """«HOY 20:45» con la hora del primer partido del post (por su sel), si el texto no la dice."""
    import json
    from datetime import datetime
    from bot import MADRID
    horas = []
    for s_ in p.get("sel") or []:
        f = RAIZ / "datos" / "proximos" / f"{s_.split('|')[0]}.json"
        try:
            d = json.loads(f.read_text(encoding="utf-8"))["partido"]["fixture"]["date"]
            horas.append(datetime.fromisoformat(d).astimezone(MADRID))
        except Exception:
            continue
    if not horas:
        return None
    h = min(horas)
    hoy = (p.get("fecha") or "")[:10] == h.strftime("%Y-%m-%d")
    return f"{'HOY ' if hoy else ''}{h:%H:%M}"


def hacer(p, texto, todos=None):
    """Ruta (relativa a RAIZ) de la tarjeta de Telegram, o None si no toca o no se puede (sin Chromium: sale en texto).
    Tras MAX_SEGUIDAS posts con foto seguidos, el siguiente sale en texto (mezcla de fotos y texto)."""
    from nombres import espanol   # 15/11: países en español y sin «el» delante
    texto = espanol(texto)
    # 16/11 (Marcos: «acuérdate de poner las banderas o los escudos siempre»): los picks y las copias, siempre con foto
    siempre = re.search(r"-(pick|combi)-|-combi$", p.get("id", "")) or p.get("origen") == "tipster"   # 18/11: las combis también
    if not toca(p) or (racha_fotos(todos) >= MAX_SEGUIDAS and not siempre):
        return None
    ps = patas(texto) or patas_sin_cuota(texto.split("🧠 Por qué")[0])
    if not ps or len(ps) > 8:
        return None
    out = MEDIA / f"{p['id']}.tg.jpg"
    if not out.exists():
        try:
            import ganadores_img as G
            MEDIA.mkdir(parents=True, exist_ok=True)
            m = re.search(r"⚽\s*(.+?)\s*·", texto)
            crear = any(re.search(r"crear apuesta", x, re.I) for x in ps)
            lem = lema(texto) or hora_partidos(p)
            fs = filas(ps, m.group(1) if m else None)
            fs = escudos_por_sel(fs, p.get("sel") or [])
            if p.get("sel") and any(f and not (f.get("escudo") or f.get("pais")) for f in fs):
                print("tarjeta_tg: fila sin escudo/bandera →", p.get("id"))   # 20/11: sin escudos no hay foto (y el post no sale)
                return None
            varios = len({str(x).split("|")[0] for x in p.get("sel") or []}) > 1
            if varios:   # 19/11: combi de varios partidos → ni «PARTIDO» en cada fila ni la cinta con el 1º partido
                fs = [dict(f, nombre="") if f and f.get("nombre") == "Partido" else f for f in fs]
            if (crear or any(f and f.get("nombre") == "Partido" for f in fs)) and m and not varios:   # el partido abajo, con la hora
                lem = f"{m.group(1).upper()} · {lem}" if lem else m.group(1).upper()
            lid = liga_de(p, texto)
            G.generar(fs, titulo(p, texto), out, "estadio", lema=lem,
                      liga=G.logo_liga(lid) if lid else None)
        except Exception as e:
            print(f"Tarjeta de Telegram de {p['id']}: {e}")
            return None
    return str(out.relative_to(RAIZ))
