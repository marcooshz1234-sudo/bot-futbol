"""Balance diario del panel (combis) y post nocturno con los PICKS del día (28/10: sin combis ni pendientes)."""
import json
import re
from datetime import datetime, timedelta

from bot import DATOS, MADRID, RAIZ, leer

DIAS = ['LUNES', 'MARTES', 'MIÉRCOLES', 'JUEVES', 'VIERNES', 'SÁBADO', 'DOMINGO']
COLA = RAIZ / 'publicaciones' / 'cola.json'


def dia_bueno(texto):
    m = re.search(r'(\d+) de (\d+)', texto or '')
    return bool(m) and int(m.group(1)) >= 3 and int(m.group(1)) >= 0.6 * int(m.group(2))


def balance(posts, dia):
    filas, vistos = [], set()
    for p in posts:
        titulo = p['titulo'].lstrip()
        # 26/10: el mismo post repetido (o su versión corregida) cuenta una sola vez
        clave = titulo.upper()
        if 'COMBI LOCAS' in clave:   # 27/10: varias combis de partido comparten título («✅ COMBI LOCAS | SERIE A»)
            clave += '|' + ','.join(sorted({x.get('partido') or '' for x in p.get('picks', [])}))
        if clave in vistos:
            continue
        # El emoji 📊 también identifica combis reales; no descartar esas selecciones.
        # Las previas de mañana no pertenecen al balance del día en que se anuncian.
        # 27/10: «✅ COMBI LOCAS» sí cuenta; solo fuera los posts de ¡VERDE! y las listas (quién gana, exactos)
        if (p['fecha'][:10] != dia or titulo.startswith(('🔄', '📋')) or p.get('lista')
                or (titulo.startswith('✅') and 'VERDE' in titulo.upper()) or 'verde-auto' in p['id'] or 'rojo-auto' in p['id']
                or 'BALANCE' in titulo.upper() or 'picks-manana' in p['id']
                or 'PARA MAÑANA' in titulo.upper()):
            continue
        estados = [x['estado'] for x in p.get('picks', [])]
        estado = p['estado']
        if estado not in ('verde', 'rojo', 'no_jugo', 'sin_datos'):
            if 'no_jugo' in estados:
                estado = 'no_jugo'
            elif any(x.get('estado_partido') in ('FT', 'AET', 'PEN') and x['estado'] not in ('verde', 'rojo') for x in p.get('picks', [])):
                estado = 'sin_datos'
            else:
                estado = 'pendiente'
        vistos.add(clave)
        filas.append({'id': p['id'], 'titulo': p['titulo'], 'estado': estado, 'cuota': p.get('cuota')})
    cuentas = {e: sum(p['estado'] == e for p in filas) for e in ('verde', 'rojo', 'pendiente', 'sin_datos', 'no_jugo')}
    cuentas['sin_resolver'] = cuentas['pendiente'] + cuentas['sin_datos'] + cuentas['no_jugo']
    # 27/10: también las selecciones publicadas (cada una una vez aunque vaya en varias combis o listas)
    sel = {}
    for p in posts:
        t = p['titulo'].lstrip()
        if (p['fecha'][:10] != dia or (p['id'][:4].isdigit() and p['id'][:10] > dia) or 'verde-auto' in p['id'] or (t.startswith('✅') and 'VERDE' in t.upper())
                or 'picks-manana' in p['id'] or 'PARA MAÑANA' in t.upper()):
            continue
        for x in p.get('picks', []):
            if x.get('exacto'):   # 27/10 (Marcos): los resultados exactos no cuentan en acertados/fallados
                continue
            sel[clave_pick(x)] = x.get('estado')   # 28/10: el mismo pick escrito de otra forma cuenta una vez
    picks = {'verde': sum(e == 'verde' for e in sel.values()), 'rojo': sum(e == 'rojo' for e in sel.values()),
             'total': len(sel)}
    resultado = {'dia': dia, 'total': len(filas), 'cuentas': cuentas, 'combis': filas, 'picks': picks}
    resultado['texto'] = texto_balance(resultado)
    return resultado


def texto_balance(b):
    c = b['cuentas']
    iconos = {'verde': '✅', 'rojo': '❌', 'pendiente': '⏳', 'sin_datos': '❔', 'no_jugo': '➖'}
    nombres = {'pendiente': 'pendiente', 'sin_datos': 'faltan datos', 'no_jugo': 'jugador sin participación'}
    fecha = datetime.fromisoformat(b['dia'])
    resueltas = c['verde'] + c['rojo']
    lineas = [f"📊 BALANCE DEL {DIAS[fecha.weekday()]}: {c['verde']} DE {resueltas} EN VERDE 📊", '']
    for p in b['combis']:
        cuota = f" · {p['cuota']:.2f}".replace('.', ',') if p.get('cuota') else ''
        motivo = f" · {nombres[p['estado']]}" if p['estado'] in nombres else ''
        lineas.append(f"{iconos[p['estado']]} {p['titulo']}{cuota}{motivo}")
    lineas += ['', f"✅ {c['verde']} acertadas · ❌ {c['rojo']} falladas · ⏳ {c['sin_resolver']} sin resolver"]
    if c['no_jugo']:
        lineas.append('Los jugadores sin participación no se cuentan como aciertos ni fallos.')
    return '\n'.join(lineas)


def clave_pick(x):
    """El mismo pick escrito de dos formas («Lazio o empate» / «Lazio — Gana o empata») cuenta una vez."""
    import unicodedata
    s = (x.get('texto') or '').strip().lower()
    s = ''.join(c for c in unicodedata.normalize('NFD', s) if unicodedata.category(c) != 'Mn')   # 15/11: «Almería» = «Almeria»
    s = s.replace(' — gana o empata', ' o empate')
    if s.endswith(' — gana'):
        s = 'gana el ' + s[:-len(' — gana')]
    return f"{x.get('partido_id')}|{s}"


def picks_dia(posts, dia, solo=None):
    """28/10 (Marcos): el resumen de la noche es de PICKS, no de combis (una combi se pierde por una pata).
    Solo los picks ya resueltos (verde/rojo) de partidos terminados; nada de «pendiente»."""
    vistos, salida, en_juego = set(), [], 0
    for p in posts:
        t = p['titulo'].lstrip()
        if solo is not None and p['id'] not in solo:   # 16/11: solo lo que salió en Telegram
            continue
        if (p['fecha'][:10] != dia or (p['id'][:4].isdigit() and p['id'][:10] > dia) or 'verde-auto' in p['id'] or 'balance' in p['id'] or 'RESUMEN DEL' in t.upper()
                or (t.startswith('✅') and 'VERDE' in t.upper())
                or 'picks-manana' in p['id'] or 'PARA MAÑANA' in t.upper() or 'BALANCE' in t.upper()
                # 15/11 (Marcos): el «Quién gana» (ganadores) no cuenta en el total, ni pick a pick
                or 'ganadores' in p['id'] or 'QUIÉN GANA' in t.upper() or 'GANADORES' in t.upper()):
            continue
        for x in p.get('picks', []):
            if x.get('exacto') or not x.get('partido_id'):
                continue
            k = clave_pick(x)
            if k in vistos:
                continue
            if x.get('estado') in ('verde', 'rojo') and x.get('estado_partido') in ('FT', 'AET', 'PEN'):
                vistos.add(k)
                salida.append({'texto': x['texto'], 'estado': x['estado']})
            elif x.get('estado_partido') not in (None, 'NS', 'TBD', 'PST', 'FT', 'AET', 'PEN'):
                en_juego += 1
    salida.sort(key=lambda x: x['estado'] != 'verde')   # primero los verdes
    return salida, en_juego


TIPOS = (('tarjetas', 'tarjeta'), ('córners', 'córner'), ('faltas', 'falta'), ('tiros', 'tiro'),
         ('goles', 'gol'), ('goles', 'marca'))


def tipo_pick(texto):
    s = texto.lower()
    return next((n for n, clave in TIPOS if clave in s), 'ganadores')


LISTAS = ('ganadores', 'marcadores', 'lista', 'verde', 'balance', 'rojo', 'picks-manana', 'exactos')
MIN_VERDES = 1
MIN_MOSTRAR = 0.6   # un % o un «x de y» solo sale si es bueno (60 % o más)


def _cuota_post(pid, cola):
    """La cuota publicada de un post (la de «Cuota @x» o la de su único pick «@x»)."""
    import re
    p = next((x for x in cola if x.get('id') == pid), None)
    if not p:
        return None
    m = re.search(r'Cuota (?:total )?@\s*(\d+[.,]\d+)', p.get('texto') or '', re.I) \
        or re.search(r'\bx(\d+[.,]\d+)', p.get('texto') or '') or re.search(r'@\s*(\d+[.,]\d+)', p.get('texto') or '')
    return float(m.group(1).replace(',', '.')) if m else None


def posts_dia(posts, dia, cola=(), solo=None):
    """13/11: los posts del día (no listas ni verdes) ya resueltos: [(id, picks, estado, cuota)]."""
    out = []
    for p in posts:
        # 15/11: «Más de 2,5 goles en España–Inglaterra» se subió la noche antes (fecha 14/11 22:37, id del 15):
        # cuenta el día de su id, que es el de sus partidos
        if solo is not None and p['id'] not in solo:
            continue
        if (p['id'][:10] != dia and p['fecha'][:10] != dia) or p.get('lista') or any(k in p['id'] for k in LISTAS):
            continue
        if p['id'][:10] > dia and p['id'][:4].isdigit():   # 01/12: pick de MAÑANA publicado hoy (Barça–Atleti): no se espera
            continue
        ps = [x for x in p.get('picks', []) if not x.get('exacto')]
        if ps and p.get('estado') in ('verde', 'rojo'):
            out.append((p['id'], ps, p['estado'], _cuota_post(p['id'], cola) or p.get('cuota')
                        or (ps[0].get('cuota') if len(ps) == 1 else None)))
    return out


def textos_picks(picks, dia, posts=(), cola=(), solo=None):
    """13/11 (Marcos: «poner no sé cuántos fallados queda muy feo… busca una manera para que quede bien» y luego «los
    fallados tienen que salir, pero no pongas la ❌»). Todo como «x de y» (sin ❌ ni «fallados»), el % solo si es bueno
    (≥ 60 %), los picks sueltos aparte de las combis y la lista de lo que salió en verde con su cuota."""
    rp = posts_dia(posts, dia, cola, solo)
    # 15/11: «7 de 10 picks en verde» con solo 4 en «Para dentro» no cuadraba: la cuenta es de los posts que
    # subimos (cada post una vez, el mismo pick de dos canales una vez), igual que la lista
    if rp:
        unicos_rp, ya_rp = [], set()
        for x in rp:
            k = tuple(sorted(clave_pick(y) for y in x[1]))
            if k not in ya_rp:
                ya_rp.add(k)
                unicos_rp.append(x)
        rp = unicos_rp
        v, n = sum(x[2] == 'verde' for x in rp), len(rp)
    else:
        v, n = sum(x['estado'] == 'verde' for x in picks), len(picks)
    if v < MIN_VERDES:   # un día con 1 o 2 verdes no luce: mejor no sacar resumen
        return None, None
    tipos = {}
    for x in picks:
        c = tipos.setdefault(tipo_pick(x['texto']), [0, 0])
        c[0] += x['estado'] == 'verde'
        c[1] += 1
    bueno = lambda a, b: b and a / b >= MIN_MOSTRAR
    fecha = datetime.fromisoformat(dia)
    # 13/11 (Marcos: «los fallados tienen que salir, pero no pongas la ❌: que no se vea tan mal»): «x de y», sin ❌
    lineas = [f"📊 RESUMEN DEL {DIAS[fecha.weekday()]} 🍀", '',
              f"✅ {v} de {n} picks en verde" + (f" · {round(100 * v / n)} %" if bueno(v, n) else '')]
    sueltos = [x for x in rp if len(x[1]) == 1]
    sv = sum(x[2] == 'verde' for x in sueltos)
    if sueltos and len(sueltos) < n:   # 17/11: «8 de 8» y debajo «sueltos 6 de 6» liaba (si son todos, no se pone)
        lineas.append(f"🎯 Picks sueltos: {sv} de {len(sueltos)}")
    mejores = sorted((k for k in tipos if k != 'ganadores' and tipos[k][1] >= 2 and bueno(*tipos[k])),
                     key=lambda k: (-tipos[k][0] / tipos[k][1], -tipos[k][1]))[:2]
    if mejores:
        lineas.append("🔥 Lo mejor: " + " · ".join(f"{k} {tipos[k][0]}/{tipos[k][1]}" for k in mejores))
    if 'ganadores' in tipos and tipos['ganadores'][1] >= 3:
        lineas.append(f"⚽ Victorias: {tipos['ganadores'][0]}/{tipos['ganadores'][1]}")   # 15/11: los «gana X» nuestros
    verdes = sorted((x for x in rp if x[2] == 'verde'), key=lambda x: -(x[3] or 0))
    # 15/11: el mismo pick de dos canales (Gana el Almería @1,83 y @1,75) salía dos veces en «Para dentro»
    unicos, ya = [], set()
    for x in verdes:
        k = tuple(sorted(clave_pick(y) for y in x[1]))
        if k not in ya:
            ya.add(k)
            unicos.append(x)
    verdes = unicos
    if verdes:
        lineas += ['', '💚 Para dentro:']
        # 17/11 (Marcos): salían 6 de 8 (los de cuota más baja, Corea y Polonia o empate, fuera): todos, hasta 12
        for _, ps, _, cuota in verdes[:12]:
            t = ps[0]['texto'] if len(ps) == 1 else (_mismo_partido(ps) or (" + ".join(x['texto'] for x in ps) if len(ps) == 2
                                                       else f"Combi de {len(ps)} partidos"))
            c = f" @{cuota:.2f}".replace('.', ',') if cuota else ''
            lineas.append(f"✅ {t}{c}")
    # 16/11 (Marcos: «pon las que han fallado con algún dato del partido»): sin ❌ (13/11), con el marcador o el dato
    fallos = []
    for _, ps, est, cuota in rp:
        if est != 'rojo':
            continue
        malas = [x for x in ps if x.get('estado') == 'rojo'] or ps[:1]
        x = malas[0]
        stat = (x.get('progreso') or {}).get('texto') if isinstance(x.get('progreso'), dict) else None
        m = x.get('marcador')
        dato = (x['partido'].replace(' – ', f' {m[0]}–{m[1]} ', 1)
                if isinstance(m, list) and len(m) == 2 and x.get('partido') else '')
        if stat and re.search(r'tiro|córner|tarjeta|falta|parada', stat):   # el dato que decidió el pick
            dato = f"{dato} ({stat.replace(' de ', ' de ', 1)})" if dato else stat
        c = f" @{cuota:.2f}".replace('.', ',') if cuota and len(ps) == 1 else ''
        t = x.get('texto', '') if len(ps) == 1 else f"Combi de {len(ps)} (se cayó por: {x.get('texto', '')})"
        frase = frase_fallo(x)   # 13/12 (Marcos): un dato del partido que cuente algo, no «(0 de 1 falta)»
        if frase:
            fallos.append(f"🔸 {bonito(t)}{c}\n{frase}")
        else:
            fallos.append(f"🔸 {t}{c}" + (f" · {dato}" if dato else ''))
    if fallos:
        # 13/12 (Marcos): con uno solo, en singular
        lineas += ['', '😤 Se nos escapó:' if len(fallos) == 1 else '😤 Se nos escaparon:'] + fallos[:5]
    lineas += ['', '🔔 Mañana más: activad las notificaciones 👀']
    texto = '\n'.join(lineas)
    # 16/11: ya solo va a Telegram (sin el límite de 500 de Threads)
    return texto, texto


def _mismo_partido(ps):
    """17/11: «Ambos marcan en Dinamarca–Noruega + Más de 2,5 goles en Dinamarca–Noruega» → «Ambos marcan + más de
    2,5 goles en Dinamarca–Noruega». None si las patas no son del mismo partido."""
    import re as _re
    sufijos = set()
    for x in ps:
        m = _re.search(r" en ([^+]+?)$", x.get('texto', ''))
        if not m:
            return None
        sufijos.add(m.group(1))
    if len(sufijos) != 1:
        return None
    partes = [_re.sub(r" en [^+]+?$", "", x['texto']) for x in ps]
    partes = [partes[0]] + [p[:1].lower() + p[1:] for p in partes[1:]]
    return " + ".join(partes) + f" en {sufijos.pop()}"


# ── 18/11 (Marcos: «este resumen habría que mejorarlo» → «foto») ──────────────────────────────────────────────
APUESTA = 10   # «10 € a cada pick → +44,20 €»


def _corto(texto, partido=None):
    """Texto de una fila: sin « en Partido» (la fila ya lo lleva debajo) y «Más de 1,5 tarjetas» → «2+ tarjetas»."""
    # 13/12: solo se quita « en Partido» si lo que sigue es un partido («Madrid marca en las dos partes» se quedaba en «Madrid marca»)
    # 14/12: «Gol en la 1.ª parte del Atalanta–Genoa» se quedaba en «Gol»: solo se quita el último « en/del/de Partido»
    t = re.sub(r"\s+(?:en(?:\s+el)?|del|de)\s+(?!la\s|las\s)((?:(?!\s(?:en|del|de)\s)[^+])*[–-][^+]*)$", "", texto)
    t = re.sub(r"[Mm]ás de (\d+),5 (córners|tarjetas|tiros|faltas|remates)",
               lambda m: f"{int(m.group(1)) + 1}+ {m.group(2)}", t)
    return bonito(t)   # 14/12: tildes también en la foto (Javier Rodríguez)


def filas_resumen(rp):
    """rp: [(id, picks, estado, cuota)] → filas para la foto (solo los verdes), de más cuota a menos."""
    filas = []
    for _, ps, est, cuota in sorted(rp, key=lambda x: -(x[3] or 0)):
        if est != 'verde':
            continue
        mismo = len({x.get('partido_id') for x in ps}) == 1
        if len(ps) == 1 or mismo:
            partes = [_corto(x.get('texto', ''), x.get('partido')) for x in ps]
            texto = " + ".join([partes[0]] + [p[:1].lower() + p[1:] for p in partes[1:]])
            base = dict(ps[0])
        elif len(ps) == 2:   # 13/12: la doble, con sus dos picks (salía «Combi de 2 partidos»)
            texto, base = " + ".join(_corto(x.get('texto', ''), x.get('partido')) for x in ps), {}
        else:
            texto, base = f"Combi de {len(ps)} partidos", {}
        c = f" · @{cuota:.2f}".replace('.', ',') if cuota else ''
        try:
            from nombres import espanol
        except Exception:
            espanol = lambda x: x
        fila = {k: base.get(k) for k in ('partido_id', 'partido', 'marcador', 'goles', 'estado_partido')}
        fila['partido'] = espanol(fila['partido']) if fila.get('partido') else fila.get('partido')
        filas.append({**fila, 'texto': espanol(texto + c), 'estado': 'verde'})
    return filas


def ganancia(rp, apuesta=APUESTA):
    """Lo que se habría ganado con `apuesta` € a cada post (solo si todos tienen cuota)."""
    if not rp or any(not x[3] for x in rp):
        return None
    return round(sum((x[3] - 1) * apuesta if x[2] == 'verde' else -apuesta for x in rp), 2)


def euros(v):
    s = f"{abs(v):,.2f}".replace(',', 'X').replace('.', ',').replace('X', '.')
    return ("+" if v >= 0 else "−") + s + " €"


ACENTOS = {"Atletico": "Atlético", "Cesar ": "César ", "Tarrega": "Tárrega", "Jose ": "José ", "Alaves": "Alavés",
           "Cadiz": "Cádiz", "Malaga": "Málaga", "Leganes": "Leganés", "Almeria": "Almería", "Gonzalez": "González",
           "Rodriguez": "Rodríguez", "Martinez": "Martínez", "Fernandez": "Fernández", "Lopez": "López", "Perez": "Pérez"}


def bonito(s):
    """13/12: nombres con su tilde en el resumen («Atletico» → «Atlético», «Cesar Tarrega» → «César Tárrega»)."""
    for a, b in ACENTOS.items():
        s = s.replace(a, b)
    try:
        import nombres
        s = nombres.espanol(s)
    except Exception:
        pass
    return s


def _partido(pid):
    for carpeta in ("en_directo", "partidos"):
        d = leer(DATOS / carpeta / f"{pid}.json", None)
        if d:
            return d
    return None


def frase_fallo(x):
    """13/12 (Marcos: «queda muy feo… que diga algo más del partido, que tiene tantos datos»): una frase con lo que pasó,
    en vez de «(0 de 1 falta)». Jugador: minutos, faltas hechas/recibidas, tiros, tarjeta, nota. Equipo: marcador y el
    dato de su mercado (córners, tiros). None si no hay datos (se queda lo de siempre)."""
    try:
        d = _partido(x.get('partido_id'))
        if not d:
            return None
        import picks as P
        d = P.corregir_partido(d)   # las correcciones a mano (tiros bloqueados…)
        loc, vis = d['local']['nombre'], d['visitante']['nombre']
        g = d.get('goles_90') or d.get('goles') or [None, None]
        marcador = bonito(f"{loc} {g[0]}-{g[1]} {vis}") if None not in g else bonito(f"{loc} – {vis}")
        texto = x.get('texto') or ''
        m = re.match(r"(.+?)(?: comete|:| hace| saca)", texto)
        nombre = m.group(1).strip() if m else ''
        import picks as P
        j = next((j for l in (d.get('jugadores') or {}).values() for j in l
                  if nombre and P.mismo_jugador(nombre, j.get('nombre'))), None)
        if j:
            corto = bonito(nombre.split()[-1])
            mins = j.get('min') or 0
            partes = []
            if re.search(r'falta', texto):
                fc, fr = j.get('faltas_c') or 0, j.get('faltas_r') or 0
                partes.append(f"jugó {mins} minutos y no hizo ni una falta: partido limpísimo" if fc == 0
                              else f"hizo {fc} falta{'s' if fc != 1 else ''} en {mins} minutos")
                if fr:
                    partes.append(f"le hicieron {fr} a él")
            elif re.search(r'tiro', texto):
                tr = j.get('tiros') or 0
                partes.append(f"jugó {mins} minutos y no llegó a tirar" if tr == 0
                              else f"tiró {tr} {'vez' if tr == 1 else 'veces'} en {mins} minutos")
            else:
                partes.append(f"jugó {mins} minutos")
            if j.get('amarillas'):
                partes.append("vio la amarilla")
            frase = f"{corto} " + ", ".join(partes)
            if j.get('nota'):
                frase += f" (nota {str(j['nota']).replace('.', ',')})"
            return f"{frase}. {marcador}."
        st = d.get('stats') or {}
        if re.search(r'córner', texto, re.I):
            cl, cv = ((st.get(str(d['local']['id'])) or {}).get('corners'), (st.get(str(d['visitante']['id'])) or {}).get('corners'))
            if cl is not None and cv is not None:
                return f"Córners: {cl} del {bonito(loc)} y {cv} del {bonito(vis)}. {marcador}."
        return f"Acabó {marcador}."
    except Exception as e:
        print("frase_fallo:", e)
        return None


def texto_corto(rp, dia, texto_largo=None):
    """El texto debajo de la foto: el «x de y», el dinero y, si hubo, «😤 Se nos escaparon» (del texto de siempre)."""
    v, n = sum(x[2] == 'verde' for x in rp), len(rp)
    fecha = datetime.fromisoformat(dia)
    lin = [f"📊 RESUMEN DEL {DIAS[fecha.weekday()]} 🍀", '',
           (f"🔥 PLENO: {v} de {n} en verde" if v == n and n >= 3 else f"✅ {v} de {n} picks en verde")]
    # 10/12 (Marcos): nada de «10 € a cada pick → +X €» en el resumen del canal («queda feísimo»)
    if texto_largo and '😤' in texto_largo:
        bloque = texto_largo[texto_largo.index('😤'):].split('\n\n')[0]
        lin += ['', bloque]
    nota = nota_del_dia(dia)
    if nota:   # 06/12 (Marcos): un mensaje suyo para ese día (p. ej. pedir perdón tras una mala racha)
        lin += ['', nota]
    lin += ['', '🔔 Mañana más. Activad las notificaciones 👀']
    return '\n'.join(lin)


def nota_del_dia(dia):
    """06/12: «nota_resumen»: {"AAAA-MM-DD": "texto"} en publicaciones/control.json → va en el resumen de ese día."""
    try:
        return ((leer(RAIZ / 'publicaciones' / 'control.json', {}) or {}).get('nota_resumen') or {}).get(dia)
    except Exception:
        return None


def foto_resumen(rp, dia, destino):
    """La foto: como la de los verdes (fotos.verde_lista), con las banderas de cada partido y «8/8» (10/12: sin dinero)."""
    import fotos
    filas = filas_resumen(rp)
    if not filas:
        return None
    v, n = sum(x[2] == 'verde' for x in rp), len(rp)
    fecha = datetime.fromisoformat(dia)
    cajas = [("EN VERDE", f"{v}/{n}")]   # 10/12 (Marcos): sin la caja del dinero
    lema = "¡PLENO! 🔥" if v == n and n >= 3 else "MAÑANA MÁS 🍀"
    html = fotos.verde_lista(filas[:10], f"RESUMEN DEL {DIAS[fecha.weekday()]}", None, None, alto=1350, cajas=cajas, lema=lema)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        nav = pw.chromium.launch()
        pg = nav.new_page()
        pg.set_viewport_size({"width": 1080, "height": 1350})
        pg.set_content(html)
        pg.wait_for_timeout(300)
        h = pg.evaluate("document.documentElement.scrollHeight")
        if h > 1350:
            pg.evaluate(f"document.body.style.transformOrigin='top center';document.body.style.transform='scale({1350 / h:.4f})'")
            pg.wait_for_timeout(100)
        destino.parent.mkdir(parents=True, exist_ok=True)
        pg.screenshot(path=str(destino), type="jpeg", quality=92, clip={"x": 0, "y": 0, "width": 1080, "height": 1350})
        nav.close()
    return destino


def unicos(rp):
    out, ya = [], set()
    for x in rp:
        k = tuple(sorted(clave_pick(y) for y in x[1]))
        if k not in ya:
            ya.add(k)
            out.append(x)
    return out


def en_telegram(cola):
    """16/11 (Marcos: «había 5 de 33… has mezclado todas las redes»): el resumen de Telegram cuenta SOLO lo que
    salió en Telegram (con su mensaje), no las locas ni los boletos de Threads."""
    ids = {p['id'] for p in cola if p.get('mensaje_id')}
    for k, v in (leer(RAIZ / 'publicaciones' / 'enviados.json', {}) or {}).items():
        if isinstance(v, dict) and v.get('mensaje_id'):
            ids.add(k)
    return ids


def sin_resolver(posts, dia, solo=None):
    """24/11 (Marcos: «necesito que no falles nada»): picks de Telegram del día que aún no tienen verde/rojo (partido sin
    terminar o el directo sin actualizar). El resumen del lunes salió «2 de 2» porque el Brentford (21:00) aún no
    estaba resuelto a las 23:15 y se quedó fuera sin avisar. Ahora el resumen espera a que estén todos."""
    n = 0
    for p in posts:
        if solo is not None and p['id'] not in solo:
            continue
        if (p['id'][:10] != dia and p['fecha'][:10] != dia) or p.get('lista') or any(k in p['id'] for k in LISTAS):
            continue
        if p['id'][:10] > dia and p['id'][:4].isdigit():   # 01/12: pick de MAÑANA publicado hoy (Barça–Atleti): no se espera
            continue
        for x in p.get('picks', []):
            if x.get('exacto') or not x.get('partido_id'):
                continue
            if x.get('estado') not in ('verde', 'rojo', 'anulada', 'nula'):
                n += 1
    return n


def verdes_sin_salir(posts, dia, cola, solo=None, cancelados=(), ahora_hm='23:15'):
    """17/12 (Marcos: «que no vuelva a salir el resumen antes que un verde»): ids de los posts de Telegram del día que
    han ganado y cuyo verde aún no ha salido en Telegram (sin crear o en cola sin mensaje). Un verde cancelado no
    cuenta. Desde las 00:30 solo se esperan los verdes ya creados (por si alguno no se crea nunca)."""
    verdes = {}
    for v in cola:
        if v.get('verde_de') and v['id'] not in cancelados:
            verdes.setdefault(v['verde_de'], []).append(v)
    faltan = []
    for p in posts:
        if solo is not None and p['id'] not in solo:
            continue
        if p.get('fecha', '')[:10] != dia or 'verde' in p['id'] or 'balance' in p['id'] or 'ganadores' in p['id']:
            continue
        xs = [x for x in p.get('picks', []) if x.get('partido_id') and not x.get('exacto')]
        if not xs or any(x.get('estado') != 'verde' for x in xs):
            continue
        vs = verdes.get(p['id'], [])
        if any(v.get('mensaje_id') for v in vs):
            continue
        if vs or '03:00' <= ahora_hm or ahora_hm < '00:30':
            faltan.append(p['id'])
    return faltan


def dia_del_resumen(ahora):
    """El resumen de un día se hace desde las 23:15 y, si hay partidos tardíos, hasta las 03:00 del día siguiente."""
    hh = ahora.strftime('%H:%M')
    if hh >= '23:15':
        return ahora.strftime('%Y-%m-%d')
    if hh < '03:00':
        return (ahora - timedelta(days=1)).strftime('%Y-%m-%d')
    return None


def main():
    ahora = datetime.now(MADRID)
    hoy = dia_del_resumen(ahora)
    if not hoy:
        return
    pid = f'{hoy}-balance-auto'
    cola = leer(COLA, []) or []
    if any(p['id'].startswith(pid) or p['id'] == f'{hoy}-balance' for p in cola):
        return
    datos = leer(RAIZ / 'docs/datos.json', {}) or {}
    # No publicar un balance basado en una copia antigua del panel.
    generado = datos.get('generado_iso')
    if not generado or (ahora - datetime.fromisoformat(generado)).total_seconds() > 20 * 60:
        return
    try:   # 24/11: lo que Marcos borró del canal no cuenta (el Monza del lunes salió en un resumen estando borrado)
        borrados = set(json.loads((RAIZ / 'publicaciones' / 'borrados.json').read_text(encoding='utf-8')))
    except Exception:
        borrados = set()
    solo = en_telegram(cola) - borrados
    picks, en_juego = picks_dia(datos.get('publicados_hoy', []), hoy, solo)
    pend = sin_resolver(datos.get('publicados_hoy', []), hoy, solo)
    if not picks:
        return
    if (en_juego or pend) and not ('02:30' <= ahora.strftime('%H:%M') < '03:00'):
        print(f'Resumen: espero, quedan {en_juego + pend} picks sin resolver')
        return
    try:
        cancel = set((leer(RAIZ / 'publicaciones' / 'control.json', {}) or {}).get('cancelados', []))
    except Exception:
        cancel = set()
    faltan = verdes_sin_salir(datos.get('publicados_hoy', []), hoy, cola, solo, cancel, ahora.strftime('%H:%M'))
    if faltan and not ('02:30' <= ahora.strftime('%H:%M') < '03:00'):
        print(f'Resumen: espero a que salgan antes los verdes de {faltan}')
        return
    texto, _ = textos_picks(picks, hoy, datos.get('publicados_hoy', []), cola, solo)
    if not texto:   # 13/11: si no hay nada en verde, no sale
        return
    # 18/11 (Marcos: «este resumen habría que mejorarlo» → «foto»): foto con la lista y banderas + texto corto
    foto = None
    try:
        rp = unicos(posts_dia(datos.get('publicados_hoy', []), hoy, cola, solo))
        f = foto_resumen(rp, hoy, RAIZ / 'publicaciones' / 'media' / f'{pid}.jpg')
        if f:
            foto, texto = str(f.relative_to(RAIZ)), texto_corto(rp, hoy, texto)
    except Exception as e:
        print('Resumen: sin foto,', e)
    cola.append({'id': pid, 'fecha': ahora.strftime('%Y-%m-%dT%H:%M'), 'texto': texto,
                 'foto': foto, 'origen': 'bot', 'directo': True, 'facebook': 'texto', 'sin_instagram': True,
                 # 16/11: Threads, nada de cuánto acertamos. 04/12 (Marcos: «sí a todo»): salvo un día bueno (3+ en verde
                 # y 60 % o más): el «9 de 13» de la semana fue el 2.º post más visto de Threads
                 'solo_en': ['telegram', 'threads'] if dia_bueno(texto) else ['telegram'],
                 # 17/11 (Marcos): el resumen salió solo con fallos: ya no sale sin su «✅ Publicar»
                 # 25/11 (Marcos: «el resumen de Telegram de hoy tampoco se sube solo»): sale solo, ya sin «Publicar»
                 # (espera a que todos los picks tengan resultado y no cuenta lo borrado: 24/11)
                 })
    COLA.write_text(json.dumps(cola, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('Resumen de picks del día en cola')


if __name__ == '__main__':
    main()
