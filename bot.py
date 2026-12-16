"""
Bot de fútbol: recoge datos de API-Football y genera informes de los próximos partidos.

Competiciones: LaLiga, Premier League, Serie A, Bundesliga, Ligue 1,
Champions League, Europa League y Conference League.

Se ejecuta solo en GitHub Actions. Guarda lo descargado en datos/ para no
volver a pedir nunca un partido ya jugado, y escribe los informes en informes/.
"""

import json
import os
import re
import sys
import time
import unicodedata
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

# ---------------------------------------------------------------- ajustes

TEMPORADA = int(os.environ.get("TEMPORADA", "2026"))
DIAS_VISTA = int(os.environ.get("DIAS_VISTA", "8"))          # próximos días a analizar
MAX_PETICIONES = int(os.environ.get("MAX_PETICIONES", "3000"))  # tope por ejecución
HORAS_REFRESCO = 6                                             # cuotas y lesiones
BET365 = 8                                                     # id de Bet365 en API-Football

COMPETICIONES = {
    140: "LaLiga",
    39: "Premier League",
    135: "Serie A",
    78: "Bundesliga",
    61: "Ligue 1",
    2: "Champions League",
    3: "Europa League",
    848: "Conference League",
    # 26/10: más ligas para que los lunes y jueves (días con pocos partidos) también haya contenido
    141: "Segunda División",
    40: "Championship",
    88: "Eredivisie",
    94: "Primeira Liga",
    # 27/10: copas nacionales (Arsenal, Villarreal, Girona, los alemanes… entre semana). Solo se miran los
    # partidos en los que juega algún equipo de las ligas de arriba (si no, la Copa de Francia son cientos
    # de partidos de aficionados)
    143: "Copa del Rey",
    48: "Carabao Cup",
    45: "FA Cup",
    137: "Coppa Italia",
    81: "DFB-Pokal",
    66: "Coupe de France",
    96: "Taça de Portugal",
    90: "KNVB Beker",
    # 08/11 (Marcos): parón de selecciones (9-17/11): Nations League y la Champions femenina (martes y miércoles)
    5: "Nations League",
    525: "Champions Femenina",
    # 09/11 (Marcos: «busca más partidos para contenido»): más ligas para el parón; con lo que dice bet365
    142: "Liga F",
    95: "Segunda Liga",
    138: "Serie C",
    283: "Liga I",
    120: "1. Division",
}
COPAS = {143, 48, 45, 137, 81, 66, 96, 90}

TERMINADOS = {"FT", "AET", "PEN"}
BASE = "https://v3.football.api-sports.io"
RAIZ = Path(__file__).resolve().parent
DATOS = RAIZ / "datos"
PARTIDOS = DATOS / "partidos"
EXTRA = DATOS / "proximos"
INFORMES = RAIZ / "informes"
try:
    from zoneinfo import ZoneInfo
    MADRID = ZoneInfo("Europe/Madrid")  # hora peninsular, con cambio de horario
except Exception:  # pragma: no cover
    MADRID = timezone(timedelta(hours=1))

# ---------------------------------------------------------------- API


class API:
    def __init__(self, clave):
        self.clave = clave
        self.usadas = 0
        self.restantes = None

    def get(self, ruta, **params):
        if self.usadas >= MAX_PETICIONES:
            raise LimiteAlcanzado()
        url = f"{BASE}/{ruta}?{urlencode(params)}"
        for intento in range(4):
            req = Request(url, headers={"x-apisports-key": self.clave})
            try:
                with urlopen(req, timeout=40) as r:
                    datos = json.loads(r.read().decode("utf-8"))
                    rest = r.headers.get("x-ratelimit-requests-remaining")
                    if rest is not None:
                        self.restantes = int(rest)
                        guardar_cuota_api(self.restantes, r.headers.get("x-ratelimit-requests-limit"))
            except (HTTPError, URLError, TimeoutError) as e:
                print(f"  ! error de red en {ruta}: {e}; reintento")
                time.sleep(3 + intento * 5)
                continue
            self.usadas += 1
            errores = datos.get("errors")
            if errores and (isinstance(errores, dict) and errores or isinstance(errores, list) and errores):
                texto = json.dumps(errores, ensure_ascii=False)
                if "rateLimit" in texto or "Too many requests" in texto:
                    print("  ! límite por minuto, espero 60 s")
                    time.sleep(61)
                    continue
                if "requests" in texto and "limit" in texto.lower():
                    raise LimiteAlcanzado()
                print(f"  ! la API devolvió errores en {ruta} {params}: {texto}")
                if "plan" in texto.lower():   # 22/11: la suscripción pasó al plan gratis y nadie se enteró en todo el día
                    try:
                        (DATOS / "api_plan.json").write_text(json.dumps(
                            {"error": texto, "hora": datetime.now(MADRID).strftime("%Y-%m-%dT%H:%M")}, ensure_ascii=False) + "\n",
                            encoding="utf-8")
                    except Exception:
                        pass
                return []
            time.sleep(0.25)
            return datos.get("response") or []
        print(f"  ! sin respuesta tras varios intentos: {ruta} {params}")
        return []


class LimiteAlcanzado(Exception):
    pass


# ---------------------------------------------------------------- utilidades


def partidos_fuera():
    """08/11 (Marcos): partidos que bet365 tiene bloqueados (publicaciones/control.json → «partidos_fuera»)."""
    c = leer(RAIZ / "publicaciones" / "control.json", {}) or {}
    return {int(x) for x in c.get("partidos_fuera", [])}


CUOTA_MINIMA_POST = 1.35   # 12/11 (Marcos: «mínimo, siempre mínimo 1,30 o 1,35… ¿quién va a coger eso?»)
CUOTA_MAXIMA_PATA = 1.80   # 13/11 (Marcos: «vamos a mejorar los picks y hacerlos más seguros: patas de máximo 1,8»)
CUOTA_MINIMA_PATA = 1.20   # 12/11 (Marcos: «si es en una combi sí se puede meter, pero mínimo 1,20»)
# 12/11 (Marcos: «si es una combinada para hacer una cuota de 1,80-2 y vas a meter España gana, te lo compro… pero
# es muy, muy buena; no es lo mismo que poner Bielorrusia gana aunque esté de favorita»): UNA pata entre 1,15 y 1,20
# se acepta en una combi de 1,50 o más si es «gana/no pierde» de un favorito de élite (no para rellenar)
CUOTA_PATA_ELITE = 1.15
COMBI_CON_ELITE = 1.50
ELITE = {"spain", "france", "england", "germany", "portugal", "argentina", "brazil", "netherlands", "italy", "belgium",
         "real madrid", "barcelona", "bayern munich", "bayern münchen", "paris saint germain", "manchester city",
         "liverpool", "arsenal", "inter", "napoli", "juventus", "atletico madrid", "chelsea", "barcelona w", "lyon w",
         "chelsea w", "arsenal w"}


def pata_de_elite(sel_o_pk):
    """¿La pata es «gana/no pierde» de un favorito de élite (España, Francia, Real Madrid…)? Nombres de la API."""
    if isinstance(sel_o_pk, dict):
        fid, mercado, opcion = sel_o_pk.get("partido_id"), sel_o_pk.get("mercado"), sel_o_pk.get("opcion")
    else:
        fid, mercado, opcion = (str(sel_o_pk).split("|") + [None, None])[:3]
    if mercado not in ("Match Winner", "Double Chance", "To Qualify") or not fid:
        return False
    pa = (leer(DATOS / "proximos" / f"{fid}.json", {}) or {}).get("partido") or {}
    eq = (pa.get("teams") or {})
    lado = "home" if str(opcion).startswith("Home") else "away" if str(opcion).startswith(("Away", "Draw/Away")) else None
    return bool(lado and eq.get(lado) and eq[lado].get("name", "").lower() in ELITE)


def cuota_post(post, texto=None):
    """Cuota total del post: la de «📈 Cuota @x» si la lleva; si no, el producto de sus cuotas; si no, la única
    «@x» del texto. None si no se sabe (ganadores, verdes…)."""
    import re as _re
    t = texto if texto is not None else post.get("texto") or ""
    num = lambda x: float(x.replace(",", "."))
    m = _re.search(r"Cuota\s*@\s*(\d+[.,]\d+)", t)
    if m:
        return num(m.group(1))
    try:
        cs = [float(c) for c in post.get("cuotas") or []]
        if cs and len(cs) == len(post.get("sel") or cs):
            tot = 1.0
            for c in cs:
                tot *= c
            return tot
    except (TypeError, ValueError):
        pass
    ats = _re.findall(r"@\s*(\d+[.,]\d+)", t)
    return num(ats[0]) if len(ats) == 1 else None


def cuota_baja(post, texto=None):
    """Motivo si el post tiene una cuota total ridícula (Bélgica marca @1,11 salió sola el 12/11); None si vale."""
    if post.get("verde_de") or post.get("resultado") or any(k in post.get("id", "") for k in ("verde", "rojo", "balance")):
        return None
    c = cuota_post(post, texto)
    if c is not None and c < CUOTA_MINIMA_POST:
        return f"cuota {c:.2f} por debajo de {CUOTA_MINIMA_POST:.2f}"
    if not any(k in post.get("id", "") for k in ("ganadores", "lista-europa")):   # las listas de ganadores no son combis
        try:
            bajas = [float(x) for x in post.get("cuotas") or [] if x and float(x) < CUOTA_MINIMA_PATA]
        except (TypeError, ValueError):
            bajas = []
        if bajas:
            sels, cs = post.get("sel") or [], post.get("cuotas") or []
            elite = [s_ for s_, c_ in zip(sels, cs) if c_ and CUOTA_PATA_ELITE <= float(c_) < CUOTA_MINIMA_PATA
                     and pata_de_elite(s_)]
            if not (len(bajas) == 1 and len(elite) == 1 and c is not None and c >= COMBI_CON_ELITE):
                return f"una pata a {min(bajas):.2f} (mínimo {CUOTA_MINIMA_PATA:.2f} por pata)"
    return None


def mercado_prohibido(post):
    """12/11 (Marcos: «no pueden haber estos errores, llevamos mucho ya»): un post NUESTRO (no copiado de un canal)
    con un mercado prohibido (más de 2,5 goles, 1ª parte, tarjetas totales, tiros del partido…) no sale nunca,
    lo haya hecho el bot o Claude a mano. Las copias de canales sí pueden («y más si lo dicen ellos»)."""
    pid = post.get("id", "")
    # 16/11 (Marcos: «más de 2,5 goles si lo ves muy probable»): el pick suelto de Telegram puede llevar los
    # mercados que solo valen para él (picks.solo_para_pick); el resto de prohibidos, no
    es_copia = post.get("origen") == "tipster" or "-tip-" in pid   # las copias de canales pueden con todo (12/11)
    # 13/12: la «doble» de Telegram (dos picks buenos de < 1,40, sistema del 11/12) cuenta como pick, no como combi
    # 14/12: la escalera es un pick suelto de Telegram más (sistema del 11/12): «más de 2,5» vale si pasa el listón
    # (la de Juventus–Monza se quedó sin salir a las 11:00 por esta regla vieja de combis)
    if ("-pick-" in pid and (len(post.get("sel") or []) == 1 or "-doble-" in pid)
            or (pid.endswith("-escalera") or "-escalera-r" in pid) and len(post.get("sel") or []) == 1) and not es_copia:   # 16/12: también la escalera repuesta (-escalera-r)
        from picks import excluido, solo_para_pick
        for s in post.get("sel") or []:
            partes = str(s).split("|")
            if len(partes) == 3 and excluido(partes[1], partes[2]) and not solo_para_pick(partes[1], partes[2]):
                return f"mercado prohibido en nuestros picks: {partes[1]} {partes[2]}"
        return None
    if post.get("origen") == "tipster" or "-tip-" in pid or "-boleto-" in pid or post.get("verde_de") or post.get("resultado") \
            or any(k in pid for k in ("verde", "rojo", "balance", "ganadores", "marcadores")):
        return None
    from picks import excluido
    porteros = [s for s in post.get("sel") or [] if es_paradas(str(s).split("|")[1] if "|" in str(s) else "")]
    for s in post.get("sel") or []:
        partes = str(s).split("|")
        if len(partes) == 3 and excluido(partes[1], partes[2]):
            if es_paradas(partes[1]):
                m = paradas_no(partes, len(porteros))
                if not m:
                    continue
                return f"paradas: {m}"
            return f"mercado prohibido en nuestras combis: {partes[1]} {partes[2]}"
    return None


# 07/12 (Marcos: «las paradas del portero prohibidas, esa norma hay que cambiarla, con matices»; «sí» a los matices):
# en las combis que hacemos a mano, paradas sí, pero solo 2+ o 3+, una por combi y con las líneas de la API
# coherentes (1+ más baja que 2+, y esa que 3+): el fallo antiguo era la línea desplazada. Los datos del portero
# (8 de sus 10 últimos) y que sea titular los mira Claude al hacerla. El generador automático sigue sin paradas.
def es_paradas(mercado):
    return "Saves" in mercado or "Goalkeeper" in mercado


def paradas_no(partes, n_porteros):
    fid, mercado, opcion = partes
    m = re.match(r"^(.+?) - (\d+)$", opcion.strip())
    if not m or int(m.group(2)) not in (2, 3):
        return f"solo 2+ o 3+ paradas ({opcion})"
    if n_porteros > 1:
        return "como mucho una pata de paradas por combi"
    ex = leer(EXTRA / f"{fid}.json", {}) or {}
    lineas = {}
    for o, c in (ex.get("cuotas") or {}).get(mercado) or []:
        mm = re.match(r"^(.+?) - (\d+)$", str(o).strip())
        if mm and mm.group(1) == m.group(1) and c:
            lineas[int(mm.group(2))] = float(c)
    if int(m.group(2)) not in lineas:
        return f"sin cuota de la API para {opcion}"
    orden = [lineas[k] for k in sorted(lineas) if k <= int(m.group(2)) + 1]   # solo alrededor de la suya
    if any(a >= b for a, b in zip(orden, orden[1:])):
        return f"líneas de la API raras para {m.group(1)} ({lineas}): puede estar desplazada"
    return None


def partido_caido(post):
    """07/11 (Marcos: «piensa en todo lo que puede fallar»): texto con el motivo si algún partido de un post
    pendiente se ha aplazado/suspendido o ya ha terminado; None si se puede publicar."""
    sel = post.get("sel") or []
    if not sel or post.get("verde_de") or post.get("resultado"):
        return None
    directo = leer(DATOS / "en_directo.json", {}) or {}
    fuera = partidos_fuera()
    for s in sel:
        fid = str(s).split("|")[0]
        if fid.isdigit() and int(fid) in fuera:
            return f"partido {fid} bloqueado en bet365"
        e = (directo.get(fid) or {}).get("estado")
        if e in ("PST", "CANC", "ABD", "AWD", "WO"):
            return f"partido {fid} aplazado o suspendido ({e})"
        if e in ("FT", "AET", "PEN"):
            return f"partido {fid} ya terminado"
        # 10/11: partido movido a otro día (estado NS pero fecha nueva; Badajoz–Tenerife pasó al 18/11)
        nueva = fechas_calendario().get(fid)
        try:
            dia_post = datetime.fromisoformat(post["fecha"][:16]).date()
            if nueva and not post.get("varios_dias") and fecha(nueva).astimezone(MADRID).date() > dia_post + timedelta(days=1):   # 21/11: boletos de Marcos de sáb a lun
                return f"partido {fid} movido al {fecha(nueva).astimezone(MADRID).strftime('%d/%m')}"
        except (KeyError, ValueError):
            pass
    return None


def fechas_calendario():
    """10/11: id de partido → fecha actual según datos/calendario_*.json."""
    out = {}
    for f in DATOS.glob("calendario_*.json"):
        d = leer(f, []) or []
        for x in (d if isinstance(d, list) else d.get("response", [])):
            try:
                out[str(x["fixture"]["id"])] = x["fixture"]["date"]
            except (KeyError, TypeError):
                pass
    return out


def guardar_cuota_api(restantes, limite):
    """11/11: lo que queda de la cuota diaria de API-Football (datos/api_cuota.json), para que el vigilante avise.
    Solo se escribe cada 25 peticiones o cuando quedan pocas (no en cada llamada)."""
    try:
        if restantes % 25 and restantes > 500:
            return
        (DATOS / "api_cuota.json").write_text(json.dumps(
            {"restantes": restantes, "limite": int(limite) if limite else None,
             "hora": datetime.now(MADRID).strftime("%Y-%m-%dT%H:%M")}) + "\n", encoding="utf-8")
    except Exception:
        pass


def leer(ruta, defecto=None):
    try:
        return json.loads(Path(ruta).read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return defecto


NOTAS_POR_PASADA = 300   # 01/11: 15 peticiones a la API por pasada


def escribir(ruta, datos):
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(datos, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def ahora():
    return datetime.now(timezone.utc)


def fecha(iso):
    return datetime.fromisoformat(iso.replace("Z", "+00:00"))


def num(v):
    """Convierte valores de la API ('55%', None, '1.23') en número."""
    if v is None:
        return None
    if isinstance(v, (int, float)):
        return v
    try:
        return float(str(v).replace("%", "").strip())
    except ValueError:
        return None


def slug(texto):
    t = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")


def media(valores, dec=1):
    v = [x for x in valores if x is not None]
    return round(sum(v) / len(v), dec) if v else None


def pct(cond, total):
    return f"{round(100 * cond / total)}%" if total else "–"


def f(v, dec=1):
    if v is None:
        return "–"
    if isinstance(v, float):
        return f"{v:.{dec}f}".replace(".", ",")
    return str(v)


# ---------------------------------------------------------------- recogida


STATS_CLAVE = {
    "Corner Kicks": "corners",
    "Total Shots": "tiros",
    "Shots on Goal": "a_puerta",
    "Fouls": "faltas",
    "Yellow Cards": "amarillas",
    "Red Cards": "rojas",
    "Ball Possession": "posesion",
    "Offsides": "fueras_juego",
    "expected_goals": "xg",
    "Goalkeeper Saves": "paradas",
}


def recortar_partido(p):
    """Se queda solo con lo que usan los informes, para que los datos ocupen poco."""
    fx, tm = p["fixture"], p["teams"]
    reg = {
        "id": fx["id"],
        "fecha": fx["date"],
        "estado": fx["status"]["short"],
        "liga": p["league"]["id"],
        "jornada": p["league"].get("round"),
        "local": {"id": tm["home"]["id"], "nombre": tm["home"]["name"]},
        "visitante": {"id": tm["away"]["id"], "nombre": tm["away"]["name"]},
        "goles": [p["goals"]["home"], p["goals"]["away"]],
        "descanso": [p["score"]["halftime"]["home"], p["score"]["halftime"]["away"]],
        # marcador a los 90 min (las apuestas no cuentan la prórroga); API-Football lo da en score.fulltime
        "goles_90": [((p.get("score") or {}).get("fulltime") or {}).get("home"),
                     ((p.get("score") or {}).get("fulltime") or {}).get("away")],
        "stats": {},
        "eventos": [],
        "jugadores": {},
    }
    for bloque in p.get("statistics") or []:
        d = {}
        for s in bloque.get("statistics") or []:
            if s.get("type") in STATS_CLAVE:
                d[STATS_CLAVE[s["type"]]] = num(s.get("value"))
        reg["stats"][str(bloque["team"]["id"])] = d
    for e in p.get("events") or []:
        if e.get("type") not in ("Goal", "Card", "subst"):
            continue
        if "shootout" in str(e.get("comments") or "").lower():
            continue
        reg["eventos"].append({
            "min": (e.get("time") or {}).get("elapsed"),
            "extra": (e.get("time") or {}).get("extra"),
            "equipo": (e.get("team") or {}).get("id"),
            "tipo": e["type"],
            "detalle": e.get("detail"),
            "jugador": (e.get("player") or {}).get("name"),
            # subst: el que entra/sale; Goal: el que asiste (para contar goles y asistencias solo de los 90 min)
            **({"otro": (e.get("assist") or {}).get("name")} if e.get("type") in ("subst", "Goal") else {}),
        })
    for bloque in p.get("players") or []:
        lista = []
        for j in bloque.get("players") or []:
            s = (j.get("statistics") or [{}])[0]
            g = s.get("games") or {}
            lista.append({
                "id": j["player"]["id"],
                "nombre": j["player"]["name"],
                "min": g.get("minutes") or 0,
                "pos": g.get("position"),
                "goles": (s.get("goals") or {}).get("total") or 0,
                "asist": (s.get("goals") or {}).get("assists") or 0,
                "tiros": (s.get("shots") or {}).get("total") or 0,
                "a_puerta": (s.get("shots") or {}).get("on") or 0,
                "faltas_c": (s.get("fouls") or {}).get("committed") or 0,
                "faltas_r": (s.get("fouls") or {}).get("drawn") or 0,
                "amarillas": (s.get("cards") or {}).get("yellow") or 0,
                "rojas": (s.get("cards") or {}).get("red") or 0,
                "paradas": (s.get("goals") or {}).get("saves") or 0,
                # 01/11 (Marcos): la nota de cada jugador, para saber quiénes son los clave de cada equipo
                **({"nota": round(float(g["rating"]), 1)} if g.get("rating") else {}),
            })
        reg["jugadores"][str(bloque["team"]["id"])] = lista
    return quitar_goles_anulados(reg)


GOLES_ANULADOS = DATOS / "goles_anulados.json"


def quitar_goles_anulados(reg):
    """30/10 (Marcos): goles que la API da por buenos pero el VAR anuló (Espanyol en Villarreal, 30/10).
    datos/goles_anulados.json: {"<id partido>": [{"equipo": <id>, "min": <minuto>}]}. Se quita el gol del
    marcador, del descanso, de los 90 min, de los eventos y al goleador. Si la API ya lo quitó, no hace nada."""
    for g in (leer(GOLES_ANULADOS, {}) or {}).get(str(reg["id"])) or []:
        ev = next((e for e in reg["eventos"] if e["tipo"] == "Goal" and e["equipo"] == g["equipo"]
                   and e["min"] == g["min"]), None)
        if not ev:
            continue
        reg["eventos"].remove(ev)
        lado = 0 if reg["local"]["id"] == g["equipo"] else 1
        if "Own Goal" in str(ev.get("detalle")):
            lado = 1 - lado
        claves = ["goles"] + (["goles_90"] if g["min"] <= 90 else []) + (["descanso"] if g["min"] <= 45 else [])
        for k in claves:
            if reg.get(k) and reg[k][lado]:
                reg[k][lado] -= 1
        for j in reg["jugadores"].get(str(g["equipo"])) or []:
            if j["nombre"] == ev.get("jugador") and j["goles"]:
                j["goles"] -= 1
            if ev.get("otro") and j["nombre"] == ev["otro"] and j["asist"]:
                j["asist"] -= 1
    return reg


def extraer_corners_por_parte(resp):
    """Lee la respuesta de fixtures/statistics?half=true y saca córners por parte.

    Se busca en cualquier lista de estadísticas que traiga la respuesta, para no
    depender del nombre exacto del campo."""
    salida = {}
    for bloque in resp or []:
        eq = str((bloque.get("team") or {}).get("id"))
        d = {}
        for clave, valor in bloque.items():
            if not isinstance(valor, list):
                continue
            for s in valor:
                if isinstance(s, dict) and s.get("type") == "Corner Kicks":
                    d[clave] = num(s.get("value"))
        salida[eq] = d
    return salida


def extraer_stats_por_parte(resp):
    """Todas las estadísticas por parte (fixtures/statistics?half=true): {equipo: {campo: {"1h": n, "2h": n}}}.
    1ª + 2ª parte = los 90 minutos (la prórroga no entra: las apuestas se cierran a los 90)."""
    salida = {}
    for bloque in resp or []:
        eq = str((bloque.get("team") or {}).get("id"))
        d = {}
        for clave, valor in bloque.items():
            parte = "1h" if clave.endswith("_1h") else "2h" if clave.endswith("_2h") else None
            if not parte or not isinstance(valor, list):
                continue
            for s in valor:
                campo = STATS_CLAVE.get((s or {}).get("type")) if isinstance(s, dict) else None
                if campo and campo not in ("posesion", "xg"):
                    d.setdefault(campo, {})[parte] = num(s.get("value"))
        salida[eq] = d
    return salida


def recoger(api):
    PARTIDOS.mkdir(parents=True, exist_ok=True)
    EXTRA.mkdir(parents=True, exist_ok=True)
    calendario = {}

    # 1) Calendario completo de cada competición (1 petición por competición)
    nuestros = set()   # equipos de nuestras ligas (las copas van después: solo sus partidos)
    for liga, nombre in sorted(COMPETICIONES.items(), key=lambda x: x[0] in COPAS):
        lista = api.get("fixtures", league=liga, season=TEMPORADA)
        if liga in COPAS:   # fuera los partidos sin ningún equipo nuestro (aficionados, categorías bajas)
            # 09/11 (Marcos: «mételos también»): de la Copa del Rey, también los partidos de los próximos 7 días
            # entre equipos de categorías bajas (Jaén–Mijas…); los ya jugados de esos no se descargan
            limite = (datetime.now(MADRID) + timedelta(days=7)).strftime("%Y-%m-%d")
            lista = [p for p in lista if p["teams"]["home"]["id"] in nuestros or p["teams"]["away"]["id"] in nuestros
                     or (liga == 143 and p["fixture"]["status"]["short"] in ("NS", "TBD")
                         and p["fixture"]["date"][:10] <= limite)]
        print(f"- {nombre}: {len(lista)} partidos en el calendario")
        if lista:
            escribir(DATOS / f"calendario_{liga}.json", lista)
        else:
            lista = leer(DATOS / f"calendario_{liga}.json", [])
        for p in lista:
            calendario[p["fixture"]["id"]] = p
            if liga not in COPAS:
                nuestros.update((p["teams"]["home"]["id"], p["teams"]["away"]["id"]))

    # 2) Partidos terminados que aún no tenemos: detalle completo en lotes de 20
    pendientes = [
        fid for fid, p in calendario.items()
        if p["fixture"]["status"]["short"] in TERMINADOS
        and not (PARTIDOS / f"{fid}.json").exists()
    ]
    pendientes.sort(key=lambda i: calendario[i]["fixture"]["date"], reverse=True)
    print(f"- Partidos terminados nuevos por descargar: {len(pendientes)}")
    nuevos = 0
    for i in range(0, len(pendientes), 20):
        lote = pendientes[i:i + 20]
        for p in api.get("fixtures", ids="-".join(map(str, lote))):
            reg = recortar_partido(p)
            # Córners por parte (1 petición por partido)
            mitades = api.get("fixtures/statistics", fixture=reg["id"], half="true")
            reg["corners_partes"] = extraer_corners_por_parte(mitades)
            reg["stats_partes"] = extraer_stats_por_parte(mitades)
            if nuevos == 0:
                print("  muestra de estadísticas por parte:",
                      json.dumps(mitades, ensure_ascii=False)[:600])
            escribir(PARTIDOS / f"{reg['id']}.json", reg)
            nuevos += 1
    print(f"- Guardados {nuevos} partidos nuevos")

    # 2b) 01/11: notas de los jugadores en los partidos que ya teníamos (como mucho 300 por pasada, recientes primero)
    sin_nota = []
    for ruta in PARTIDOS.glob("*.json"):
        reg = leer(ruta, {}) or {}
        js = [j for l in (reg.get("jugadores") or {}).values() for j in l]
        if js and not any("nota" in j for j in js) and not reg.get("sin_notas"):
            sin_nota.append((reg.get("fecha", ""), reg["id"]))
    sin_nota = [fid for _, fid in sorted(sin_nota, reverse=True)[:NOTAS_POR_PASADA]]
    puestas = 0
    for i in range(0, len(sin_nota), 20):
        for p in api.get("fixtures", ids="-".join(map(str, sin_nota[i:i + 20]))) or []:
            nuevo = recortar_partido(p)
            ruta = PARTIDOS / f"{nuevo['id']}.json"
            reg = leer(ruta, {}) or {}
            notas = {j["id"]: j["nota"] for l in nuevo["jugadores"].values() for j in l if "nota" in j}
            if not notas:
                reg["sin_notas"] = True   # la API no tiene notas de este partido: no se vuelve a pedir
            for l in (reg.get("jugadores") or {}).values():
                for j in l:
                    if j["id"] in notas:
                        j["nota"] = notas[j["id"]]
            escribir(ruta, reg)
            puestas += 1
    print(f"- Notas de jugadores añadidas a {puestas} partidos (quedan {max(0, len(sin_nota) - puestas)} de esta tanda)")

    # 3) Próximos partidos: lesiones, cuotas Bet365 y enfrentamientos directos
    limite = ahora() + timedelta(days=DIAS_VISTA)
    proximos = [
        p for p in calendario.values()
        if p["fixture"]["status"]["short"] in ("NS", "TBD")
        and ahora() - timedelta(hours=3) < fecha(p["fixture"]["date"]) < limite
    ]
    proximos.sort(key=lambda p: p["fixture"]["date"])
    print(f"- Próximos partidos en {DIAS_VISTA} días: {len(proximos)}")
    # 03/11 (Marcos): bandera del país de cada equipo en los posts; los de copas europeas que no tenemos, a la API
    try:
        import semana
        paises = leer(DATOS / "paises_equipos.json", {}) or {}
        pedidos = 0
        for p in proximos:
            if p["league"]["id"] not in (2, 3, 848):
                continue
            for lado in ("home", "away"):
                t = p["teams"][lado]
                if pedidos >= 40 or semana.pais_equipo(t["name"]) or t["name"] in paises:
                    continue
                r = api.get("teams", id=t["id"]) or []
                pedidos += 1
                if r and (r[0].get("team") or {}).get("country"):
                    paises[t["name"]] = r[0]["team"]["country"]
        if pedidos:
            escribir(DATOS / "paises_equipos.json", paises)
            print(f"- Países de equipos pedidos a la API: {pedidos}")
    except Exception as e:
        print("países de equipos:", str(e)[:150])
    for p in proximos:
        fid = p["fixture"]["id"]
        ruta = EXTRA / f"{fid}.json"
        ex = leer(ruta, {})
        # los partidos lejanos (más de 3 días) cambian poco: se refrescan una vez al día, no cada 6 h
        horas = HORAS_REFRESCO if fecha(p["fixture"]["date"]) - ahora() < timedelta(days=3) else 24
        reciente = (ex.get("actualizado") and ahora() - fecha(ex["actualizado"]) < timedelta(hours=horas)
                    and ex.get("cuotas_version") == CUOTAS_VERSION)
        if not reciente:
            ex["lesiones"] = [
                {"equipo": l["team"]["id"], "jugador": l["player"]["name"],
                 "tipo": l["player"].get("type"), "motivo": l["player"].get("reason")}
                for l in api.get("injuries", fixture=fid)
            ]
            cuotas = api.get("odds", fixture=fid)   # todas las casas: bet365 + media del resto
            if cuotas:
                ex["cuotas"], ex["cuotas_otras"] = recortar_cuotas_casas(cuotas)
                if not ex["cuotas"]:   # por si la respuesta sin filtro no trae bet365
                    ex["cuotas"] = recortar_cuotas(api.get("odds", fixture=fid, bookmaker=BET365))
                ex["cuotas_hora"] = ahora().isoformat()
                ex["cuotas_version"] = CUOTAS_VERSION
                # historial de la cuota de bet365 (para ver si sube o baja)
                hist_c = ex.setdefault("cuotas_hist", {})
                for m, ops in (ex["cuotas"] or {}).items():
                    for o, c in ops:
                        serie = hist_c.setdefault(f"{m}|{o}", [])
                        if not serie or serie[-1][1] != c:
                            serie.append([ahora().isoformat()[:16], c])
            pred = api.get("predictions", fixture=fid)
            if pred:
                pr = pred[0].get("predictions") or {}
                pc = pr.get("percent") or {}
                ex["prediccion"] = {"local": pc.get("home"), "empate": pc.get("draw"), "visitante": pc.get("away"),
                                    "consejo": pr.get("advice"), "ganador": (pr.get("winner") or {}).get("name")}
            ex["actualizado"] = ahora().isoformat()
        if "h2h" not in ex:
            a, b = p["teams"]["home"]["id"], p["teams"]["away"]["id"]
            ex["h2h"] = [
                {"fecha": h["fixture"]["date"][:10], "liga": h["league"]["name"],
                 "local": h["teams"]["home"]["name"], "visitante": h["teams"]["away"]["name"],
                 "goles": [h["goals"]["home"], h["goals"]["away"]]}
                for h in api.get("fixtures/headtohead", h2h=f"{a}-{b}", last=6)
                if h["fixture"]["status"]["short"] in TERMINADOS
            ]
        ex["partido"] = p
        escribir(ruta, ex)

    try:
        goleadores(api)
    except LimiteAlcanzado:
        raise
    except Exception as e:
        print(f"  ! goleadores: {e}")

    # Limpia datos de partidos que ya pasaron
    for ruta in EXTRA.glob("*.json"):
        ex = leer(ruta, {})
        try:
            if fecha(ex["partido"]["fixture"]["date"]) < ahora() - timedelta(hours=6):
                ruta.unlink()
        except (KeyError, TypeError):
            ruta.unlink()
    return proximos


CUOTAS_VERSION = 3   # súbelo al cambiar MERCADOS: fuerza a volver a pedir las cuotas

MERCADOS = [
    "Match Winner", "Double Chance", "Both Teams Score", "Goals Over/Under",
    "Goals Over/Under First Half", "Total - Home", "Total - Away",
    "Corners Over Under", "Corners 1x2", "Total Corners", "Cards Over/Under",
    "Home Team Score a Goal", "Away Team Score a Goal", "First Half Winner",
    # --- goles por partes
    "Goals Over/Under - Second Half", "Both Teams Score - First Half", "Both Teams To Score - Second Half",
    "To Win Either Half", "To Score In Both Halves By Teams", "Win Both Halves",
    "Home Team Score a Goal (1st Half)", "Home Team Score a Goal (2nd Half)",
    "Away Team Score a Goal (1st Half)", "Away Team Score a Goal (2nd Half)",
    "Results/Both Teams Score", "Total Goals/Both Teams To Score",
    # --- estadísticas por equipo y por partes
    "Home Corners Over/Under", "Away Corners Over/Under", "Total Corners (1st Half)", "Total Corners (2nd Half)",
    "Home Team Total Cards", "Away Team Total Cards", "Yellow Over/Under",
    "Home Team Yellow Cards", "Away Team Yellow Cards", "Both Teams to Receive a Card",
    "Total ShotOnGoal", "Home Total ShotOnGoal", "Away Total ShotOnGoal", "ShotOnTarget 1x2",
    "Home Shots On Target", "Away Shots On Target",
    "Total Shots", "Shots. Home Total", "Shots. Away Total", "Shots.1x2",
    "Fouls. Total", "Fouls. Home Total", "Fouls. Away Total",
    "Offsides Total", "Offsides Home Total", "Offsides Away Total",
    "Saves O/U Home", "Saves O/U Away",
    # --- jugadores
    "Player Shots On Target Total", "Player Shots Total", "Player Shots On Target",
    "Home Player Shots On Target Total", "Away Player Shots On Target Total",
    "Home Player Shots Total", "Away Player Shots Total", "Home Player Shots", "Away Player Shots",
    "Player Fouls Committed", "Home Player Fouls Committed", "Away Player Fouls Committed",
    "Goalkeeper Saves", "Home Goalkeeper Saves", "Away Goalkeeper Saves",
    "Player to be booked", "Anytime Goal Scorer", "Player to Score or Assist",
]


def recortar_cuotas(resp):
    bets = {}
    for item in resp:
        for casa in item.get("bookmakers") or []:
            for b in casa.get("bets") or []:
                if b.get("name") in MERCADOS:
                    bets[b["name"]] = [[v.get("value"), v.get("odd")] for v in b.get("values") or []]
    return bets


def recortar_cuotas_casas(resp):
    """(cuotas de bet365, mediana del resto de casas) por mercado y opción."""
    b365, otras = {}, {}
    for item in resp:
        for casa in item.get("bookmakers") or []:
            for b in casa.get("bets") or []:
                if b.get("name") not in MERCADOS:
                    continue
                if casa.get("id") == BET365:
                    b365[b["name"]] = [[v.get("value"), v.get("odd")] for v in b.get("values") or []]
                else:
                    for v in b.get("values") or []:
                        try:
                            otras.setdefault(b["name"], {}).setdefault(str(v.get("value")), []).append(float(v.get("odd")))
                        except (TypeError, ValueError):
                            pass
    med = {m: {o: sorted(l)[len(l) // 2] for o, l in ops.items() if l} for m, ops in otras.items()}
    return b365, med


def goleadores(api):
    """Máximos goleadores y asistentes de las 5 grandes (una vez al día)."""
    ruta = DATOS / "goleadores.json"
    g = leer(ruta, {}) or {}
    if g.get("dia") == ahora().strftime("%Y-%m-%d"):
        return
    salida = {"dia": ahora().strftime("%Y-%m-%d"), "ligas": {}}
    for liga in (140, 39, 135, 78, 61):
        fila = {}
        for clave, ruta_api in (("goles", "players/topscorers"), ("asistencias", "players/topassists")):
            lista = []
            for r in api.get(ruta_api, league=liga, season=TEMPORADA)[:15]:
                st = (r.get("statistics") or [{}])[0]
                lista.append({"jugador": r["player"]["name"], "foto": r["player"].get("photo"),
                              "equipo": (st.get("team") or {}).get("name"),
                              "partidos": (st.get("games") or {}).get("appearences"),
                              "goles": (st.get("goals") or {}).get("total"),
                              "asistencias": (st.get("goals") or {}).get("assists")})
            fila[clave] = lista
        salida["ligas"][COMPETICIONES[liga]] = fila
    escribir(ruta, salida)


# ---------------------------------------------------------------- análisis


def partidos_guardados():
    return [leer(r) for r in PARTIDOS.glob("*.json")]


def por_equipo(todos):
    idx = defaultdict(list)
    for p in todos:
        if not p:
            continue
        idx[p["local"]["id"]].append(p)
        idx[p["visitante"]["id"]].append(p)
    for lista in idx.values():
        lista.sort(key=lambda p: p["fecha"], reverse=True)
    return idx


TRAMOS = [(1, 15), (16, 30), (31, 45), (46, 60), (61, 75), (76, 90)]


def tramo(minuto):
    m = minuto or 0
    for a, b in TRAMOS:
        if m <= b:
            return f"{a}-{b}"
    return "76-90"


def goles_por_equipo(p):
    """Devuelve lista de (minuto, id_equipo_que_marca), comprobando el marcador final."""
    goles = [e for e in p["eventos"] if e["tipo"] == "Goal" and e["detalle"] != "Missed Penalty"]
    loc, vis = p["local"]["id"], p["visitante"]["id"]
    otro = {loc: vis, vis: loc}

    def asignar(propio_al_rival):
        res = []
        for e in goles:
            eq = e["equipo"]
            if e["detalle"] == "Own Goal" and propio_al_rival:
                eq = otro.get(eq, eq)
            res.append((e["min"], eq))
        return res

    for opcion in (True, False):
        res = asignar(opcion)
        if [sum(1 for _, q in res if q == loc), sum(1 for _, q in res if q == vis)] == p["goles"]:
            return res
    return asignar(True)


def corners_parte(p, eq):
    d = (p.get("corners_partes") or {}).get(str(eq)) or {}
    p1 = p2 = None
    for clave, v in d.items():
        k = clave.lower()
        if "1" in k or "first" in k:
            p1 = v
        elif "2" in k or "second" in k:
            p2 = v
    if not d:
        return None, None
    return p1 or 0, p2 or 0


def resumen_equipo(eq, partidos):
    n = len(partidos)
    r = defaultdict(list)
    res = []
    goles_tramo_f = defaultdict(int)
    goles_tramo_c = defaultdict(int)
    tarj_tramo = defaultdict(int)
    gf1 = gf2 = gc1 = gc2 = 0
    for p in partidos:
        local = p["local"]["id"] == eq
        rival = p["visitante"] if local else p["local"]
        gf, gc = (p["goles"] if local else p["goles"][::-1])
        hf, hc = (p["descanso"] if local else p["descanso"][::-1])
        res.append("V" if gf > gc else "E" if gf == gc else "D")
        r["gf"].append(gf)
        r["gc"].append(gc)
        r["total"].append(gf + gc)
        r["ambos"].append(gf > 0 and gc > 0)
        if hf is not None and hc is not None:
            gf1 += hf
            gc1 += hc
            gf2 += gf - hf
            gc2 += gc - hc
        mio = p["stats"].get(str(eq)) or {}
        suyo = p["stats"].get(str(rival["id"])) or {}
        for k in ("corners", "tiros", "a_puerta", "faltas", "amarillas", "rojas", "posesion", "xg"):
            a, b = mio.get(k), suyo.get(k)
            # La API deja vacías las tarjetas y córners cuando son 0
            if k in ("amarillas", "rojas", "corners"):
                a = (a or 0) if mio else None
                b = (b or 0) if suyo else None
            r[k].append(a)
            r[k + "_c"].append(b)
        if mio and suyo:
            r["corners_total"].append((mio.get("corners") or 0) + (suyo.get("corners") or 0))
        c1, c2 = corners_parte(p, eq)
        r1, r2 = corners_parte(p, rival["id"])
        r["corners_1p"].append(c1)
        r["corners_2p"].append(c2)
        if c1 is not None and r1 is not None:
            r["corners_total_1p"].append(c1 + r1)
        if c2 is not None and r2 is not None:
            r["corners_total_2p"].append(c2 + r2)
        tarjetas = 0
        for e in p["eventos"]:
            if e["tipo"] == "Card" and e["equipo"] == eq:
                tarj_tramo[tramo(e["min"])] += 1
                tarjetas += 1
        r["tarjetas_eventos"].append(tarjetas)
        for m, q in goles_por_equipo(p):
            (goles_tramo_f if q == eq else goles_tramo_c)[tramo(m)] += 1
    tot = r["total"]
    ct = r["corners_total"]
    return {
        "n": n,
        "forma": "".join(res[:5]),
        "balance": f"{res.count('V')}V {res.count('E')}E {res.count('D')}D",
        "gf": media(r["gf"], 2), "gc": media(r["gc"], 2),
        "gf_1p": round(gf1 / n, 2) if n else None, "gf_2p": round(gf2 / n, 2) if n else None,
        "gc_1p": round(gc1 / n, 2) if n else None, "gc_2p": round(gc2 / n, 2) if n else None,
        "o15": pct(sum(t > 1 for t in tot), n), "o25": pct(sum(t > 2 for t in tot), n),
        "o35": pct(sum(t > 3 for t in tot), n), "btts": pct(sum(r["ambos"]), n),
        "porteria_cero": pct(sum(g == 0 for g in r["gc"]), n),
        "sin_marcar": pct(sum(g == 0 for g in r["gf"]), n),
        "corners": media(r["corners"]), "corners_c": media(r["corners_c"]),
        "corners_total": media(ct),
        "corners_1p": media(r["corners_1p"]), "corners_2p": media(r["corners_2p"]),
        "corners_total_1p": media(r["corners_total_1p"]), "corners_total_2p": media(r["corners_total_2p"]),
        "c_o85": pct(sum(c > 8 for c in ct), len(ct)), "c_o95": pct(sum(c > 9 for c in ct), len(ct)),
        "c_o105": pct(sum(c > 10 for c in ct), len(ct)),
        "tiros": media(r["tiros"]), "tiros_c": media(r["tiros_c"]),
        "a_puerta": media(r["a_puerta"]), "a_puerta_c": media(r["a_puerta_c"]),
        "xg": media(r["xg"], 2), "xg_c": media(r["xg_c"], 2),
        "faltas": media(r["faltas"]), "faltas_c": media(r["faltas_c"]),
        "amarillas": media(r["amarillas"]), "amarillas_c": media(r["amarillas_c"]),
        "rojas": media(r["rojas"], 2),
        "posesion": media(r["posesion"], 0),
        "goles_tramo_f": dict(goles_tramo_f), "goles_tramo_c": dict(goles_tramo_c),
        "tarjetas_tramo": dict(tarj_tramo),
    }


def jugadores_equipo(eq, partidos):
    acc = {}
    for p in partidos:
        for j in p["jugadores"].get(str(eq)) or []:
            if not j["min"]:
                continue
            a = acc.setdefault(j["id"], {"nombre": j["nombre"], "pos": j["pos"], "pj": 0, "min": 0,
                                         "goles": 0, "asist": 0, "tiros": 0, "a_puerta": 0,
                                         "faltas_c": 0, "faltas_r": 0, "amarillas": 0, "rojas": 0})
            a["pj"] += 1
            for k in ("min", "goles", "asist", "tiros", "a_puerta", "faltas_c", "faltas_r", "amarillas", "rojas"):
                a[k] += j[k] or 0
    return sorted(acc.values(), key=lambda a: a["min"], reverse=True)


# ---------------------------------------------------------------- informes


def tabla_equipos(nl, nv, rl, rv, rl_casa, rv_fuera):
    filas = [
        ("Partidos analizados", "n", 0),
        ("Forma (últimos 5)", "forma", 0),
        ("Balance", "balance", 0),
        ("Goles a favor / partido", "gf", 2),
        ("Goles en contra / partido", "gc", 2),
        ("Goles a favor 1ª parte", "gf_1p", 2),
        ("Goles a favor 2ª parte", "gf_2p", 2),
        ("Goles en contra 1ª parte", "gc_1p", 2),
        ("Goles en contra 2ª parte", "gc_2p", 2),
        ("Más de 1,5 goles", "o15", 0),
        ("Más de 2,5 goles", "o25", 0),
        ("Más de 3,5 goles", "o35", 0),
        ("Ambos marcan", "btts", 0),
        ("Portería a cero", "porteria_cero", 0),
        ("Se queda sin marcar", "sin_marcar", 0),
        ("xG a favor", "xg", 2),
        ("xG en contra", "xg_c", 2),
        ("Tiros / partido", "tiros", 1),
        ("Tiros a puerta / partido", "a_puerta", 1),
        ("Tiros recibidos", "tiros_c", 1),
        ("Tiros a puerta recibidos", "a_puerta_c", 1),
        ("Posesión media %", "posesion", 0),
        ("Córners a favor", "corners", 1),
        ("Córners en contra", "corners_c", 1),
        ("Córners a favor 1ª parte", "corners_1p", 1),
        ("Córners a favor 2ª parte", "corners_2p", 1),
        ("Córners totales del partido", "corners_total", 1),
        ("Córners totales 1ª parte", "corners_total_1p", 1),
        ("Córners totales 2ª parte", "corners_total_2p", 1),
        ("Más de 8,5 córners", "c_o85", 0),
        ("Más de 9,5 córners", "c_o95", 0),
        ("Más de 10,5 córners", "c_o105", 0),
        ("Faltas cometidas", "faltas", 1),
        ("Faltas recibidas", "faltas_c", 1),
        ("Amarillas propias", "amarillas", 1),
        ("Amarillas del rival", "amarillas_c", 1),
        ("Rojas / partido", "rojas", 2),
    ]
    out = [f"| | {nl} (total) | {nl} en casa | {nv} (total) | {nv} fuera |",
           "|---|---|---|---|---|"]
    for etiqueta, k, dec in filas:
        out.append(f"| {etiqueta} | " + " | ".join(f(r.get(k), dec) for r in (rl, rl_casa, rv, rv_fuera)) + " |")
    return "\n".join(out)


def tabla_tramos(nl, nv, rl, rv):
    cab = "| Tramo | " + " | ".join([f"Goles {nl}", f"Recibe {nl}", f"Tarjetas {nl}",
                                     f"Goles {nv}", f"Recibe {nv}", f"Tarjetas {nv}"]) + " |"
    out = [cab, "|---|---|---|---|---|---|---|"]
    for a, b in TRAMOS:
        t = f"{a}-{b}"
        vals = [rl["goles_tramo_f"].get(t, 0), rl["goles_tramo_c"].get(t, 0), rl["tarjetas_tramo"].get(t, 0),
                rv["goles_tramo_f"].get(t, 0), rv["goles_tramo_c"].get(t, 0), rv["tarjetas_tramo"].get(t, 0)]
        out.append(f"| {t}' | " + " | ".join(map(str, vals)) + " |")
    out.append("\n_Totales de la temporada (el tramo 76-90 incluye el descuento)._")
    return "\n".join(out)


def tabla_jugadores(lista, maximo=20):
    out = ["| Jugador | Pos | PJ | Min | Goles | Asist | Tiros | Tiros/PJ | A puerta | A puerta/PJ "
           "| Faltas com. | Faltas rec. | Faltas rec./PJ | Amarillas | Rojas |",
           "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for j in lista[:maximo]:
        pj = j["pj"] or 1
        out.append(
            f"| {j['nombre']} | {j['pos'] or ''} | {j['pj']} | {j['min']} | {j['goles']} | {j['asist']} "
            f"| {j['tiros']} | {f(j['tiros'] / pj)} | {j['a_puerta']} | {f(j['a_puerta'] / pj)} "
            f"| {j['faltas_c']} | {j['faltas_r']} | {f(j['faltas_r'] / pj)} | {j['amarillas']} | {j['rojas']} |")
    return "\n".join(out)


def tabla_ultimos(eq, partidos, n=6):
    out = ["| Fecha | Comp. | Partido | Res. | Córners | Tiros (a puerta) | Amarillas |",
           "|---|---|---|---|---|---|---|"]
    for p in partidos[:n]:
        local = p["local"]["id"] == eq
        rival = p["visitante"] if local else p["local"]
        mio = p["stats"].get(str(eq)) or {}
        suyo = p["stats"].get(str(rival["id"])) or {}
        out.append(
            f"| {p['fecha'][:10]} | {COMPETICIONES.get(p['liga'], p['liga'])} "
            f"| {p['local']['nombre']} {p['goles'][0]}-{p['goles'][1]} {p['visitante']['nombre']} "
            f"| {'casa' if local else 'fuera'} "
            f"| {f(mio.get('corners'), 0)}-{f(suyo.get('corners'), 0)} "
            f"| {f(mio.get('tiros'), 0)} ({f(mio.get('a_puerta'), 0)}) - {f(suyo.get('tiros'), 0)} ({f(suyo.get('a_puerta'), 0)}) "
            f"| {f(mio.get('amarillas'), 0)}-{f(suyo.get('amarillas'), 0)} |")
    return "\n".join(out)


TRADUCCION_CUOTAS = {
    "Match Winner": "1X2", "Double Chance": "Doble oportunidad", "Both Teams Score": "Ambos marcan",
    "Goals Over/Under": "Goles más/menos", "Goals Over/Under First Half": "Goles 1ª parte más/menos",
    "Total - Home": "Goles del local", "Total - Away": "Goles del visitante",
    "Corners Over Under": "Córners más/menos", "Corners 1x2": "Córners 1X2", "Total Corners": "Córners totales",
    "Cards Over/Under": "Tarjetas más/menos", "Home Team Score a Goal": "Marca el local",
    "Away Team Score a Goal": "Marca el visitante", "First Half Winner": "1X2 descanso",
}


def traducir_opcion(v):
    t = str(v)
    for en, es in (("Home/Draw", "1X"), ("Home/Away", "12"), ("Draw/Away", "X2"),
                   ("Home", "1"), ("Draw", "X"), ("Away", "2"),
                   ("Over", "Más de"), ("Under", "Menos de"), ("Yes", "Sí"), ("No", "No"),
                   ("Exactly", "Exactamente")):
        if t == en or t.startswith(en + " "):
            return es + t[len(en):]
    return t


def bloque_cuotas(ex):
    cuotas = ex.get("cuotas")
    if not cuotas:
        return "_Bet365 aún no ha publicado cuotas para este partido (suelen salir unos días antes)._"
    out = [f"_Actualizadas: {fecha(ex['cuotas_hora']).astimezone(MADRID).strftime('%d/%m %H:%M')}_\n"]
    for mercado in MERCADOS:
        if mercado not in cuotas:
            continue
        nombre = TRADUCCION_CUOTAS.get(mercado, mercado)
        opciones = cuotas[mercado]
        lineas = agrupar_mas_menos(opciones)
        if lineas:
            out.append(f"- **{nombre}:**")
            for linea, mas, menos in lineas:
                out.append(f"    - {linea}: más **{mas or '–'}** · menos **{menos or '–'}**")
        else:
            vals = "  ·  ".join(f"{traducir_opcion(v)} **{o}**" for v, o in opciones)
            out.append(f"- **{nombre}:** {vals}")
    return "\n".join(out)


def agrupar_mas_menos(opciones):
    """Convierte opciones 'Over 2.5'/'Under 2.5' en filas ordenadas por línea.

    Se omiten las líneas sin interés (cuota de 1.03 o menos en un lado)."""
    filas = {}
    for v, o in opciones:
        m = re.match(r"^(Over|Under)\s+([\d.]+)$", str(v))
        if not m:
            return None
        lado, linea = m.group(1), float(m.group(2))
        filas.setdefault(linea, [None, None])[0 if lado == "Over" else 1] = o
    salida = []
    for linea in sorted(filas):
        mas, menos = filas[linea]
        if any(num(x) is not None and num(x) <= 1.03 for x in (mas, menos)):
            continue
        salida.append((f"{linea:g}".replace(".", ","), mas, menos))
    return salida


def informe(p, ex, idx):
    loc, vis = p["teams"]["home"], p["teams"]["away"]
    pl, pv = idx.get(loc["id"], []), idx.get(vis["id"], [])
    rl, rv = resumen_equipo(loc["id"], pl), resumen_equipo(vis["id"], pv)
    rl_casa = resumen_equipo(loc["id"], [x for x in pl if x["local"]["id"] == loc["id"]])
    rv_fuera = resumen_equipo(vis["id"], [x for x in pv if x["visitante"]["id"] == vis["id"]])
    hora = fecha(p["fixture"]["date"]).astimezone(MADRID)
    lineas = [
        f"# {loc['name']} – {vis['name']}",
        f"**{COMPETICIONES.get(p['league']['id'], p['league']['name'])}** · {p['league'].get('round', '')} · "
        f"{hora.strftime('%d/%m/%Y %H:%M')} (hora España)"
        + (f" · {p['fixture']['venue']['name']}" if (p['fixture'].get('venue') or {}).get('name') else ""),
        "",
        f"_Datos de esta temporada en todas las competiciones analizadas. Generado el "
        f"{ahora().astimezone(MADRID).strftime('%d/%m %H:%M')}._",
        "",
        "## Cuotas Bet365",
        bloque_cuotas(ex),
        "",
        "## Estadísticas de equipo",
        tabla_equipos(loc["name"], vis["name"], rl, rv, rl_casa, rv_fuera),
        "",
        "## Goles y tarjetas por tramos de minutos",
        tabla_tramos(loc["name"], vis["name"], rl, rv),
        "",
        "## Bajas y dudas",
    ]
    lesiones = ex.get("lesiones") or []
    if lesiones:
        for eq in (loc, vis):
            l = [x for x in lesiones if x["equipo"] == eq["id"]]
            if l:
                lineas.append(f"**{eq['name']}:** " + "; ".join(
                    f"{x['jugador']} ({'duda' if x['tipo'] == 'Questionable' else 'baja'}"
                    f"{', ' + x['motivo'] if x.get('motivo') else ''})" for x in l))
    else:
        lineas.append("_Sin bajas comunicadas por ahora._")
    lineas += ["", "## Enfrentamientos directos recientes"]
    if ex.get("h2h"):
        for h in ex["h2h"]:
            lineas.append(f"- {h['fecha']} · {h['liga']}: {h['local']} {h['goles'][0]}-{h['goles'][1]} {h['visitante']}")
    else:
        lineas.append("_Sin precedentes recientes._")
    for eq, partidos in ((loc, pl), (vis, pv)):
        lineas += ["", f"## Últimos partidos de {eq['name']}", tabla_ultimos(eq["id"], partidos),
                   "", f"## Jugadores de {eq['name']}", tabla_jugadores(jugadores_equipo(eq["id"], partidos))]
    return "\n".join(lineas) + "\n"


def generar_informes(proximos):
    idx = por_equipo(partidos_guardados())
    if INFORMES.exists():
        for viejo in INFORMES.glob("*.md"):
            viejo.unlink()
    INFORMES.mkdir(parents=True, exist_ok=True)
    resumen_json = []
    indice = ["# Próximos partidos", "",
              f"_Actualizado el {ahora().astimezone(MADRID).strftime('%d/%m/%Y %H:%M')} (hora España). "
              f"Partidos guardados en la base de datos: {sum(1 for _ in PARTIDOS.glob('*.json'))}._", ""]
    dia_actual = None
    for p in proximos:
        ex = leer(EXTRA / f"{p['fixture']['id']}.json", {})
        hora = fecha(p["fixture"]["date"]).astimezone(MADRID)
        nombre = f"{hora.strftime('%Y-%m-%d')}_{slug(p['teams']['home']['name'])}-vs-{slug(p['teams']['away']['name'])}.md"
        (INFORMES / nombre).write_text(informe(p, ex, idx), encoding="utf-8")
        dia = hora.strftime("%A %d/%m")
        if dia != dia_actual:
            indice += ["", f"## {traducir_dia(dia)}"]
            dia_actual = dia
        cuota = (ex.get("cuotas") or {}).get("Match Winner")
        txt_cuota = " · 1X2: " + " / ".join(o for _, o in cuota) if cuota else ""
        indice.append(f"- {hora.strftime('%H:%M')} · {COMPETICIONES.get(p['league']['id'], '')} · "
                      f"[{p['teams']['home']['name']} – {p['teams']['away']['name']}](informes/{nombre}){txt_cuota}")
        loc, vis = p["teams"]["home"]["id"], p["teams"]["away"]["id"]
        resumen_json.append({
            "id": p["fixture"]["id"], "fecha": p["fixture"]["date"],
            "competicion": COMPETICIONES.get(p["league"]["id"]),
            "local": p["teams"]["home"]["name"], "visitante": p["teams"]["away"]["name"],
            "stats_local": resumen_equipo(loc, idx.get(loc, [])),
            "stats_local_casa": resumen_equipo(loc, [x for x in idx.get(loc, []) if x["local"]["id"] == loc]),
            "stats_visitante": resumen_equipo(vis, idx.get(vis, [])),
            "stats_visitante_fuera": resumen_equipo(vis, [x for x in idx.get(vis, []) if x["visitante"]["id"] == vis]),
            "cuotas_bet365": ex.get("cuotas"), "lesiones": ex.get("lesiones"), "h2h": ex.get("h2h"),
            "informe": f"informes/{nombre}",
        })
    if not proximos:
        indice.append("_No hay partidos en los próximos días._")
    (RAIZ / "PROXIMOS_PARTIDOS.md").write_text("\n".join(indice) + "\n", encoding="utf-8")
    escribir(DATOS / "resumen_proximos.json", resumen_json)
    print(f"- Informes generados: {len(proximos)}")


DIAS = {"Monday": "Lunes", "Tuesday": "Martes", "Wednesday": "Miércoles", "Thursday": "Jueves",
        "Friday": "Viernes", "Saturday": "Sábado", "Sunday": "Domingo"}


def traducir_dia(texto):
    for en, es in DIAS.items():
        texto = texto.replace(en, es)
    return texto


# ---------------------------------------------------------------- inicio


def main():
    clave = os.environ.get("API_FOOTBALL_KEY")
    if not clave:
        sys.exit("Falta la variable API_FOOTBALL_KEY")
    api = API(clave)
    print(f"Temporada {TEMPORADA} · {len(COMPETICIONES)} competiciones")
    try:
        proximos = recoger(api)
    except LimiteAlcanzado:
        print("! Se alcanzó el tope de peticiones; se continúa en la próxima ejecución")
        proximos = []
        limite = ahora() + timedelta(days=DIAS_VISTA)
        for liga in COMPETICIONES:
            for p in leer(DATOS / f"calendario_{liga}.json", []):
                if p["fixture"]["status"]["short"] in ("NS", "TBD") and ahora() < fecha(p["fixture"]["date"]) < limite:
                    proximos.append(p)
        proximos.sort(key=lambda p: p["fixture"]["date"])
    generar_informes(proximos)
    print(f"Peticiones usadas en esta ejecución: {api.usadas}"
          + (f" · restantes hoy: {api.restantes}" if api.restantes is not None else ""))
    try:   # consumo de la API por día (para vigilar el plan)
        ruta = DATOS / "consumo_api.json"
        c = leer(ruta, {}) or {}
        dia = datetime.now(MADRID).strftime("%Y-%m-%d")
        d = c.setdefault(dia, {"usadas": 0, "ejecuciones": 0})
        d["usadas"] += api.usadas
        d["ejecuciones"] += 1
        if api.restantes is not None:
            d["restantes"] = api.restantes
        escribir(ruta, {k: c[k] for k in sorted(c)[-30:]})
    except Exception as e:
        print("consumo:", e)


if __name__ == "__main__":
    main()
