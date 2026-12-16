"""16/11 (Marcos): «En Threads quiero contenido constantemente, a todas horas, hasta de madrugada: de día cada media
hora, de madrugada cada hora… Inventa un montón de cosas diferentes: combi por 50, por 500, por 1000, una combi de
solo tiros de un partido… Los jugadores que más suelen jugar los puedes meter aunque no haya alineaciones. Solo para
Threads e Instagram. Nada de un pick solo con explicación: combinadas, texto, muchas cosas, fotos con muchos escudos.
De vez en cuando el canal de Telegram debajo».

Arma el plan de posts «locos» del día para Threads (solo texto, sin porqué):
- Huecos: cada 30 min de 09:00 a 01:00 y cada 60 min de 01:00 a 09:00 (HUECOS), saltando los que ya tienen post.
- Tipos que van rotando (TIPOS): combis por 50 / 100 / 500 / 1000, tiros de un partido (jugadores habituales, sin
  esperar alineaciones), listas del día (ambos marcan, goles, córners, favoritos), «la de los favoritos»…
- Patas: de bet365, las más probables (probabilidad sin margen), de partidos que empiecen después del post; nada a
  favor de un equipo que no se juega nada contra uno que sí (que_se_juegan); nada de «más goles» en partidos de
  selecciones flojos de goles (combis_dia.partido_flojo_de_goles).
- Cada 4 posts, el enlace del Telegram en el primer comentario (enlace_telegram).

`python3 threads_locas.py 2026-11-16` enseña el plan sin tocar nada; con --guardar lo mete en publicaciones/auto.json.
"""
import hashlib
import json
import math
import re
import sys
from datetime import datetime, timedelta
from pathlib import Path

RAIZ = Path(__file__).parent
PUB = RAIZ / "publicaciones"
DATOS = RAIZ / "datos"
DIA_INI, DIA_FIN = 9, 1          # de 09:00 a 01:00 cada 30 min; de 01:00 a 09:00 cada hora
HUECO_DIA, HUECO_NOCHE = 30, 60   # 07/12: otra vez cada media hora (Marcos)
MARGEN_INICIO = 15               # el partido tiene que empezar al menos 15 min después del post
MIN_PATA, MAX_PATA = 1.40, 9.0   # 16/11 (Marcos): en Threads e Instagram, patas de 1,40 a 9 (el tope de 1,80 es para Telegram)
ENLACE_CADA = 4
CUOTAS_LOCAS = (50, 100, 500, 1000)

# mercado de bet365 → (opciones que valen, familia)
MERCADOS = {
    "Match Winner": (("Home", "Away"), "gana"),
    "Double Chance": (("Home/Draw", "Draw/Away"), "doble"),
    "Goals Over/Under": (("Over 0.5", "Over 1.5", "Over 2.5", "Under 3.5", "Under 4.5"), "goles"),
    "Both Teams Score": (("Yes",), "ambos"),
    "Total - Home": (("Over 0.5", "Over 1.5"), "marca"),
    "Total - Away": (("Over 0.5", "Over 1.5"), "marca"),
    "Corners Over Under": (None, "corners"),
    "Corners 1x2": (("Home", "Away"), "corners"),
    "Home Corners Over/Under": (None, "corners"),
    "Away Corners Over/Under": (None, "corners"),
    "Cards Over/Under": (None, "tarjetas"),
    "To Win Either Half": (("Home", "Away"), "gana"),
    # 18/11 (Marcos: «en Threads no solo tiros y córners, tiene que haber más cosas»)
    "First Half Winner": (("Home", "Away"), "descanso"),
    "Win Both Halves": (("Home", "Away"), "gana"),
    "To Score In Both Halves By Teams": (("Home", "Away"), "marca"),
    "Results/Both Teams Score": (("Home/Yes", "Away/Yes"), "gana"),
    "Goals Over/Under First Half": (("Over 0.5", "Over 1.5"), "goles1"),
    "Goals Over/Under - Second Half": (("Over 0.5", "Over 1.5"), "goles2"),
    "Anytime Goal Scorer": (None, "goleador"),
}
JUGADORES = ("Home Player Shots", "Away Player Shots", "Player Shots", "Player Shots On Target",
             "Home Player Shots On Target", "Away Player Shots On Target", "Player Fouls Committed")


def leer(f, defecto=None):
    try:
        return json.loads(Path(f).read_text(encoding="utf-8"))
    except Exception:
        return defecto


def coma(x):
    return f"{x:.2f}".replace(".", ",") if x < 100 else f"{x:,.0f}".replace(",", ".")


def _prob(cuotas, mercado, opcion, cuota):
    """Probabilidad sin margen (con el par del mercado si lo hay)."""
    ops = {str(o): float(c) for o, c in cuotas.get(mercado) or [] if c}
    m = re.match(r"(Over|Under) (\d+(?:\.\d+)?)", str(opcion))
    if m:
        otro = f"{'Under' if m.group(1) == 'Over' else 'Over'} {m.group(2)}"
        if otro in ops:
            return (1 / cuota) / (1 / cuota + 1 / ops[otro])
    if mercado in ("Match Winner", "Corners 1x2") and len(ops) >= 3:
        return (1 / cuota) / sum(1 / c for c in ops.values())
    if mercado == "Both Teams Score" and len(ops) == 2:
        return (1 / cuota) / sum(1 / c for c in ops.values())
    return 1 / cuota / 1.06   # margen típico


def patas_partido(ex):
    """Patas posibles de un partido (de bet365), cada una con su probabilidad sin margen."""
    import combis_dia as C
    from nombres import espanol
    import picks as P
    pa = ex["partido"]
    cuotas = ex.get("cuotas") or {}
    loc, vis = pa["teams"]["home"]["name"], pa["teams"]["away"]["name"]
    flojo = C.partido_flojo_de_goles(ex)
    out = []
    for mercado, (validas, fam) in MERCADOS.items():
        for o, c in cuotas.get(mercado) or []:
            try:
                c = float(c)
            except (TypeError, ValueError):
                continue
            if not (MIN_PATA <= c <= MAX_PATA) or (validas and str(o) not in validas):
                continue
            if P.excluido(mercado, str(o)):   # los mercados prohibidos de siempre (unders, más de 2,5…)
                continue
            if validas is None and mercado != "Anytime Goal Scorer" and not str(o).startswith(("Over", "Under")):
                continue
            if mercado == "Anytime Goal Scorer" and c > 3.5:   # goleadores: solo los que bet365 ve claros
                continue
            p = {"partido_id": pa["fixture"]["id"], "mercado": mercado, "opcion": str(o), "cuota": c, "familia": fam}
            if flojo and C.es_mas_goles(p):
                continue
            if C.gana_sin_motivo(ex, p):
                continue
            try:
                t = P.texto_pick(mercado, o, loc, vis)
            except Exception:
                continue
            p.update(texto=espanol(C.texto_es(t, loc, vis)), prob=_prob(cuotas, mercado, o, c))
            out.append(p)
    # tiros de los jugadores que da bet365 en el partido (los que suelen jugar), 2+ tiros
    for mercado in ("Home Player Shots", "Away Player Shots"):
        for o, c in cuotas.get(mercado) or []:
            try:
                nombre, n = str(o).rsplit(" - ", 1)
                n, c = int(float(n)), float(c)
            except (TypeError, ValueError):
                continue
            if n >= 2 and MIN_PATA <= c <= 3.5:
                fr = frec_tiros(pa["fixture"]["id"], mercado, nombre.strip(), n)   # 23/11: lo que tira de verdad
                if fr is None or fr < TIROS_MIN_FREC:
                    continue
                out.append({"partido_id": pa["fixture"]["id"], "mercado": mercado, "opcion": str(o), "cuota": c,
                            "familia": "jugador", "texto": f"{nombre.strip()}: {n}+ tiros",
                            "prob": round((fr + 1 / c / 1.07) / 2, 3)})
    # jugadores habituales (titulares en 5 de los últimos 8), sin esperar a las alineaciones
    try:
        for j in C.jugadores_estrella(pa["fixture"]["id"]):
            if MIN_PATA <= float(j["cuota"]) <= MAX_PATA:
                out.append({"partido_id": pa["fixture"]["id"], "mercado": j["mercado"], "opcion": str(j["opcion"]),
                            "cuota": float(j["cuota"]), "familia": "jugador", "texto": j["texto"],
                            "prob": min(0.92, j.get("prob_aprendida") or j.get("frecuencia") or 1 / float(j["cuota"]))})
    except Exception as e:
        print("jugadores:", str(e)[:100])
    ya, sin_rep = set(), []
    for p in sorted(out, key=lambda p: -p["prob"]):
        k = (p["mercado"], p["opcion"])
        if k not in ya:
            ya.add(k)
            sin_rep.append(p)
    return sin_rep


def partidos_del_dia(dia):
    from bot import EXTRA, MADRID
    salida = []
    for f in EXTRA.glob("*.json"):
        ex = leer(f) or {}
        pa = ex.get("partido")
        if not pa or pa["fixture"]["status"]["short"] not in ("NS", "TBD"):
            continue
        import combis_dia as C
        if C.fuera_por_dia_bueno(pa):   # 16/11: día bueno → nada de Segunda ni partidos menores (Albacete–Celta II)
            continue
        ini = datetime.fromisoformat(pa["fixture"]["date"]).astimezone(MADRID)
        if ini.strftime("%Y-%m-%d") != dia:
            continue
        patas = [x for x in patas_partido(ex) if respaldado(pa["fixture"]["id"], x["mercado"], x["opcion"])]   # 23/11
        if patas:
            from nombres import espanol
            fem = lambda n: re.sub(r" W$", " (fem.)", espanol(n))   # 18/11: «Häcken W» → «Häcken (fem.)»
            salida.append({"fid": pa["fixture"]["id"], "ini": ini, "local": fem(pa["teams"]["home"]["name"]),
                           "local_en": pa["teams"]["home"]["name"], "visitante_en": pa["teams"]["away"]["name"],
                           "visitante": fem(pa["teams"]["away"]["name"]), "liga": pa["league"]["name"],
                           "patas": patas})
    return sorted(salida, key=lambda x: x["ini"])


def huecos(dia, desde, lleno=False):
    """Horas de post del día (desde «desde»): cada 30 min de día (20 si el día va lleno), cada hora de madrugada."""
    from bot import MADRID
    t = datetime.fromisoformat(dia).replace(tzinfo=MADRID)
    fin = t + timedelta(days=1, hours=DIA_FIN)
    out = []
    while t < fin:
        noche = DIA_FIN <= t.hour < DIA_INI
        if t >= desde:   # 07/12: también de madrugada, cada hora, como antes (Marcos)
            out.append(t)
        t += timedelta(minutes=HUECO_NOCHE if noche else HUECO_DIA_LLENO if lleno else HUECO_DIA)
    return out


EXTRA_BANDERAS = {"FYR Macedonia": "🇲🇰", "North Macedonia": "🇲🇰", "Gibraltar": "🇬🇮", "Liechtenstein": "🇱🇮",
                  "Luxembourg": "🇱🇺", "Moldova": "🇲🇩", "Faroe Islands": "🇫🇴", "Estonia": "🇪🇪", "Malta": "🇲🇹"}


def _bandera(eq):
    if eq in EXTRA_BANDERAS:
        return EXTRA_BANDERAS[eq]
    try:
        from combis_personales import bandera
        return bandera(eq)
    except Exception:
        return "⚽"


# 19/11 (Marcos: «siempre me pones los mismos emojis… añade los que me has propuesto»): la línea del partido con la
# bandera de la liga (no ⚽), un emoji que cambia para cada tipo de apuesta, cabeceras variadas y ✅ en las patas un post
# sí y otro no («que lo haga una vez sí y otra no»).
BANDERA_LIGA = ((r"Premier|Championship|FA Cup|EFL|WSL|England", "🏴\U000E0067\U000E0062\U000E0065\U000E006E\U000E0067\U000E007F"),
                (r"La Liga|Segunda|Copa del Rey|Primera|Liga F|Spain", "🇪🇸"),
                (r"Serie A|Serie B|Coppa|Italy", "🇮🇹"), (r"Bundesliga|DFB|Germany", "🇩🇪"),
                (r"Ligue 1|Ligue 2|Coupe|France", "🇫🇷"), (r"Primeira|Portugal", "🇵🇹"), (r"Eredivisie|Netherlands", "🇳🇱"))
EMOJIS = {"gana": ["🏆", "👑", "💪", "🥇", "⚡", "🦁"], "doble": ["🛡️", "🧱", "🔒", "🤝", "⚖️"],
          "marca": ["⚽", "🎯", "💥", "🥅", "🚀", "☄️"], "ambos": ["⚽", "🔁", "↔️", "🎭", "⚔️"],
          "goles": ["🔥", "🌋", "💣", "📈", "⏱️"], "tiros": ["🎯", "🔫", "💨", "🏹", "🎳"],
          "corners": ["🚩", "📐", "🏳️", "🌀"]}
CABECERAS = ((r"TAPADOS", ["🐶", "🕵️", "🫣", "🃏"]), (r"DUELO", ["⚔️", "🥊", "🤺"]), (r"TODO A LAS", ["⏰", "⏳", "🕘"]),
             (r"EMPATES", ["🤝", "⚖️", "😮‍💨"]), (r"GANA Y AMBOS", ["⚽🏆", "👑⚽", "💥🏆"]), (r"FAVORIT", ["👑", "💎", "🧊"]),
             (r"COPA|SUSTO", ["😱", "🌪️", "🪃"]), (r"x\d|POR \d|CENTENARIA|MILLONARIA|LOCURA", ["🤑💸", "🎰", "💰🚀", "🧨", "🤑"]),
             (r"^🔥 COMBI ", ["🔥", "💥", "⚡", "🚨"]))
MARCAS = "🏆|🛡️|🛡|⚽|🎯|🔥|🚩|🤝|🦵|🍀"


def es_fem(pt):
    """16/12 tarde (Threads, norma 7): partido femenino."""
    return "(fem.)" in (pt.get("local") or "") or str(pt.get("local_en", "")).endswith(" W") or "Women" in (pt.get("liga") or "")


def sin_fem(n):
    return re.sub(r"\s*\((?:fem|FEM)\.\)|\s+W$", "", n or "").strip()


def _bandera_pt(pt):
    b = _bandera(sin_fem(pt["local_en"]) if es_fem(pt) else pt["local_en"])
    if b != "⚽":
        return b
    for rx, f in BANDERA_LIGA:
        if re.search(rx, pt.get("liga") or ""):
            return f
    return "🆚"


def _clase(t):
    n = t.lower()
    for rx, c in ((r"tiro|remate", "tiros"), (r"c[oó]rner", "corners"), (r"ambos marcan", "ambos"), (r"o empate|no pierde", "doble"),
                  (r"\bgana\b", "gana"), (r"m[aá]s de \d|goles|parte", "goles"), (r"\bmarca\b", "marca")):
        if re.search(rx, n):
            return c
    return None


def _elige(lista, clave):
    return lista[int(hashlib.sha1(clave.encode()).hexdigest(), 16) % len(lista)]


def vestir(texto, semilla, ticks):
    """Emojis variados (por tipo de apuesta y cabecera) y, si «ticks», ✅ delante de cada pata."""
    lineas = texto.split("\n")
    t0 = lineas[0]
    for rx, opciones in CABECERAS:
        if re.search(rx, t0):
            e = _elige(opciones, semilla + "cab")
            limpio = re.sub(r"^[^\w¿¡]+|[^\w)?!.,€]+$", "", t0).strip()
            lineas[0] = f"{e} {limpio} {e}"
            break

    def cambia(m):
        pre, emo, resto = m.group(1), m.group(2), m.group(3)
        c = _clase(resto)
        nuevo = _elige(EMOJIS[c], semilla + c) if c else emo   # el mismo dentro del post, cambia entre posts
        return f"{pre}{'✅ ' if ticks else ''}{nuevo} {resto}"
    patron = re.compile(r"(^|➜ | · )(" + MARCAS + r")\ufe0f? ([^·➜\n]+?)(?=$| · )")
    patron_flecha = re.compile(r"(➜ )(" + MARCAS + r")\ufe0f? ([^·➜\n]+?)(?=$| · )")
    for i in range(1, len(lineas)):
        l = lineas[i]
        if re.search(r"CUOTA|¿|¡|Si sale|Todo se decide|Sin alineaciones|Para valientes|Goles y victoria", l):
            continue   # ni la cuota ni el cierre
        if re.match(r"^⚽ [^➜·]+?[–-][^➜·]+? \d{1,2}:\d\d$", l):   # la línea del partido nunca con ⚽ (se confundía con las patas)
            lineas[i] = "🆚" + l[1:]
            continue
        lineas[i] = (patron_flecha if "➜" in l else patron).sub(cambia, l)
    # 16/12 tarde (Threads, norma 6): todo en palabras: «2+ tiros» → «2 o más tiros», «marca 2+» → «marca 2 o más»
    lineas = [re.sub(r"(?<![\d,])(\d+)\+(?=\s|$)", r"\1 o más", l) for l in lineas]
    if not ticks:   # 15/12 (Marcos: «que no ponga ticks verdes en todas»): sin ✅, las patas van con ➡️
        lineas = [("➡️ " + l[2:]) if l.startswith("✅ ") else l for l in lineas]
    return "\n".join(lineas)


def _corto(pt, p):
    """«Ambos marcan en Alemania–Países Bajos» → «Ambos marcan» (ya va debajo del partido)."""
    return re.sub(r"\s+en\s+" + re.escape(pt["local"]) + r"\s*[–-]\s*" + re.escape(pt["visitante"]) + r"\s*$", "", p["texto"])


def _linea(partido, p):
    from estilo_threads import emoji_pick
    t = _corto(partido, p)
    e = "🦵" if "falta" in t.lower() else emoji_pick(t)
    return f"{e} {t}"


# 07/12 (Marcos: «no se sabe ni qué es de fútbol… solo emojis y texto en 2 líneas… bandera, el nombre del equipo con
# mayúsculas… todo con orden, en líneas, bien separadito»; aprobado el ejemplo «Así perfecto»): cada partido es un
# bloque: «🇪🇸 SEVILLA – MÁLAGA · 21:00», debajo una pata por línea con ✅ (sin emoji por pata ni el partido repetido)
# y una línea en blanco entre partidos.
NOMBRE_CORTO = {"dinamo bucuresti": "Dinamo", "fcsb": "FCSB", "uniao de leiria": "Leiria", "união de leiria": "Leiria",
                "sepsi osk sfantu gheorghe": "Sepsi", "corvinul hunedoara": "Corvinul", "malaga": "Málaga",
                "cadiz": "Cádiz", "cordoba": "Córdoba", "almeria": "Almería", "atletico madrid": "Atlético",
                "deportivo la coruna": "Deportivo", "manchester city": "Man. City", "manchester united": "Man. United",
                "borussia dortmund": "Dortmund", "bayer leverkusen": "Leverkusen", "paris saint germain": "PSG",
                "nottingham forest": "Nott. Forest", "wolverhampton wanderers": "Wolves", "borussia monchengladbach": "M'gladbach",
                "oţelul": "Oțelul", "otelul": "Oțelul", "athletic club": "Athletic", "real sociedad": "Real Sociedad",
                "rayo vallecano": "Rayo", "sporting cp": "Sporting", "union berlin": "Unión Berlín"}


def nombre_corto(eq):
    try:
        from combis_dia import nombre_es
        eq = nombre_es(eq)
    except Exception:
        pass
    k = eq.lower().strip()
    if k in NOMBRE_CORTO:
        return NOMBRE_CORTO[k]
    if len(eq) > 16:   # «Sepsi OSK Sfantu Gheorghe» → la palabra más larga con sentido
        for w in eq.split():
            if len(w) >= 4 and w.upper() not in {"REAL", "CLUB", "SPORT", "UNIÃO", "UNIAO", "ATHLETIC", "SPORTING"}:
                return w
    return eq


def nombre_partido(pt):
    """«🇮🇹 ROMA – REAL MADRID (FEM.)» (16/12 tarde, Threads norma 7: en los femeninos nombre completo, bandera y
    (FEM.) al final; antes salía «🆚 PARIS – JUVENTUS (FEM.)» o «⭐ Inter (fem.)»)."""
    if es_fem(pt):
        try:
            from combis_dia import nombre_es
        except Exception:
            nombre_es = lambda x: x
        L, V = (sin_fem(nombre_es(sin_fem(pt[k + "_en"]))) or sin_fem(pt[k]) for k in ("local", "visitante"))
        L, V = (NOMBRE_COMPLETO_FEM.get(x.lower(), x) for x in (L, V))
        b = _bandera_pt(pt)
        return f"{b if b != '🆚' else _bandera(V)} {L.upper()} – {V.upper()} (FEM.)"
    return f"{_bandera_pt(pt)} {nombre_corto(pt['local']).upper()} – {nombre_corto(pt['visitante']).upper()}"


NOMBRE_COMPLETO_FEM = {"paris saint germain": "PSG", "paris saint-germain": "PSG", "manchester city": "Manchester City",
                       "manchester united": "Manchester United", "fk austria wien": "Austria de Viena",
                       "austria wien": "Austria de Viena", "inter": "Inter", "inter milano": "Inter"}


def cabeza(pt, hora=True):
    t = nombre_partido(pt)
    return f"{t} · {pt['ini'].strftime('%H:%M')}" if hora else t


def pata_limpia(pt, p):
    """La pata sin el partido detrás ni emoji: «Más de 1,5 goles en la 2ª parte», «Málaga más de 2,5 córners».
    16/12 tarde (Threads, norma 6): todo en español («más de», no «+») y sin «(fem.)» (va en la cabeza del partido)."""
    t = _corto(pt, p)
    for a, b in ((pt["local"], nombre_corto(pt["local"])), (pt["visitante"], nombre_corto(pt["visitante"]))):
        t = re.sub(r"\s+(?:del?|en(?: el)?)\s+" + re.escape(pt["local"]) + r"\s*[–-]\s*" + re.escape(pt["visitante"]) + r"\s*$", "", t)
        t = t.replace(a, b)
    t = re.sub(r"^[^\w+¡¿]+\s*", "", _abreviar(t))
    t = re.sub(r"(?<![\w])\+(\d)", r"más de \1", sin_fem(t)).replace(" (fem.)", "")
    return t[0].upper() + t[1:] if t else t


def bloques(grupos, con_cuota=False, hora=True):
    """[(pt, [patas])] → líneas: cabeza del partido, ✅ una pata por línea y una línea en blanco entre partidos.
    16/12 tarde (Threads, norma 9): las listas de picks (córners, tapados) van sin hora; las combis, con hora."""
    out = []
    for pt, ps in grupos:
        out.append(cabeza(pt, hora=hora))
        out += [f"✅ {pata_limpia(pt, p)}" + (f" @{coma(p['cuota'])}" if con_cuota else "") for p in ps]
        out.append("")
    return out[:-1]


def variadas(patas):
    """18/11 (Marcos: «no solo tiros y córners»): primero la mejor de cada familia (gana, goles, ambos, goleador,
    córners, jugador…) y luego el resto, para que los tiros de jugadores no se coman la combi."""
    vistas, primero, resto = set(), [], []
    for p in patas:
        (resto if p["familia"] in vistas else primero).append(p)
        vistas.add(p["familia"])
    return primero + resto


def espaniol(pt):
    return bool(re.search(r"La Liga|Segunda|Copa del Rey|Primera|Liga F|Spain", pt.get("liga") or "")) \
        or _bandera(pt.get("local_en", "")) == "🇪🇸" or _bandera(pt.get("visitante_en", "")) == "🇪🇸"


def fresco(pt, usados):
    """El partido aún no ha salido en ningún post de Threads hoy."""
    return not any(k[0] == pt["fid"] and v for k, v in usados.items())


def extra_partido(pt, usados):
    """16/12 tarde (Threads, norma 4): los huecos se rellenan con combis nuevas de partidos que aún no han salido,
    sobre todo de equipos españoles."""
    return (0.06 if fresco(pt, usados) else 0) + (0.04 if espaniol(pt) else 0)


def combi_cuota(partidos, objetivo, semilla, usados):
    """Combi que se acerca a la cuota objetivo con las patas más probables (como mucho 2 por partido, de
    familias distintas), variando cuáles según la semilla para que no salgan siempre las mismas."""
    rnd = int(hashlib.sha1(semilla.encode()).hexdigest(), 16)
    # cuanto más loca, patas más altas (en 500 caracteres caben 6-8 patas: la cuota tiene que salir de ahí)
    minimo = {50: 1.45, 100: 1.55, 500: 1.80, 1000: 2.00}.get(objetivo, 1.4)   # 18/11: más bajo, había días sin combis
    max_por = 2 if objetivo <= 100 else 3
    cand = []
    for i, pt in enumerate(partidos):
        for j, p in enumerate(variadas([p for p in pt["patas"] if p["cuota"] >= minimo])[:8]):
            if usados.get((pt["fid"], p["mercado"], p["opcion"]), 0) >= MAX_USOS:
                continue
            ruido = ((rnd >> ((i * 7 + j) % 60)) & 7) / 100   # un poco de variedad
            cand.append((p["prob"] - ruido - 0.04 * usados.get((pt["fid"], p["mercado"], p["opcion"]), 0)
                         + extra_partido(pt, usados), pt, p))
    cand.sort(key=lambda x: -x[0])
    sel, por_partido, fams, cuota = [], {}, {}, 1.0
    for _, pt, p in cand:
        if cuota >= objetivo * 0.85:
            break
        n = por_partido.get(pt["fid"], 0)
        f_ = fams.get(pt["fid"], set())
        if n >= max_por or p["familia"] in f_ or CHOCAN.get(p["familia"], set()) & f_:
            continue
        if p["familia"] in ("corners", "jugador") and sum(1 for _, x in sel if x["familia"] in ("corners", "jugador")) >= 2:
            continue   # 18/11: que no sea todo tiros y córners
        if cuota * p["cuota"] > objetivo * 1.6 and cuota >= objetivo * 0.5:
            continue
        sel.append((pt, p))
        por_partido[pt["fid"]] = n + 1
        fams.setdefault(pt["fid"], set()).add(p["familia"])
        cuota *= p["cuota"]
    if cuota < objetivo * 0.6:
        return None
    misma = any(v > 1 for v in por_partido.values())
    return sel, cuota_bet(sel), misma


MAX_CARACTERES = 490   # Threads no deja más de 500
MAX_USOS = 2           # 16/12 tarde (Threads, norma 3): una selección en 2 posts al día como mucho, contando TODOS
                       # los de Threads (también los que se rehacen cada hora). Antes 3 y los rellenos no contaban
MAX_LISTA = {"corners": 2}   # 16/12 tarde (norma 5): «CÓRNERS DEL DÍA» como mucho 2 veces al día (salía 5)


def cuota_bet(sel):
    """Cuota como saldría en bet365: entre partidos se multiplica; dentro de un partido, el recorte del «Crear
    apuesta» (combis_dia.cuota_real_sel, la misma cuenta con la que avisos.py revisa las cuotas)."""
    import combis_dia as C
    r = C.cuota_real_sel([f"{pt['fid']}|{p['mercado']}|{p['opcion']}" for pt, p in sel], [p["cuota"] for _, p in sel])
    return r or round(math.prod(p["cuota"] for _, p in sel), 2)


def libre(fid, mercado, opcion, usados):
    # 23/11 (Marcos: «arréglalo en todos los tipos de apuestas; en Threads, aparte de las cuotas grandes, que sean
    # cosas que las respalden un poco los datos»): ninguna pata entra si los datos no la respaldan (respaldado)
    return usados.get((fid, mercado, str(opcion)), 0) < MAX_USOS and respaldado(fid, mercado, str(opcion))


# ---- 23/11: respaldo de los datos para cada pata de Threads ----
CAMPO_JUG = {"Player Fouls Committed": "faltas_c", "Player Shots On Target": "a_puerta",
             "Home Player Shots On Target": "a_puerta", "Away Player Shots On Target": "a_puerta",
             "Home Player Shots": "tiros", "Away Player Shots": "tiros", "Player Shots": "tiros"}
MARGEN = 1.06          # lo que se queda la casa en la cuota
RESP_MIN_EQ = 0.8      # cada equipo, al menos el 80 % de lo que dice la cuota (sin margen)
_RESP = {}


def _hist():
    import picks as P
    if "h" not in _HIST:
        _HIST["h"] = P.historial()
    return _HIST["h"]


def frec_jugador(fid, mercado, nombre, campo, n, lado=None):
    """(veces que llegó a n / partidos con 45'+) en sus últimos 10, o None si no tenemos sus datos."""
    import picks as P
    pa = (_ex(fid) or {}).get("partido") or {}
    lados = [lado] if lado else ["home", "away"]
    for ld in lados:
        try:
            fijos = P.plantilla_fija(pa["teams"][ld]["id"], _hist())
        except Exception:
            continue
        for _, d in fijos.items():
            if P.mismo_jugador(d["nombre"], nombre):
                regs = [r for r in (d.get("partidos") or []) if (r.get("min") or 0) >= 45 and r.get(campo) is not None]
                regs = regs[-TIROS_PARTIDOS:]
                if len(regs) < 5:
                    return None
                return sum(r[campo] >= n for r in regs) / len(regs)
    return None


COPA_CUOTA_MAX = 1.80


def lado_de(mercado, opcion):
    """03/12: de qué equipo es la pata, si es de uno solo («Total - Away», «Match Winner | Away», «Corners 1x2 | Home»…).
    None si es de los dos (goles del partido, ambos marcan, doble oportunidad con empate y el otro…)."""
    m, o = mercado.lower(), opcion.strip().lower()
    if o in ("home", "away") and "double" not in m:
        return o
    if m.startswith(("total - home", "home ")) or " - home" in m:
        return "home"
    if m.startswith(("total - away", "away ")) or " - away" in m:
        return "away"
    return None


def respaldado(fid, mercado, opcion):
    """¿Los datos respaldan la pata? Jugadores: que lo cumpla en sus últimos 10 (tiros/faltas/a puerta: 60 %;
    goleador: al menos lo que dice la cuota). Equipos: que el % de los dos equipos (últimos 10, como los picks de
    Telegram) llegue a lo que dice la cuota, y cada uno al menos al 80 % de eso. Sin datos → no."""
    k = (fid, mercado, opcion)
    if k in _RESP:
        return _RESP[k]
    ok = False
    try:
        ex = _ex(fid) or {}
        c = _cuota_de(ex.get("cuotas") or {}, mercado, opcion)
        implicita = 1 / c / MARGEN if c else None
        if mercado in CAMPO_JUG and " - " in opcion:
            nombre, n = opcion.rsplit(" - ", 1)
            lado = "home" if mercado.startswith("Home") else "away" if mercado.startswith("Away") else None
            fr = frec_jugador(fid, mercado, nombre.strip(), CAMPO_JUG[mercado], int(float(n)), lado)
            ok = fr is not None and fr >= TIROS_MIN_FREC
        elif mercado == "Anytime Goal Scorer":
            fr = frec_jugador(fid, mercado, opcion, "goles", 1)
            ok = fr is not None and implicita is not None and fr >= implicita
        elif implicita:
            import picks as P
            pa = ex["partido"]
            loc, vis = pa["teams"]["home"]["id"], pa["teams"]["away"]["id"]
            h = _hist()
            h_loc = [(x, loc) for x in h.get(loc, [])[:P.ULTIMOS]]
            h_vis = [(x, vis) for x in h.get(vis, [])[:P.ULTIMOS]]
            f_loc, f_vis = P.evaluador(mercado, opcion, True), P.evaluador(mercado, opcion, False)
            if f_loc and f_vis:
                a, na = P.frecuencia(f_loc, h_loc)
                b, nb = P.frecuencia(f_vis, h_vis)
                if na >= P.MIN_PARTIDOS and nb >= P.MIN_PARTIDOS:
                    frec = (a + b) / (na + nb)
                    ok = frec >= implicita and min(a / na, b / nb) >= RESP_MIN_EQ * implicita
                else:
                    # 03/12 (Marcos: «que meta esos partidos también, solo para Threads»): Copa contra un equipo
                    # pequeño sin datos (Atlético Paso–Sevilla, Real Ávila–Getafe…). Vale una pata del equipo CON
                    # datos (su victoria, sus goles, sus córners, que gane una parte…) si él solo lo cumple al menos
                    # tanto como dice la cuota
                    # tanto como dice la cuota, o si la cuota es de @1,80 o menos (contra un Segunda RFEF la casa ya
                    # pone al grande muy favorito, y su historial es contra rivales de Primera)
                    lado = lado_de(mercado, opcion)
                    if lado == "home" and na >= P.MIN_PARTIDOS and nb < P.MIN_PARTIDOS:
                        ok = a / na >= implicita or c <= COPA_CUOTA_MAX
                    elif lado == "away" and nb >= P.MIN_PARTIDOS and na < P.MIN_PARTIDOS:
                        ok = b / nb >= implicita or c <= COPA_CUOTA_MAX
    except Exception as e:
        print("respaldo:", mercado, opcion, str(e)[:80])
        ok = False
    _RESP[k] = ok
    return ok


def _abreviar(t):
    for a, b in ((" gana alguna de las dos partes", " gana una parte"), (" hace más córners", " más córners"),
                 (" hace más de ", " más de "), ("Más de ", "+"), (" goles", " goles"), (" marca 2 o más", " marca 2+")):
        t = t.replace(a, b)
    return t


# familias que no van juntas en el mismo partido (las normas del 31/10 y 02/11 de comprobar_post)
CHOCAN = {"ambos": {"marca", "doble"}, "marca": {"ambos", "doble"}, "doble": {"ambos", "marca", "gana"},
          "gana": {"doble", "descanso"}, "descanso": {"gana"}}   # «gana X» ya incluye «X o empate»: las dos juntas inflan la cuota

TITULOS = {50: ["🤑 COMBI x{c} 🤑", "💸 LA DE x{c} 💸"], 100: ["🔥 COMBI POR {c} 🔥", "💯 LA CENTENARIA x{c} 💯"],
           500: ["🤪 LA LOCURA DE x{c} 🤪", "💎 COMBI x{c} 💎"], 1000: ["🚀 COMBI x{c} 🚀", "🎰 LA MILLONARIA x{c} 🎰"]}
CIERRES = ["🍀 ¿LA PINTAMOS DE VERDE? 👀💚", "🔥 ¡A POR ELLA, FAMILIA! 🔥", "🙋 ¿QUIÉN SE LA JUEGA CON NOSOTROS? 👇",
           "💚 ¡A POR EL VERDE! 💚", "👇 ¿Cuál quitaríais? 👇"]


def texto_combi(objetivo, sel, cuota, misma, semilla):
    rnd = int(hashlib.sha1(semilla.encode()).hexdigest(), 16)
    t = TITULOS[objetivo][rnd % 2].format(c=coma(cuota))
    lineas = [t, ""]
    por = {}
    for pt, p in sorted(sel, key=lambda x: (x[0]["ini"], x[0]["fid"])):
        por.setdefault(pt["fid"], (pt, []))[1].append(p)
    lineas += bloques(list(por.values()))   # 07/12: un bloque por partido
    lineas += ["", f"💰 CUOTA {coma(cuota)}{' aprox.' if misma else ''} · 10€ → {coma(cuota * 10)}€",
               CIERRES[rnd % len(CIERRES)]]
    return "\n".join(lineas)


def combi_que_quepa(objetivo, sel, semilla):
    """(sel, cuota, texto) que no pase de 500 caracteres: si no cabe, fuera la pata más baja y se recalcula."""
    sel = list(sel)
    while True:
        cuota = cuota_bet(sel)
        misma = len({pt["fid"] for pt, _ in sel}) < len(sel)
        texto = texto_combi(objetivo, sel, cuota, misma, semilla)
        if len(texto) <= MAX_CARACTERES or len(sel) <= 3:
            return sel, cuota, texto
        sel.remove(min(sel, key=lambda x: x[1]["cuota"]))


def tiros_partido(partidos, semilla, usados):
    """Combi de solo tiros/faltas de jugadores de un partido (3-5 jugadores habituales)."""
    for pt in sorted(partidos, key=lambda pt: -sum(1 for p in pt["patas"] if p["familia"] == "jugador")):
        js = [p for p in pt["patas"] if p["familia"] == "jugador" and libre(pt["fid"], p["mercado"], p["opcion"], usados)]
        # 08/12: «Tresoldi 3+ tiros» y «Tresoldi 4+ tiros» en la misma combi: un jugador, una pata (la de línea más baja)
        vistos, unicos = set(), []
        for p in sorted(js, key=lambda p: p["cuota"]):
            j = re.sub(r"\s*-\s*\d+\s*$", "", str(p.get("opcion") or "")).strip().lower()
            if j not in vistos:
                vistos.add(j)
                unicos.append(p)
        js = [p for p in js if p in unicos]
        if len(js) < 3:
            continue
        js = js[:5]
        cuota = cuota_bet([(pt, p) for p in js])
        lineas = [f"🎯 COMBI DE TIROS · {pt['local'].upper()} vs {pt['visitante'].upper()} 🎯", "",
                  f"⭐ {pt['local']} – {pt['visitante']} · {pt['ini'].strftime('%H:%M')}"]
        lineas += [_linea(pt, p) for p in js]
        lineas += ["", f"🎯 CUOTA {coma(cuota)} aprox. 💎 · 10€ → {coma(cuota * 10)}€", "", "🔥 Sin alineaciones aún: van los fijos 🔥"]
        return [(pt, p) for p in js], cuota, "\n".join(lineas)
    return None


LISTAS = (("ambos", "⚽ AMBOS MARCAN HOY ⚽", ("Both Teams Score",)),
          ("goles", "🔥 GOLES HOY: LOS QUE MÁS NOS GUSTAN 🔥", ("Goals Over/Under",)),
          ("corners", "🚩 CÓRNERS DEL DÍA 🚩", ("Corners Over Under", "Corners 1x2", "Home Corners Over/Under", "Away Corners Over/Under")),
          ("gana", "🏆 LOS FAVORITOS DEL DÍA 🏆", ("Match Winner",)))


def lista(partidos, clave, titulo, mercados, usados):
    filas = []
    for pt in partidos:
        p = next((p for p in pt["patas"] if p["mercado"] in mercados and p["prob"] >= 0.5
                  and libre(pt["fid"], p["mercado"], p["opcion"], usados)), None)
        if p:
            filas.append((pt, p))
    if len(filas) < 3:
        return None
    filas = filas[:10]
    while True:
        lineas = [titulo, ""] + bloques([(pt, [p]) for pt, p in filas], con_cuota=True, hora=False)   # 07/12: en bloques
        lineas += ["", "👇 ¿Con cuál os quedáis? 👇"]
        if len("\n".join(lineas)) <= MAX_CARACTERES or len(filas) <= 3:
            break
        filas = filas[:-1]
    cuota = cuota_bet(filas)
    return filas, cuota, "\n".join(lineas)


# 16/11 (Marcos: «mete de vez en cuando gana y ambos marcan en varios partidos; otra de 2 tiros de uno y 2 tiros de
# otro, uno de cada equipo; no tantas combis "por tal" ni repetir el mismo número; invéntate algo llamativo, algo guay»)

def _cuota_de(ex_cuotas, mercado, opcion):
    for o, c in ex_cuotas.get(mercado) or []:
        if str(o) == opcion:
            try:
                return float(c)
            except (TypeError, ValueError):
                return None
    return None


def _ex(fid):
    from bot import EXTRA
    return leer(EXTRA / f"{fid}.json", {}) or {}


def _pata(pt, mercado, opcion, cuota, texto, familia):
    return {"partido_id": pt["fid"], "mercado": mercado, "opcion": opcion, "cuota": cuota, "texto": texto,
            "familia": familia, "prob": 1 / cuota}


def gana_y_ambos(partidos, semilla, usados):
    """⚽🏆 «Gana X y ambos marcan» en 3-4 partidos (el favorito de cada uno)."""
    import combis_dia as C
    filas = []
    for pt in partidos:
        ex = _ex(pt["fid"])
        cu = ex.get("cuotas") or {}
        mw = {o: float(c) for o, c in cu.get("Match Winner") or [] if c}
        if not {"Home", "Away"} <= set(mw):
            continue
        lado = "Home" if mw["Home"] <= mw["Away"] else "Away"
        c = _cuota_de(cu, "Results/Both Teams Score", f"{lado}/Yes")
        if not c or not (MIN_PATA <= c <= 6.0) or not libre(pt["fid"], "Results/Both Teams Score", f"{lado}/Yes", usados):
            continue
        if C.gana_sin_motivo(ex, {"mercado": "Match Winner", "opcion": lado}):
            continue
        eq = pt["local"] if lado == "Home" else pt["visitante"]
        filas.append((pt, _pata(pt, "Results/Both Teams Score", f"{lado}/Yes", c, f"Gana {eq} y ambos marcan", "gana")))
    filas = sorted(sorted(filas, key=lambda x: x[1]["cuota"])[:4], key=lambda x: x[0]["ini"])
    if len(filas) < 3:
        return None
    cuota = cuota_bet(filas)
    lineas = ["⚽🏆 GANA Y AMBOS MARCAN 🏆⚽", ""]
    lineas += bloques([(pt, [p]) for pt, p in filas])   # 07/12: en bloques
    lineas += ["", f"💰 CUOTA {coma(cuota)} · 10€ → {coma(cuota * 10)}€", "", "🔥 Goles y victoria: así nos gusta 🔥"]
    return filas, cuota, "\n".join(lineas)


# 23/11 (Marcos: «Varela tira un montón y está a 1,50; Beto apenas ha tirado y está a 1,40, ¿por qué pone a Beto?»):
# los tiros de jugador se elegían solo por la cuota de bet365 (la más baja), sin mirar lo que tira de verdad. Ahora
# cuenta lo que ha hecho en sus últimos partidos (con 45+ minutos): fuera si no tenemos sus datos o si llega a esos
# tiros en menos del 60 %, y entre los que quedan, el que más veces lo cumple.
TIROS_MIN_FREC, TIROS_PARTIDOS = 0.60, 10
_HIST = {}


def frec_tiros(fid, mercado, nombre, n):
    """(veces que llegó a n tiros / partidos) en sus últimos partidos, o None si no tenemos sus datos."""
    return frec_jugador(fid, mercado, nombre, "tiros", n, "home" if mercado.startswith("Home") else "away")


def duelo_tiros(partidos, semilla, usados):
    """⚔️ Un jugador de cada equipo con 2+ tiros (los habituales que da bet365), en el mismo partido."""
    for pt in partidos:
        cu = _ex(pt["fid"]).get("cuotas") or {}
        lados = []
        for mercado in ("Home Player Shots", "Away Player Shots"):
            mejor = None
            for o, c in cu.get(mercado) or []:
                try:
                    nombre, n = str(o).rsplit(" - ", 1)
                    n, c = int(float(n)), float(c)
                except (TypeError, ValueError):
                    continue
                if n >= 2 and MIN_PATA <= c <= 3.0 and libre(pt["fid"], mercado, str(o), usados):
                    fr = frec_tiros(pt["fid"], mercado, nombre.strip(), n)
                    if fr is None or fr < TIROS_MIN_FREC:
                        continue
                    if not mejor or (fr, -c) > (mejor[4], -mejor[1]):
                        mejor = (str(o), c, nombre.strip(), n, fr)
            if mejor:
                lados.append((mercado, mejor))
        if len(lados) < 2:
            continue
        sel = [(pt, _pata(pt, m, o, c, f"{nom}: {n}+ tiros", "jugador")) for m, (o, c, nom, n, _f) in lados]
        cuota = cuota_bet(sel)
        lineas = ["⚔️ EL DUELO DE TIROS ⚔️", "", (cabeza(pt) if es_fem(pt) else   # 16/12 tarde: femenino, norma 7
                                                  f"⭐ {pt['local']} vs {pt['visitante']} · {pt['ini'].strftime('%H:%M')}"), ""]
        lineas += [f"🎯 {p['texto']} ({sin_fem(eq)})" for (_, p), eq in zip(sel, (pt["local"], pt["visitante"]))]
        lineas += ["", f"🎯 CUOTA {coma(cuota)} aprox. 💎 · 10€ → {coma(cuota * 10)}€", "", "👇 ¿Quién dispara más? 👇"]
        return sel, cuota, "\n".join(lineas)
    return None


def empates(partidos, semilla, usados):
    """🤝 LA COMBI DE LOS EMPATES: los 3 partidos más igualados, empate."""
    filas = []
    for pt in partidos:
        c = _cuota_de(_ex(pt["fid"]).get("cuotas") or {}, "Match Winner", "Draw")
        if c and MIN_PATA <= c <= 4.2 and libre(pt["fid"], "Match Winner", "Draw", usados):
            filas.append((pt, _pata(pt, "Match Winner", "Draw", c, "Empate", "empate")))
    filas = sorted(sorted(filas, key=lambda x: x[1]["cuota"])[:3], key=lambda x: x[0]["ini"])
    if len(filas) < 3:
        return None
    cuota = cuota_bet(filas)
    lineas = ["🤝 LA COMBI DE LOS EMPATES 🤝", ""]
    lineas += bloques([(pt, [p]) for pt, p in filas], con_cuota=True)   # 07/12: en bloques
    lineas += ["", f"💰 CUOTA {coma(cuota)} · 10€ → {coma(cuota * 10)}€", "", "😮‍💨 Para valientes 😮‍💨"]
    return filas, cuota, "\n".join(lineas)


def misma_hora(partidos, semilla, usados):
    """⏰ TODO A LAS 20:45: la mejor pata de cada partido que empieza a la misma hora (3 o más)."""
    from collections import Counter
    horas = Counter(pt["ini"] for pt in partidos)
    hora, n = max(horas.items(), key=lambda x: (x[1], -x[0].timestamp())) if horas else (None, 0)
    if n < 3:
        return None
    sel = []
    for pt in [pt for pt in partidos if pt["ini"] == hora]:
        p = next((p for p in pt["patas"] if libre(pt["fid"], p["mercado"], p["opcion"], usados)), None)
        if p:
            sel.append((pt, p))
    if len(sel) < 3:
        return None
    cuota = cuota_bet(sel)
    lineas = [f"⏰ TODO A LAS {hora.strftime('%H:%M')} ⏰", ""]
    lineas += bloques([(pt, [p]) for pt, p in sel])   # 07/12: en bloques
    lineas += ["", f"💰 CUOTA {coma(cuota)} · 10€ → {coma(cuota * 10)}€", "", "⏳ Todo se decide a la vez 🔥"]
    return sel, cuota, "\n".join(lineas)


def tapados(partidos, semilla, usados):
    """🐶 LA DE LOS TAPADOS: el que no es favorito no pierde (doble oportunidad del débil), 3-4 partidos."""
    filas = []
    for pt in partidos:
        cu = _ex(pt["fid"]).get("cuotas") or {}
        mw = {o: float(c) for o, c in cu.get("Match Winner") or [] if c}
        if not {"Home", "Away"} <= set(mw):
            continue
        debil = "Away" if mw["Home"] < mw["Away"] else "Home"
        op = "Draw/Away" if debil == "Away" else "Home/Draw"
        c = _cuota_de(cu, "Double Chance", op)
        import combis_dia as C
        if C.gana_sin_motivo({"partido": _ex(pt["fid"]).get("partido")}, {"mercado": "Double Chance", "opcion": op}):
            continue   # el «tapado» no se juega nada y el favorito sí: no
        if c and 1.6 <= c <= 3.2 and libre(pt["fid"], "Double Chance", op, usados):
            eq = pt["visitante"] if debil == "Away" else pt["local"]
            filas.append((pt, _pata(pt, "Double Chance", op, c, f"{eq} o empate", "doble")))
    filas = sorted(sorted(filas, key=lambda x: x[1]["cuota"])[:4], key=lambda x: x[0]["ini"])
    if len(filas) < 3:
        return None
    cuota = cuota_bet(filas)
    lineas = ["🐶 LA DE LOS TAPADOS 🐶", "", "Hoy vamos con los que nadie ve 👀", ""]
    lineas += bloques([(pt, [p]) for pt, p in filas], con_cuota=True, hora=False)   # 07/12: en bloques (16/12: sin hora)
    lineas += ["", f"💰 CUOTA {coma(cuota)} · 10€ → {coma(cuota * 10)}€", "", "🤫 Si sale esta, nos retiramos 🤫"]
    return filas, cuota, "\n".join(lineas)


def reto_euro(partidos, semilla, usados):
    """💶 DE 1€ A 1.000€: la x1000 contada como reto."""
    r = combi_cuota(partidos, 1000, semilla + "reto", usados)
    if not r:
        return None
    sel, cuota, t = combi_que_quepa(1000, r[0], semilla)
    misma = len({pt["fid"] for pt, _ in sel}) < len(sel)
    t = t.split("\n")
    t[0] = f"💶 RETO: DE 1€ A {coma(cuota)}€ 💶"
    t = [l if not l.startswith("💰 CUOTA") else f"💰 CUOTA {coma(cuota)}{' aprox.' if misma else ''} · 1€ → {coma(cuota)}€" for l in t]
    return sel, cuota, "\n".join(t)


# 16/11 (Marcos: «también combis con escudos: si es un partidazo como Alemania–Holanda, 6, 7 u 8 cosas; si son
# partidos más flojos, entre 3 y 4»). Una por partido, unas horas antes, con la foto de los dos escudos (Threads e IG).
SELECCIONES_TOP = {"Spain", "France", "England", "Germany", "Netherlands", "Portugal", "Italy", "Belgium", "Croatia",
                   "Argentina", "Brazil", "Denmark", "Switzerland"}
COMPETICIONES_TOP = ("Champions League", "UEFA Champions League")
HORAS_ANTES = 4
PROB_MIN_ESCUDOS = 0.40
ESCUDOS_DIA = (4, 6)   # 16/11 (Marcos: «no todos los partidos, entre 4 y 6»)
# 16/11 (Marcos: «si hay Europa o Conference, que hay muchos partidos el mismo día, puedes meter más publicaciones»)
COPAS_MUCHAS = ("Europa League", "UEFA Europa League", "Conference League", "UEFA Europa Conference League",
                "UEFA Conference League")
MUCHOS_PARTIDOS = 12
ESCUDOS_DIA_LLENO, HUECO_DIA_LLENO = 10, 20   # 07/12: como antes del 04/12 (Marcos)


def dia_lleno(partidos):
    return len(partidos) >= MUCHOS_PARTIDOS or any(pt.get("liga") in COPAS_MUCHAS for pt in partidos)


def partidazo(pt):
    from plantillas import GRANDES
    nombres = f"{pt['local_en']} {pt.get('visitante_en', '')}".lower()
    top = sum(1 for e in (pt["local_en"], pt.get("visitante_en", "")) if e in SELECCIONES_TOP)
    return top == 2 or any(g in nombres for g in GRANDES) or pt.get("liga") in COMPETICIONES_TOP


def escudos(pt, usados):
    """(sel, cuota, texto) de la combi de un partido: 6-8 cosas si es un partidazo, 3-4 si no. Sin córners ni
    tarjetas (norma de los escudos), sin familias que choquen, jugadores habituales como mucho 3."""
    grande = partidazo(pt)
    lo, hi = (6, 8) if grande else (3, 4)
    sel, fams, jug = [], set(), 0
    for p in pt["patas"]:
        if p["familia"] in ("corners", "tarjetas") or not libre(pt["fid"], p["mercado"], p["opcion"], usados):
            continue
        if p["prob"] < PROB_MIN_ESCUDOS:   # nada de patas raras («Serbia gana una parte», «Gana Escocia»)
            continue
        if p["familia"] == "jugador":
            nombre = p["texto"].split(":")[0]
            if jug >= (4 if grande else 2) or any(nombre in x["texto"] for _, x in sel):
                continue
        elif p["familia"] in fams or CHOCAN.get(p["familia"], set()) & fams:
            continue
        sel.append((pt, p))
        fams.add(p["familia"])
        jug += p["familia"] == "jugador"
        if len(sel) >= hi:
            break
    if len(sel) < lo:
        return None
    cuota = cuota_bet(sel)
    lineas = [(f"🔥 COMBI {nombre_partido(pt).split(' ', 1)[1]} 🔥" if es_fem(pt) else
               f"🔥 COMBI {pt['local'].upper()} – {pt['visitante'].upper()} 🔥"), "",
              cabeza(pt) if es_fem(pt) else f"⭐ {pt['local']} vs {pt['visitante']} · {pt['ini'].strftime('%H:%M')}", ""]
    lineas += [_abreviar(_linea(pt, p)).replace(" (fem.)", "") for _, p in sel]
    lineas += ["", f"🎯 CUOTA {coma(cuota)} aprox. 💎 10€ → {coma(cuota * 10)}€", "🍀 ¿LA PINTAMOS DE VERDE? 👀💚"]
    return sel, cuota, "\n".join(lineas)


def tarjeta(pt):
    pa = _ex(pt["fid"]).get("partido") or {}
    t = pa.get("teams") or {}
    if not t:
        return None
    return {"local": t["home"]["name"], "visitante": t["away"]["name"], "id_l": t["home"]["id"], "id_v": t["away"]["id"],
            "logo_l": t["home"].get("logo"), "logo_v": t["away"].get("logo"), "fecha": pt["ini"].strftime("%Y-%m-%dT%H:%M"),
            "liga": pa.get("league", {}).get("name")}



# 15/12 (Marcos, con la foto de «PICKS DE MAX | LUNES»: «cambia alguno de los formatos de Threads por este, que va bien»;
# «y que no ponga ticks verdes en todas»): una línea por partido, «➡️ 🇮🇹 Juventus — GANA», sin ✅ ni cuotas.
DIAS_ES = ("LUNES", "MARTES", "MIÉRCOLES", "JUEVES", "VIERNES", "SÁBADO", "DOMINGO")


def fila_max(pt, p):
    """(sujeto, pick) a lo Max: «Juventus», «GANA» · «Atalanta–Genoa», «+2.5 goles». None si el mercado no encaja."""
    m, o = p["mercado"], p["opcion"]
    loc, vis = nombre_corto(pt["local"]), nombre_corto(pt["visitante"])
    eq = loc if ("Home" in m or o in ("Home", "Home/Draw")) else vis if ("Away" in m or o in ("Away", "Draw/Away")) else None
    num = re.search(r"(\d+(?:\.\d)?)", o)
    n = num.group(1) if num else ""
    if m == "Match Winner" and o in ("Home", "Away"):
        return eq, "GANA"
    if m == "Double Chance" and o in ("Home/Draw", "Draw/Away"):
        return eq, "GANA O EMPATA"
    if m in ("Total - Home", "Total - Away") and o.startswith("Over"):
        return eq, "MARCA" if n == "0.5" else f"+{n} goles"
    if m in ("Home Corners Over/Under", "Away Corners Over/Under") and o.startswith("Over"):
        return eq, f"+{n} córners"
    if m == "To Score In Both Halves By Teams":
        return eq, "MARCA EN LAS 2 PARTES"
    if m == "Win Both Halves":
        return eq, "GANA LAS 2 PARTES"
    if "Player Shots" in m and " - " in o:
        jug, k = o.rsplit(" - ", 1)
        return jug.split()[-1], f"{k}+ tiros"
    if m == "Both Teams Score" and o == "Yes":
        return f"{loc}–{vis}", "AMBOS MARCAN"
    if m == "Goals Over/Under" and o.startswith("Over"):
        return f"{loc}–{vis}", f"+{n} goles"
    if m == "Corners Over Under" and o.startswith("Over"):
        return f"{loc}–{vis}", f"+{n} córners"
    return None


def _fem(pt, s):
    return f"{s} (fem.)" if "Women" in (pt.get("liga") or "") and "(fem.)" not in s else s


def _bandera_max(pt):
    b = _bandera_pt(pt)
    return "⭐" if b == "🆚" and re.search(r"Champions|Europa|Conference", pt.get("liga") or "") else b


def frase_max(pt, p):
    """16/12 tarde (Threads, norma 6): el pick en español y con su equipo: «gana el Feyenoord», «Depor o empate»,
    «ambos marcan», «más de 2,5 goles», «McTominay: 3 o más tiros». None si el mercado no encaja."""
    r = fila_max(pt, p)
    if not r:
        return None
    suj, k = r
    suj = sin_fem(suj)
    el = lambda e: e if e in _paises_es() else f"el {e}"
    n = (re.search(r"(\d+(?:\.\d)?)", p["opcion"]) or [None, ""])[1].replace(".", ",")
    if k == "GANA":
        return f"gana {el(suj)}"
    if k == "GANA O EMPATA":
        return f"{suj} o empate"
    if k == "MARCA":
        return f"marca {el(suj)}"
    if k == "MARCA EN LAS 2 PARTES":
        return f"{el(suj)} marca en las 2 partes"
    if k == "GANA LAS 2 PARTES":
        return f"{el(suj)} gana las 2 partes"
    if k == "AMBOS MARCAN":
        return "ambos marcan"
    if k.endswith("tiros"):
        return f"{suj}, {k.split('+')[0]} o más tiros"
    if k.endswith("goles"):
        return f"más de {n} goles" if "–" in suj else f"{el(suj)} marca más de {n}"
    if k.endswith("córners"):
        return f"más de {n} córners" if "–" in suj else f"más de {n} córners del {suj}"
    return None


def _paises_es():
    try:
        from nombres import PAISES
        return set(PAISES)
    except Exception:
        return set()


def picks_max(partidos, semilla, usados):
    """«🔥 PICKS DE COMBILOCAS | DÍA» (15/12). 16/12 tarde (Threads, normas 6-8): «✅1., ✅2.…» ordenados por hora del
    partido y sin horas, cada uno con su partido («🇳🇱 FEYENOORD – HERACLES: gana el Feyenoord»)."""
    filas = []
    for pt in sorted(partidos, key=lambda x: x["ini"]):
        for p in sorted(pt["patas"], key=lambda q: -q["prob"]):
            if p["prob"] >= 0.55 and libre(pt["fid"], p["mercado"], p["opcion"], usados) and frase_max(pt, p):
                filas.append((pt, p))
                break
    if len(filas) < 5:
        return None
    dia = DIAS_ES[filas[0][0]["ini"].weekday()]
    filas = filas[:12]
    while True:
        lineas = [f"🔥 PICKS DE COMBILOCAS | {dia} ⚽", ""]
        for i, (pt, p) in enumerate(filas, 1):
            lineas.append(f"✅{i}. {nombre_partido(pt)}: {frase_max(pt, p)}")
        texto = "\n".join(lineas)
        if len(texto) <= MAX_CARACTERES or len(filas) <= 5:
            break
        filas = filas[:-1]
    if len(texto) > MAX_CARACTERES:
        return None
    return filas, cuota_bet(filas), texto

ESPECIALES = {"picks": picks_max, "ganaambos": gana_y_ambos, "duelo": duelo_tiros, "empates": empates, "hora": misma_hora,
              "tapados": tapados, "reto": reto_euro, "tiros": lambda v, s, u: (lambda r: r and (r[0], r[1], r[2]))(tiros_partido(v, s, u))}
MAX_DIA = {"x50": 2, "x100": 2, "x500": 2, "x1000": 1, "reto": 1, "empates": 1, "tapados": 2, "hora": 2,
           "ganaambos": 3, "duelo": 3, "tiros": 2, "lista": 6, "picks": 3}
MAX_DIA_LLENO = {k: v * 2 for k, v in MAX_DIA.items()}   # día de Europa/Conference: el doble de cada tipo
# 07/12 (Marcos: «en Threads hay que subir contenido a punta pala como antes… ponlo igual que estaba antes»):
# vuelve todo lo de antes del 04/12 (rotación completa, cada media hora, también de madrugada, sin tope)
# 15/12 (Marcos: «cambia alguno de los formatos de Threads por este [PICKS DE MAX]»): la «lista» era el que peor iba
# (272 vistas de mediana) → 3 de sus 5 huecos pasan a «picks» (picks_max)
ROTACION = ("x100", "ganaambos", "picks", "duelo", "x50", "hora", "tapados", "x500", "lista", "empates", "ganaambos",
            "reto", "tiros", "picks", "duelo", "x100", "hora", "x50", "tapados", "lista", "ganaambos", "x500", "duelo",
            "x1000", "picks")
FUERA_THREADS = ()


escudos_de = {}   # hora → datos de la foto de los escudos (para posts())


def choca_con(sel, usados):
    """16/11: «La combi de los empates» chocaba con «Gana Islas Feroe» (combi-m) y con la lista de favoritos.
    True si alguna pata choca con algo que ya va hoy (salvo el «o empate» de la loca, como en comprobar_post)."""
    from plantillas import choca
    ya = [f"{k[0]}|{k[1]}|{k[2]}" for k, v in usados.items() if v]
    for pt, p in sel:
        s = f"{pt['fid']}|{p['mercado']}|{p['opcion']}"
        if p["mercado"] != "Double Chance" and any(o != s and choca(s, [o]) for o in ya):   # de uno en uno, como comprobar_post
            return True
    return False


def plan(dia, desde=None, ya_horas=(), usados_previos=None, con_escudos=None, horas=None, max_escudos=None,
         veces_previas=None, firmas_previas=None, textos_previos=None, choque_previos=None):
    """[(hora, tipo, texto, sel)] del día. ya_horas: horas que ya tienen post en Threads (no se pisan).
    16/11: horas = huecos concretos (p. ej. la noche de antes con los partidos de «dia»); max_escudos = tope de escudos."""
    from bot import MADRID
    desde = desde or datetime.now(MADRID)
    todos = partidos_del_dia(dia)
    out, usados, i_lista, n = [], dict(usados_previos or {}), 0, 0
    # 16/12 tarde (normas 2, 3 y 5): lo que ya va hoy en Threads cuenta (los rellenos de cada hora se hacían «de cero»)
    veces, ultimo, firmas = dict(veces_previas or {}), None, set(firmas_previas or ())
    textos = set(textos_previos or ())
    # el choque (gana X / X o empate…) se mira como antes: con lo que no es loca y con lo de este mismo plan
    choque = dict(choque_previos if choque_previos is not None else usados)
    lleno = dia_lleno(todos)
    max_esc = ESCUDOS_DIA_LLENO if lleno else ESCUDOS_DIA[1]
    if max_escudos is not None:
        max_esc = max_escudos
    libres = [h for h in (horas if horas is not None else huecos(dia, desde, lleno))
              if not any(abs((h - y).total_seconds()) < 15 * 60 for y in ya_horas)]
    hechos_esc = 0
    orden_esc = sorted([pt for pt in todos if pt["fid"] not in (con_escudos or set())],
                       key=lambda pt: (not partidazo(pt), -len(pt["patas"]), pt["ini"]))
    for pt in orden_esc:
        if hechos_esc >= max_esc:
            break
        cand = [h for h in libres if h <= pt["ini"] - timedelta(minutes=60)]
        if not cand:
            continue
        objetivo = pt["ini"] - timedelta(hours=HORAS_ANTES)
        h = min(cand, key=lambda x: abs((x - objetivo).total_seconds()))
        r = escudos(pt, usados)
        if not r or choca_con(r[0], choque):
            continue
        sel, cuota, texto = r
        for _, p in sel:
            k = (pt["fid"], p["mercado"], p["opcion"])
            usados[k] = usados.get(k, 0) + 1
            choque[k] = choque.get(k, 0) + 1
        out.append((h, "escudos", texto, [f"{pt['fid']}|{p['mercado']}|{p['opcion']}" for _, p in sel],
                    [p["cuota"] for _, p in sel]))
        escudos_de[h] = tarjeta(pt)
        libres.remove(h)
        hechos_esc += 1
    for h in libres:
        vivos = [pt for pt in todos if pt["ini"] >= h + timedelta(minutes=MARGEN_INICIO)]
        if len(vivos) < 2:
            continue
        semilla = f"{dia}{h.isoformat()}"
        hecho = None
        for k in range(len(ROTACION)):
            tipo = ROTACION[(n + k) % len(ROTACION)]
            if veces.get(tipo, 0) >= (MAX_DIA_LLENO if lleno else MAX_DIA).get(tipo, 2) or tipo == ultimo:   # variedad: nunca 2 iguales seguidos
                continue
            if tipo in ESPECIALES:
                r = ESPECIALES[tipo](vivos, semilla, usados)
                if r:
                    hecho = (tipo, r[2], r[0])
            elif tipo.startswith("x"):
                r = combi_cuota(vivos, int(tipo[1:]), semilla, usados)
                if r:
                    sel, cuota, texto = combi_que_quepa(int(tipo[1:]), r[0], semilla)
                    hecho = (tipo, texto, sel)
            else:
                for j in range(len(LISTAS)):
                    clave, titulo, mercados = LISTAS[(i_lista + j) % len(LISTAS)]
                    if veces.get(f"lista-{clave}", 0) >= MAX_LISTA.get(clave, 99):
                        continue
                    r = lista(vivos, clave, titulo, mercados, usados)
                    if r:
                        i_lista += j + 1
                        hecho = (f"lista-{clave}", r[2], r[0])
                        break
            if hecho and choca_con(hecho[2], choque):   # 16/11: si choca, se prueba el tipo siguiente
                print("No sale", h.strftime("%H:%M"), hecho[0], "→ choca con otro post de hoy")
                hecho = None
            if hecho:
                n += k + 1
                break
        if not hecho:   # 16/12 tarde (normas 1 y 4): no se publica menos: combi nueva con partidos que aún no han salido
            frescos = [pt for pt in vivos if fresco(pt, usados)]
            for grupo, obj in ((frescos, 50), (frescos, 100), (vivos, 50), (vivos, 100)):   # primero los que no han salido
                r = combi_cuota(grupo, obj, semilla + "fresca", usados) if len(grupo) >= 2 else None
                if r:
                    sel_, _, texto_ = combi_que_quepa(obj, r[0], semilla + "fresca")
                    hecho = (f"x{obj}", texto_, sel_)
                    if choca_con(sel_, choque):
                        hecho = None
                        continue
                    break
        if not hecho:
            continue
        tipo, texto, sel = hecho
        sel = sorted(sel, key=lambda x: (x[0]["ini"], x[0]["fid"]))   # 16/11: patas en orden de hora (regla 02/11)
        base_tipo = "lista" if tipo.startswith("lista") else tipo
        try:
            from comprobar_post import bloquea
            from bot import mercado_prohibido
            prueba = {"id": f"{dia}-loca-th-{h.strftime('%H%M')}-{tipo}", "fecha": h.strftime("%Y-%m-%dT%H:%M"),
                      "texto": texto, "sel": [f"{pt['fid']}|{p['mercado']}|{p['opcion']}" for pt, p in sel],
                      "cuotas": [p["cuota"] for _, p in sel], "solo_en": ["threads"]}
            motivo = mercado_prohibido(prueba) or bloquea(prueba, texto)
        except Exception as e:
            motivo = None
            print("comprobar:", str(e)[:100])
        if motivo:
            print("No sale", h.strftime("%H:%M"), tipo, "→", motivo)
            continue
        if len(texto) > 500:
            print("No sale", h.strftime("%H:%M"), tipo, "→ más de 500 caracteres")
            continue
        firma = frozenset((pt["fid"], p["mercado"], p["opcion"]) for pt, p in sel)
        if firma in firmas or re.sub(r"\s+", " ", texto) in textos:
            continue   # el mismo post otra vez, no (16/12 tarde: tampoco con uno de antes del mismo día)
        firmas.add(firma)
        textos.add(re.sub(r"\s+", " ", texto))
        if any(usados.get((pt["fid"], p["mercado"], p["opcion"]), 0) >= MAX_USOS for pt, p in sel):
            print("No sale", h.strftime("%H:%M"), tipo, "→ un pick ya va en 2 posts")
            continue
        for pt, p in sel:
            k = (pt["fid"], p["mercado"], p["opcion"])
            usados[k] = usados.get(k, 0) + 1
            choque[k] = choque.get(k, 0) + 1
        veces[base_tipo] = veces.get(base_tipo, 0) + 1
        if tipo.startswith("lista-"):
            veces[tipo] = veces.get(tipo, 0) + 1
        ultimo = base_tipo
        out.append((h, tipo, texto, [f"{pt['fid']}|{p['mercado']}|{p['opcion']}" for pt, p in sel],
                    [p["cuota"] for _, p in sel]))
    out = sorted(out, key=lambda x: x[0])
    vestidos, previo = [], None
    for i, (h, tipo, texto, sels, cuotas) in enumerate(out):
        nuevo = vestir(texto, f"{dia}{h.isoformat()}", ticks=(i % 2 == 0))   # ✅ un post sí y otro no
        for extra in "abcdef":   # 16/12 tarde (Threads, norma 11): nunca el mismo emoji de cabecera dos posts seguidos
            if previo is None or nuevo.split(" ", 1)[0] != previo:
                break
            nuevo = vestir(texto, f"{dia}{h.isoformat()}{extra}", ticks=(i % 2 == 0))
        previo = nuevo.split(" ", 1)[0]
        if len(nuevo) > MAX_CARACTERES:
            nuevo = vestir(texto, f"{dia}{h.isoformat()}", ticks=False)
        vestidos.append((h, tipo, nuevo if len(nuevo) <= MAX_CARACTERES else texto, sels, cuotas))
    return vestidos


def previos_de(dia, sin_locas=False, sin_locas_del_dia=False):
    """Picks que ya van en los posts de Threads de «dia» y partidos con escudos.
    16/12 tarde (Threads, normas 2, 3 y 5): cuentan TODOS los de Threads de ese día, también las locas que ya hay (los
    rellenos de cada hora no las contaban: la misma selección salía en 5 posts y «CÓRNERS DEL DÍA» 5 veces).
    sin_locas (rehacer): las locas que aún no han salido no cuentan (se van a quitar)."""
    previos, con_esc = {}, set()
    cancelados = set((leer(PUB / "control.json", {}) or {}).get("cancelados") or [])
    for f in ("auto.json", "cola.json"):
        for p in leer(PUB / f, []) or []:
            if p.get("solo_en") and "threads" not in p["solo_en"]:
                continue   # 19/11 (Marcos): lo de Telegram puede chocar con Threads; solo cuenta lo de la misma red
            if p["id"] in cancelados or not p["id"].startswith(dia) or p.get("verde_de") \
                    or re.search(r"verde|rojo|balance|resumen|ganadores", p["id"]):
                continue
            if sin_locas and _loca_del_dia(p) and not any((p.get("redes") or {}).values()):
                continue
            if sin_locas_del_dia and _loca_del_dia(p):
                continue
            for s_ in set(p.get("sel") or []):
                f_, m_, o_ = (str(s_).split("|") + ["", ""])[:3]
                if f_.isdigit():
                    previos[(int(f_), m_, o_)] = previos.get((int(f_), m_, o_), 0) + 1
                    if "combi-partido" in p["id"] or p["id"].endswith("-escudos"):   # ese partido ya tiene escudos
                        con_esc.add(int(f_))
    return previos, con_esc


def _loca_del_dia(p):
    return "-loca-th-" in p.get("id", "") and "-loca-th-noche-" not in p.get("id", "")


def ya_hoy(dia, sin_locas=False):
    """(veces por tipo, firmas, textos) de las locas que ya hay ese día en Threads (para no repetir ni pasar topes)."""
    cancelados = set((leer(PUB / "control.json", {}) or {}).get("cancelados") or [])
    veces, firmas, textos = {}, set(), set()
    for f in ("auto.json", "cola.json"):
        for p in leer(PUB / f, []) or []:
            if not p["id"].startswith(dia) or "-loca-th-" not in p["id"] or p["id"] in cancelados:
                continue
            if sin_locas and _loca_del_dia(p) and not any((p.get("redes") or {}).values()):
                continue
            m = re.search(r"-loca-th-(?:noche-)?\d{4}-(.+)$", p["id"])
            t = m.group(1) if m else ""
            base = "lista" if t.startswith("lista") else t
            veces[base] = veces.get(base, 0) + 1
            if t.startswith("lista-"):
                veces[t] = veces.get(t, 0) + 1
            fs = [str(x).split("|") for x in p.get("sel") or []]
            firmas.add(frozenset((int(a[0]), a[1], a[2]) for a in fs if len(a) >= 3 and a[0].isdigit()))
            textos.add(re.sub(r"\s+", " ", p.get("texto") or ""))
    return veces, firmas, textos


NOCHE = {"desde": (21, 0), "hasta": (23, 30), "escudos": 1}   # 16/11 (Marcos): por la noche, lo de mañana
MANANA = ((" HOY", " MAÑANA"), ("DEL DÍA", "DE MAÑANA"), ("Hoy vamos", "Mañana vamos"), (" hoy", " mañana"))


def solo_telegram(p):
    """07/12: los picks sueltos de Telegram (y la escalera de un solo pick, los aciertos…) no salen en Threads
    (redes.pick_suelto, 16/11) pero ocupaban su hueco: hoy 4 picks de Telegram dejaban 4 medias horas sin nada."""
    try:
        import redes as R
        return bool(R.pick_suelto(p) or R.resultado_sin_cuoton(p))
    except Exception:
        return "-pick-" in p.get("id", "")


def posts_noche(hoy, ahora=None):
    """16/11 (Marcos: «sí»): de 21:00 a 23:30, cada 30 min, posts locos con los partidos de MAÑANA (cuando ya han
    empezado los de hoy no salía nada hasta la madrugada). Id del día de los partidos («…-loca-th-noche-»)."""
    from bot import MADRID
    ahora = ahora or datetime.now(MADRID)
    manana = (datetime.fromisoformat(hoy) + timedelta(days=1)).strftime("%Y-%m-%d")
    t = datetime.fromisoformat(hoy).replace(tzinfo=MADRID, hour=NOCHE["desde"][0], minute=NOCHE["desde"][1])
    fin = t.replace(hour=NOCHE["hasta"][0], minute=NOCHE["hasta"][1])
    horas = []
    while t <= fin:
        if t >= ahora:
            horas.append(t)
        t += timedelta(minutes=HUECO_DIA)
    ya = []
    for f in ("auto.json", "cola.json"):
        for p in leer(PUB / f, []) or []:
            if p.get("fecha", "")[:10] == hoy and "threads" in (p.get("solo_en") or ["threads"]) \
                    and not re.search(r"verde|rojo|balance|resumen", p["id"]) and not solo_telegram(p):
                ya.append(datetime.fromisoformat(p["fecha"]).replace(tzinfo=MADRID))
    previos, con_esc = previos_de(manana)
    veces_, firmas_, textos_ = ya_hoy(manana)
    salida = []
    for i, (h, tipo, texto, sel, cuotas) in enumerate(plan(manana, ahora, ya, previos, con_esc, horas=horas,
                                                            max_escudos=NOCHE["escudos"], veces_previas=veces_,
                                                            firmas_previas=firmas_, textos_previos=textos_)):
        for a, b in MANANA:
            texto = texto.replace(a, b)
        p = {"id": f"{manana}-loca-th-noche-{h.strftime('%H%M')}-{tipo}", "fecha": h.strftime("%Y-%m-%dT%H:%M"),
             "texto": texto, "sel": sel, "cuotas": cuotas, "origen": "threads_locas", "cuota_bet365": cuota_txt(texto),
             "fijo": True, "directo": True, "enlace_telegram": i % ENLACE_CADA == ENLACE_CADA - 1}
        if tipo == "escudos":
            p.update(solo_redes=True, tarjeta=escudos_de.get(h), cuota_total=cuota_txt(texto), cuota_calculada=True)
        else:
            p.update(solo_en=["threads"], sin_foto=True, sin_porque=True)
        if len(texto) <= 500:
            salida.append(con_escudos(p))
    return salida


def posts(dia, desde=None, sin_locas=False):
    """Los posts para publicaciones/auto.json (solo Threads). sin_locas: no cuentan las locas ya puestas (rehacer)."""
    ya = []
    cancelados = set((leer(PUB / "control.json", {}) or {}).get("cancelados") or [])   # 08/12: no ocupan hueco
    for f in ("auto.json", "cola.json"):
        for p in leer(PUB / f, []) or []:
            if sin_locas and "-loca-th-" in p["id"] and not any((p.get("redes") or {}).values()):
                continue
            if p["id"] in cancelados:
                continue
            if p.get("fecha", "")[:10] == dia and "threads" in (p.get("solo_en") or ["threads"]) \
                    and not re.search(r"verde|rojo|balance|resumen", p["id"]) and not solo_telegram(p):
                from bot import MADRID
                ya.append(datetime.fromisoformat(p["fecha"]).replace(tzinfo=MADRID))
    previos, con_esc = previos_de(dia, sin_locas=sin_locas)
    veces_, firmas_, textos_ = ya_hoy(dia, sin_locas=sin_locas)
    choque_, _ = previos_de(dia, sin_locas=sin_locas, sin_locas_del_dia=True)
    salida = []
    for i, (h, tipo, texto, sel, cuotas) in enumerate(plan(dia, desde, ya, previos, con_esc, veces_previas=veces_,
                                                            firmas_previas=firmas_, textos_previos=textos_,
                                                            choque_previos=choque_)):
        if tipo == "escudos":
            salida.append({"id": f"{dia}-loca-th-{h.strftime('%H%M')}-escudos", "fecha": h.strftime("%Y-%m-%dT%H:%M"),
                           "texto": texto, "sel": sel, "cuotas": cuotas, "solo_redes": True, "origen": "threads_locas",
                           "tarjeta": escudos_de.get(h), "cuota_total": cuota_txt(texto), "cuota_calculada": True,
                           "cuota_bet365": cuota_txt(texto), "fijo": True, "directo": True,
                           "enlace_telegram": i % ENLACE_CADA == ENLACE_CADA - 1})
            continue
        salida.append(con_escudos({"id": f"{dia}-loca-th-{h.strftime('%H%M')}-{tipo}", "fecha": h.strftime("%Y-%m-%dT%H:%M"),
                       "texto": texto, "sel": sel, "cuotas": cuotas, "solo_en": ["threads"], "origen": "threads_locas",
                       "cuota_bet365": cuota_txt(texto),
                       "sin_foto": True, "sin_porque": True, "fijo": True, "directo": True,
                       "enlace_telegram": i % ENLACE_CADA == ENLACE_CADA - 1}))
    return salida


ETIQUETA_EQUIPO = {   # 20/11: lo que sale en la foto al lado del escudo del equipo del pick
    ("Match Winner", None): "WIN", ("Results/Both Teams Score", "Yes"): "WIN + BTTS", ("To Win Either Half", None): "GANA 1 PARTE",
    ("Win Both Halves", None): "GANA 2 PARTES", ("Double Chance", None): "O EMPATE",
}


def fila_equipo(s_):
    """(lado, etiqueta) de una selección que va de UN equipo (gana, gana y ambos marcan, o empate, marca…), o None."""
    fid, m, o = (s_.split("|") + ["", ""])[:3]
    lado = "Home" if o.startswith("Home") or o == "Home/Draw" else "Away" if o.startswith("Away") or o == "Draw/Away" else None
    if m in ("Total - Home", "Total - Away"):
        mm = re.match(r"Over (\d)\.5$", o)
        if not mm:
            return None
        return ("Home" if m.endswith("Home") else "Away"), ("MARCA" if mm.group(1) == "0" else f"MARCA {int(mm.group(1)) + 1}+")
    if not lado:
        return None
    if m == "Results/Both Teams Score":
        return (lado, "WIN + BTTS") if o.endswith("/Yes") else None
    et = ETIQUETA_EQUIPO.get((m, None))
    return (lado, et) if et else None


def con_escudos(p):
    """20/11 (Marcos: «en Threads acuérdate de subir más fotos con escudos, sobre todo donde haya varios quién gana»):
    si TODAS las patas son de un equipo (gana, gana y ambos marcan, gana una parte, o empate, marca), el post lleva la
    foto de GANADORES (escudo de cada equipo y su pick) en vez de ir solo en texto."""
    sel = [s_ for s_ in p.get("sel") or [] if s_]
    if not (3 <= len(sel) <= 12):
        return p
    filas = []
    try:
        import semana
        from combis_dia import nombre_es
        from bot import DATOS
        for s_ in sel:
            f = fila_equipo(s_)
            if not f:
                return p
            t = ((leer(DATOS / "proximos" / f"{s_.split('|')[0]}.json", {}) or {}).get("partido") or {}).get("teams") or {}
            eq = t.get("home" if f[0] == "Home" else "away") or {}
            if not eq.get("name"):
                return p
            n = eq["name"]
            pais = semana.pais_equipo(n)
            filas.append({"pais": pais, "bandera": semana.BANDERAS.get(pais, "⚽"), "escudo_url": eq.get("logo"),
                          "nombre": nombre_es(n), "pick": f[1], "seleccion": semana.SELECCIONES.get(n, n) in semana.BANDERAS})
    except Exception as e:
        print("con_escudos:", str(e)[:120])
        return p
    titulo = re.sub(r"[^\wÁÉÍÓÚÑÜáéíóúñü0-9 ,.+x-]", "", (p.get("texto") or "").split("\n")[0]).strip()[:40] or "PARTIDOS DE HOY"
    p = dict(p, ganadores_img={"titulo": titulo, "liga": None, "filas": filas, "lema": None})
    p.pop("sin_foto", None)
    return p


def cuota_txt(texto):
    m = re.search(r"CUOTA ([\d.]+(?:,\d+)?)", texto)
    return float(m.group(1).replace(".", "").replace(",", ".")) if m else None


def guardar(ps):
    auto = leer(PUB / "auto.json", []) or []
    ids = {p["id"] for p in auto}
    auto += [p for p in ps if p["id"] not in ids]
    (PUB / "auto.json").write_text(json.dumps(auto, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


RELLENO = DATOS / "locas_relleno.json"
RELLENO_CADA = 60   # minutos


def rellenar(hoy, ahora=None):
    """07-08/12 (Marcos: «arregla el bot para que vuelva a seguir subiendo como antes, un montón de cosas al día en
    Threads»): el plan se hacía una vez al día y los huecos que quedaban (posts cancelados, partidos que entran tarde,
    un plan corto) se quedaban vacíos: dos tardes seguidas sin nada de 13:30 a 18:00. Ahora, cada hora de 8 a 22,
    se rehace el plan desde dentro de 20 min y se guardan solo los posts nuevos (los que ya hay no se tocan)."""
    from bot import MADRID
    ahora = ahora or datetime.now(MADRID)
    if not (8 <= ahora.hour < 22):
        return []
    est = leer(RELLENO, {}) or {}
    ult = est.get(hoy)
    if ult and (ahora - datetime.fromisoformat(ult)).total_seconds() < RELLENO_CADA * 60:
        return []
    ps = posts(hoy, desde=ahora + timedelta(minutes=20))
    ids = {p["id"] for p in leer(PUB / "auto.json", []) or []}
    nuevos = [p for p in ps if p["id"] not in ids]
    if nuevos:
        guardar(nuevos)
        print(f"threads_locas: {len(nuevos)} huecos rellenados ({', '.join(p['fecha'][11:] for p in nuevos)})")
    RELLENO.write_text(json.dumps({hoy: ahora.isoformat(timespec="minutes")}) + "\n", encoding="utf-8")
    return nuevos


if __name__ == "__main__":
    from bot import MADRID
    hoy = datetime.now(MADRID).strftime("%Y-%m-%d")
    if "--auto" in sys.argv:   # en el bucle: una vez al día (en cuanto empieza el día), el plan de hoy
        auto = leer(PUB / "auto.json", []) or []
        if not any(p["id"].startswith(f"{hoy}-loca-th-") and "-loca-th-noche-" not in p["id"] for p in auto):
            ps = posts(hoy)
            guardar(ps)
            print(f"threads_locas: {len(ps)} posts para {hoy}")
        else:
            rellenar(hoy)
        manana = (datetime.now(MADRID) + timedelta(days=1)).strftime("%Y-%m-%d")
        if datetime.now(MADRID).hour >= 20 and not any(p["id"].startswith(f"{manana}-loca-th-noche-") for p in auto):
            ps = posts_noche(hoy)   # 16/11: la noche, con lo de mañana
            guardar(ps)
            print(f"threads_locas: {len(ps)} posts de noche con lo de {manana}")
        raise SystemExit(0)
    dia = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("-") else hoy
    ps = posts(dia, sin_locas="--rehacer" in sys.argv)
    if "--rehacer" in sys.argv:   # quita las locas de ese día que aún no han salido y pone las nuevas
        auto = [p for p in leer(PUB / "auto.json", []) or []
                if not (p["id"].startswith(f"{dia}-loca-th-") and "-loca-th-noche-" not in p["id"]
                        and not any((p.get("redes") or {}).values()))]
        (PUB / "auto.json").write_text(json.dumps(auto, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        guardar(ps)
        print(f"{len(ps)} posts locos rehechos para {dia}")
        raise SystemExit(0)
    if "--guardar" in sys.argv:
        guardar(ps)
        print(f"{len(ps)} posts locos guardados para {dia}")
    else:
        for p in ps:
            print(f"\n===== {p['fecha'][11:]} · {p['id'][11:]}{' · 📲 enlace' if p['enlace_telegram'] else ''}\n{p['texto']}")
        print(f"\n{len(ps)} posts")
