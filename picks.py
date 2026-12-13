"""
El Analista · selección de picks y combis.

Se ejecuta después de bot.py. Para cada partido próximo coge las cuotas de
Bet365 y las compara con lo que han hecho de verdad los dos equipos (y sus
jugadores) en sus últimos partidos: porcentaje de veces que se cumplió cada
apuesta. No usa ningún modelo inventado: solo cuotas reales y hechos contados.

Un pick de equipo/partido entra si:
- la cuota de Bet365 está entre CUOTA_MIN (1,25) y CUOTA_MAX (1,80),
- se cumplió en >= FREC_MIN (75 %) de los partidos de los dos equipos juntos,
- y en cada equipo por separado en >= FREC_EQUIPO (70 %),
- con al menos MIN_PARTIDOS de cada equipo,
- y la frecuencia real es mayor que la probabilidad que da la cuota (hay valor),
  pero no por más de VENTAJA_MAX (si no, suele ser una muestra engañosa).

Un pick de jugador entra si el jugador es titular fijo (60'+ en 4 de los 5
últimos partidos de su equipo, incluido el último), la cuota está entre 1,25 y
2,00 y lo cumplió en >= 75 % de sus últimos partidos jugando 60'+ (porteros 80').

Mercados: resultado, goles (también por partes y por equipo), ambos marcan,
córners (total, por equipo, por partes, 1x2), tarjetas (total, por equipo,
amarillas), tiros y tiros a puerta (total, por equipo, 1x2), faltas, fueras de
juego, paradas y jugadores (tiros, a puerta, faltas, amonestado, paradas, gol).
Nunca "menos de X goles" ni "sin empate" (doble oportunidad 12).

Cada pick lleva un "tipo" (goles, corners, tarjetas, tiros, faltas, jugador...)
y las combis no repiten tipo, para que no salgan todas del mismo mercado.

Genera:
- datos/picks.json  → picks, combis del día y combi de cada partido (cuota 9-11)
- PICKS.md          → lo mismo para leerlo
"""

import json
import unicodedata
from collections import defaultdict
from datetime import datetime, timezone

from bot import DATOS, EXTRA, MADRID, PARTIDOS, RAIZ, leer

CUOTA_MIN = 1.25
CUOTA_MAX = 1.80      # por encima, la muestra suele engañar (rivales de distinto nivel)
VENTAJA_MAX = 0.30    # si la estadística supera a la cuota por más de esto, se desconfía
FREC_MIN = 0.75
FREC_EQUIPO = 0.70
MIN_PARTIDOS = 5
ULTIMOS = 10          # partidos de cada equipo que se miran
JUG_CUOTA_MAX = 2.00
# Prueba con 186 partidos jugados (informes/prueba_mercados.md): los picks de jugador fallan más
# que los de equipo. Con ≥ 90 % aguantan los tiros (2+) y las paradas; tiros a puerta (1+) y
# faltas de jugador se quedan en ~70 % y fuera. Faltas de equipo: se pide más (85 %).
JUG_FREC_MIN = 0.80
# Más variedad (petición 25/10): tiros, tiros a puerta y faltas de jugador. Paradas fuera (a mano en bet365).
JUG_CAMPOS = {"tiros", "a_puerta", "faltas_c"}
JUG_FREC_CAMPO = {"tiros": 0.85, "a_puerta": 0.80, "faltas_c": 0.80}
FREC_TIPO = {"faltas": 0.85}
# Además de los últimos partidos, el local en casa y el visitante fuera (lecciones 9 y 10):
# con 3+ partidos en ese campo, cada uno tiene que cumplirlo al menos en este %.
FREC_CAMPO = 0.60
MIN_CAMPO = 3

# Para la combi del partido (cuota 9-11) se aceptan patas algo menos seguras
PARTIDO_CUOTA_MAX = 2.60
PARTIDO_FREC_MIN = 0.65
PARTIDO_RANGO = (10.0, 13.5)   # cuota "sumada"; bet365 la rebaja al ser del mismo partido → ~9-11

COMPETICION = {140: "LaLiga", 39: "Premier", 135: "Serie A", 78: "Bundesliga",
               61: "Ligue 1", 2: "Champions", 3: "Europa League", 848: "Conference",
               141: "Segunda", 40: "Championship", 88: "Eredivisie", 94: "Primeira Liga",
               143: "Copa del Rey", 48: "Carabao Cup", 45: "FA Cup", 137: "Coppa Italia", 81: "DFB-Pokal",
               66: "Coupe de France", 96: "Taça de Portugal", 90: "KNVB Beker",
               5: "Nations League", 525: "Champions Femenina",
               142: "Liga F", 95: "Segunda Liga", 138: "Serie C", 283: "Liga I", 120: "1. Division"}   # 09/11   # 08/11: parón de selecciones

TERMINADOS = {"FT", "AET", "PEN"}

# Nunca "menos de X goles" (ni del partido, ni de un equipo, ni por partes).
MERCADOS_GOLES = {"Goals Over/Under", "Goals Over/Under First Half", "Goals Over/Under - Second Half",
                  "Total - Home", "Total - Away"}


def es_sin_empate(mercado, opcion):
    """Solo excluye el 12; ganador, empate, 1X y X2 siguen permitidos."""
    mercado = str(mercado or "").strip().casefold()
    opcion = "".join(str(opcion or "").casefold().split())
    return (mercado == "double chance" and opcion in ("home/away", "away/home", "12", "1/2", "homeoraway")) or mercado in ("no draw", "sin empate")


def solo_para_pick(mercado, opcion):
    """16/11 (Marcos: «quiero que salga lo más probable… más de 2,5 goles si lo ves muy probable… muchas faltas»):
    mercados prohibidos en nuestras combis que SÍ valen para el pick suelto de Telegram si son muy probables
    (más de 2,5 goles o más y tarjetas totales del partido)."""
    o = str(opcion).strip()
    # 13/12 (reajuste del 11/12 21:42, Marcos: «sí»: vuelve «gol en la 1.ª parte (+0,5)»): la doble del Mainz y el
    # Rennes no salía porque comprobar_post aún lo tenía prohibido
    if mercado == "Goals Over/Under First Half" and o == "Over 0.5":
        return True
    if mercado in ("Cards Over/Under", "Total Cards") and o.startswith("Over"):
        return True
    if mercado in ("Goals Over/Under", "Total Goals/Both Teams To Score") and o.startswith(("Over", "o/yes")):
        try:
            return float(o.split()[-1]) >= 2.5
        except ValueError:
            return False
    return False


def excluido(mercado, opcion):
    """Fuera los 'menos de' (se entienden mal en redes y no le gustan) y los 'no'."""
    if es_sin_empate(mercado, opcion):
        return True
    o = str(opcion).strip()
    if o.startswith("Under") or o == "No":
        return True
    if "Saves" in mercado or "Goalkeeper" in mercado:   # porteros: se miran a mano en bet365 (la API a veces trae la línea desplazada)
        return True
    if mercado == "Total Goals/Both Teams To Score" and not o.startswith("o/yes"):
        return True
    # 05/11 (Marcos): los tiros del partido entero («Más de 27,5 tiros en …») no le gustan (los córners sí)
    if mercado in ("Total Shots", "Total ShotOnGoal"):
        return True
    # 12/11 (Marcos: «pasa lo mismo con las tarjetas»): nada de tarjetas totales del partido; mejor por equipo
    if mercado in ("Cards Over/Under", "Total Cards", "Cards Asian Handicap"):
        return True
    # 07/11 (Marcos): nada de «empate al descanso» / «gana al descanso» en las combis
    if mercado in ("First Half Winner", "HT/FT Double", "Halftime/Fulltime", "Half Time/Full Time"):
        return True
    # 05/11 (Marcos): nada de «gol en la 1ª parte» ni de «más de 2,5 goles» (o más) en el partido
    if mercado in ("Goals Over/Under First Half", "Both Teams Score - First Half"):
        return True
    if mercado in ("Goals Over/Under", "Total Goals/Both Teams To Score") and o.startswith(("Over", "o/yes")):
        try:
            if float(o.split()[-1]) >= 2.5:
                return True
        except ValueError:
            pass
    return False


# ------------------------------------------------------------ hechos por partido

def lado(p, eq):
    """Devuelve (goles a favor, goles en contra, 1ª parte a favor, 1ª parte en contra, id rival)."""
    loc = p["local"]["id"] == eq
    gf, gc = (p["goles"][0], p["goles"][1]) if loc else (p["goles"][1], p["goles"][0])
    d = p.get("descanso") or [None, None]
    hf, hc = (d[0], d[1]) if loc else (d[1], d[0])
    rival = p["visitante"]["id"] if loc else p["local"]["id"]
    return gf, gc, hf, hc, rival


def partes(p, eq):
    """Goles (a favor, en contra) en la 1ª y en la 2ª parte desde eq, o None."""
    gf, gc, hf, hc, _ = lado(p, eq)
    if hf is None or hc is None:
        return None
    return (hf, hc), (gf - hf, gc - hc)


def stat_eq(p, eq, campo):
    v = ((p.get("stats") or {}).get(str(eq)) or {}).get(campo)
    if v is None and campo == "rojas" and (p.get("stats") or {}).get(str(eq)):
        return 0
    return v


def stat_total(p, campo):
    s = p.get("stats") or {}
    if len(s) < 2:
        return None
    vals = [(v or {}).get(campo) for v in s.values()]
    if any(v is None for v in vals) and campo != "rojas":
        return None
    return sum(v or 0 for v in vals)


def tarjetas(p):
    a = stat_total(p, "amarillas")
    if a is None:
        return None
    return a + (stat_total(p, "rojas") or 0)


def tarjetas_eq(p, eq):
    a = stat_eq(p, eq, "amarillas")
    return None if a is None else a + (stat_eq(p, eq, "rojas") or 0)


def corners_parte(p, eq, parte):
    cp = (p.get("corners_partes") or {}).get(str(eq)) or {}
    return cp.get(f"statistics_{parte}")


# Mercados de estadística "Over/Under": nombre bet365 → (campo, ámbito)
#   ámbito: "total" (los dos equipos), "home"/"away" (el equipo local/visitante del próximo partido)
STATS_OU = {
    "Corners Over Under": ("corners", "total"),
    "Home Corners Over/Under": ("corners", "home"), "Away Corners Over/Under": ("corners", "away"),
    "Cards Over/Under": ("tarjetas", "total"),
    "Home Team Total Cards": ("tarjetas", "home"), "Away Team Total Cards": ("tarjetas", "away"),
    "Yellow Over/Under": ("amarillas", "total"),
    "Home Team Yellow Cards": ("amarillas", "home"), "Away Team Yellow Cards": ("amarillas", "away"),
    "Total ShotOnGoal": ("a_puerta", "total"),
    "Home Total ShotOnGoal": ("a_puerta", "home"), "Away Total ShotOnGoal": ("a_puerta", "away"),
    "Home Shots On Target": ("a_puerta", "home"), "Away Shots On Target": ("a_puerta", "away"),
    "Total Shots": ("tiros", "total"),
    "Shots. Home Total": ("tiros", "home"), "Shots. Away Total": ("tiros", "away"),
    # 26/11: el «Bayern: más de 16,5 remates» (bet365 lo llama así) se quedó sin verde/rojo y paró el resumen
    "Home Player Shots Total": ("tiros", "home"), "Away Player Shots Total": ("tiros", "away"),
    "Home Player Shots On Target Total": ("a_puerta", "home"), "Away Player Shots On Target Total": ("a_puerta", "away"),
    "Fouls. Total": ("faltas", "total"),
    "Fouls. Home Total": ("faltas", "home"), "Fouls. Away Total": ("faltas", "away"),
    "Offsides Total": ("fueras_juego", "total"),
    "Offsides Home Total": ("fueras_juego", "home"), "Offsides Away Total": ("fueras_juego", "away"),
    "Saves O/U Home": ("paradas", "home"), "Saves O/U Away": ("paradas", "away"),
    "Total Corners (1st Half)": ("corners_1h", "total"), "Total Corners (2nd Half)": ("corners_2h", "total"),
    # 02/11: córners de un equipo en una parte (Marcos: «Everton más de 1 córner en la 1ª mitad»)
    "Home Corners (1st Half)": ("corners_1h", "home"), "Away Corners (1st Half)": ("corners_1h", "away"),
    "Home Corners (2nd Half)": ("corners_2h", "home"), "Away Corners (2nd Half)": ("corners_2h", "away"),
}
STATS_1X2 = {"Corners 1x2": "corners", "ShotOnTarget 1x2": "a_puerta", "Shots.1x2": "tiros"}

TIPO_CAMPO = {"corners": "corners", "corners_1h": "corners", "corners_2h": "corners",
              "tarjetas": "tarjetas", "amarillas": "tarjetas", "a_puerta": "tiros a puerta",
              "tiros": "tiros", "faltas": "faltas", "fueras_juego": "fueras de juego", "paradas": "paradas"}


def valor_stat(p, eq, campo, propio):
    """Valor de la estadística en el partido p: del equipo eq (propio) o de su rival."""
    quien = eq if propio else lado(p, eq)[4]
    if campo == "tarjetas":
        return tarjetas_eq(p, quien)
    if campo in ("corners_1h", "corners_2h"):
        return corners_parte(p, quien, campo[-2:])
    return stat_eq(p, quien, campo)


def valor_total(p, campo):
    if campo == "tarjetas":
        return tarjetas(p)
    if campo in ("corners_1h", "corners_2h"):
        vals = [(v or {}).get(f"statistics_{campo[-2:]}") for v in (p.get("corners_partes") or {}).values()]
        return sum(vals) if len(vals) == 2 and None not in vals else None
    return stat_total(p, campo)


def tipo_de(mercado):
    if mercado in STATS_OU:
        return TIPO_CAMPO[STATS_OU[mercado][0]]
    if mercado in STATS_1X2:
        return TIPO_CAMPO[STATS_1X2[mercado]]
    if mercado in ("Match Winner", "Double Chance", "First Half Winner", "To Win Either Half", "Win Both Halves"):
        return "resultado"
    if mercado == "Results/Both Teams Score":
        return "resultado"
    return "goles"


PAGO_ANTICIPADO = {140, 39, 135, 78, 61}
GANADOR_FREC_MIN = 0.60
GANADOR_CUOTA_MAX = 2.30   # "gana X" entra con menos % que el resto, siempre que la cuota tenga valor   # LaLiga, Premier, Serie A, Bundesliga, Ligue 1


PRORROGA = {"ET", "BT", "P", "AET", "PEN"}


def a_90(p):
    """27/10 (regla de Marcos): las apuestas se cierran con los 90 minutos (más el descuento), nunca con la
    prórroga ni los penaltis. Si el partido fue a la prórroga, devuelve una copia con el marcador del minuto 90
    y sin los eventos de la prórroga. Caso real: Recreativo–Rayo de Copa, 1-1 a los 90 y 2-3 en la prórroga:
    «Rayo gana una de las dos partes» se dio por verde y era roja."""
    if not p or p.get("estado") not in PRORROGA or not p.get("goles") or None in p["goles"]:
        return p
    eventos = p.get("eventos") or []
    en_90 = [e for e in eventos if (e.get("min") or 0) <= 90]
    g90 = p.get("goles_90")
    if not g90 or None in g90:
        goles = [e for e in eventos if e.get("tipo") == "Goal" and e.get("detalle") != "Missed Penalty"]
        ids = [p["local"]["id"], p["visitante"]["id"]]
        g90 = None
        for propia_al_rival in (True, False):
            tot, hasta90 = [0, 0], [0, 0]
            for e in goles:
                t = e.get("equipo")
                if t not in ids:
                    break
                if e.get("detalle") == "Own Goal" and propia_al_rival:
                    t = ids[1] if t == ids[0] else ids[0]
                i = ids.index(t)
                tot[i] += 1
                if (e.get("min") or 0) <= 90:
                    hasta90[i] += 1
            else:
                if tot == list(p["goles"]):
                    g90 = hasta90
                    break
        if g90 is None:
            g90 = [None, None]   # no cuadra: mejor «sin datos» que un verde falso
    stats, inciertos = stats_90(p, en_90)
    return dict(p, goles=list(g90), goles_total=list(p["goles"]), eventos=en_90, stats=stats,
                prorroga_inciertos=sorted(inciertos))


TARJETA = {"amarillas": ("Yellow Card",), "rojas": ("Red Card", "Second Yellow card", "Second Yellow Card")}


def stats_90(p, en_90):
    """Estadísticas de equipo de los 90 minutos: 1ª + 2ª parte (stats_partes / corners_partes); las tarjetas,
    si no hay partes, salen de los eventos hasta el 90. Lo que no se puede separar se queda con el total del
    partido y se apunta como incierto (incluye la prórroga, así que solo sirve como tope)."""
    sp, cp = p.get("stats_partes") or {}, p.get("corners_partes") or {}
    salida, inciertos = {}, set()
    for eq, st in (p.get("stats") or {}).items():
        n = dict(st or {})
        for campo in ("corners", "tiros", "a_puerta", "faltas", "fueras_juego", "paradas", "amarillas", "rojas"):
            if n.get(campo) is None:
                continue
            h = (sp.get(eq) or {}).get(campo) or {}
            if campo == "corners" and not h and cp.get(eq):
                h = {"1h": cp[eq].get("statistics_1h"), "2h": cp[eq].get("statistics_2h")}
            if h.get("1h") is not None and h.get("2h") is not None:
                n[campo] = h["1h"] + h["2h"]
            elif campo in TARJETA:
                n[campo] = sum(1 for e in en_90 if e.get("tipo") == "Card" and str(e.get("equipo")) == str(eq)
                               and e.get("detalle") in TARJETA[campo])
            else:
                inciertos.add(campo)
        salida[eq] = n
    return salida, inciertos


def lidero_por_2(p, equipo):
    """¿El equipo llegó a ir 2 goles por delante en algún momento? (pago anticipado de bet365).
    Los goles en propia puerta se cuentan como cuadre el marcador final. Solo cuentan los 90 minutos."""
    p = a_90(p)
    goles = sorted((e for e in p.get("eventos") or [] if e.get("tipo") == "Goal" and e.get("detalle") != "Missed Penalty"),
                   key=lambda e: ((e.get("min") or 0), (e.get("extra") or 0)))
    if not goles or equipo is None:
        return False
    ids = [p["local"]["id"], p["visitante"]["id"]]
    final = p.get("goles") or []

    def recorrido(propia_al_rival):
        m, maximo = {ids[0]: 0, ids[1]: 0}, {ids[0]: 0, ids[1]: 0}
        for e in goles:
            t = e.get("equipo")
            if t not in m:
                return None
            if e.get("detalle") == "Own Goal" and propia_al_rival:
                t = ids[1] if t == ids[0] else ids[0]
            m[t] += 1
            for x, y in ((ids[0], ids[1]), (ids[1], ids[0])):
                maximo[x] = max(maximo[x], m[x] - m[y])
        return (m, maximo)

    for opcion in (False, True):
        r = recorrido(opcion)
        if r and (len(final) != 2 or [r[0][ids[0]], r[0][ids[1]]] == list(final)):
            return r[1].get(equipo, 0) >= 2
    return False


def calidad(p):
    """Nota de un pick para ordenarlo: lo fiable que es (frecuencia y ventaja sobre la cuota) más
    las señales del mercado: bet365 paga más que el resto de casas (+) y la cuota que baja porque
    entra dinero (+) o sube (−). Así las combis y listas cogen primero las mejores apuestas."""
    if p.get("prob_aprendida") is not None and p.get("cuota"):
        # lo aprendido de los resultados reales (aprender.py) manda sobre la frecuencia histórica
        nota = p["prob_aprendida"] + 0.5 * (p["prob_aprendida"] - 1 / p["cuota"])
    else:
        nota = p["frecuencia"] + 0.5 * p.get("ventaja", 0)
    vm = p.get("valor_mercado")
    if vm is not None:
        nota += max(min(vm, 0.10), -0.10) * 0.8
    mv = p.get("movimiento")
    if mv is not None:
        nota -= max(min(mv, 0.15), -0.15) * 0.5
    return nota


def evaluador(mercado, opcion, es_local):
    """Devuelve una función f(p, eq) que dice si la apuesta se habría cumplido en un
    partido pasado p, visto desde el equipo eq. es_local indica si eq es el local del
    partido próximo (para mercados de 'local'/'visitante')."""
    o = str(opcion).strip()
    linea = None
    if o.startswith(("Over ", "Under ")):
        try:
            linea = float(o.split()[1])
        except (IndexError, ValueError):
            return None
    mas = o.startswith("Over ")

    def cmp(valor):
        if valor is None or linea is None:
            return None
        return valor > linea if mas else valor < linea

    def es_propio(lado_mercado):
        """¿El equipo del mercado ('home'/'away') es eq?"""
        return (lado_mercado == "home") == es_local

    # ---- goles
    if mercado == "Goals Over/Under":
        return lambda p, eq: cmp(sum(p["goles"]))
    if mercado == "Goals Over/Under First Half":
        return lambda p, eq: cmp(sum(p["descanso"])) if p.get("descanso") and None not in p["descanso"] else None
    if mercado == "Goals Over/Under - Second Half":
        return lambda p, eq: (cmp(sum(p["goles"]) - sum(p["descanso"]))
                              if p.get("descanso") and None not in p["descanso"] else None)
    if mercado == "Both Teams Score":
        si = o == "Yes"
        return lambda p, eq: (min(p["goles"]) > 0) == si
    if mercado in ("Both Teams Score - First Half", "Both Teams To Score - Second Half"):
        if o != "Yes":
            return None
        i = 0 if "First" in mercado else 1
        return lambda p, eq: (min(partes(p, eq)[i]) > 0) if partes(p, eq) else None
    if mercado in ("Total - Home", "Total - Away"):
        propio = es_propio("home" if mercado == "Total - Home" else "away")
        return lambda p, eq: cmp(lado(p, eq)[0] if propio else lado(p, eq)[1])
    if mercado in ("Home Team Score a Goal", "Away Team Score a Goal"):
        if o != "Yes":
            return None
        propio = es_propio("home" if mercado.startswith("Home") else "away")
        return lambda p, eq: (lado(p, eq)[0] if propio else lado(p, eq)[1]) > 0
    if mercado.endswith(("(1st Half)", "(2nd Half)")) and "Score a Goal" in mercado:
        if o != "Yes":
            return None
        propio = es_propio("home" if mercado.startswith("Home") else "away")
        i = 0 if "1st" in mercado else 1

        def f(p, eq):
            pt = partes(p, eq)
            if not pt:
                return None
            return (pt[i][0] if propio else pt[i][1]) > 0
        return f
    if mercado in ("To Score In Both Halves By Teams", "To Win Either Half", "Win Both Halves"):
        if o not in ("Home", "Away"):
            return None
        propio = es_propio(o.lower())

        def f(p, eq):
            pt = partes(p, eq)
            if not pt:
                return None
            (a1, c1), (a2, c2) = pt
            if not propio:
                a1, c1, a2, c2 = c1, a1, c2, a2
            if mercado == "To Score In Both Halves By Teams":
                return a1 > 0 and a2 > 0
            if mercado == "To Win Either Half":
                return a1 > c1 or a2 > c2
            return a1 > c1 and a2 > c2
        return f
    if mercado == "Total Goals/Both Teams To Score":
        try:
            n = float(o.split()[-1])
        except ValueError:
            return None
        return lambda p, eq: sum(p["goles"]) > n and min(p["goles"]) > 0

    # 03/11 (Marcos): «ambos equipos reciben tarjeta»
    if mercado == "Both Teams Cards":
        if o != "Yes":
            return None
        return lambda p, eq: (tarjetas_eq(p, eq) or 0) >= 1 and (tarjetas_eq(p, lado(p, eq)[4]) or 0) >= 1 \
            if tarjetas_eq(p, eq) is not None else None

    # ---- resultado
    def res(p, eq):
        gf, gc = lado(p, eq)[:2]
        return "G" if gf > gc else "E" if gf == gc else "P"

    def validos(op):
        v = {"Home": {"G"}, "Draw": {"E"}, "Away": {"P"},
             "Home/Draw": {"G", "E"}, "Home/Away": {"G", "P"}, "Draw/Away": {"E", "P"}}.get(op)
        if v is None:
            return None
        if es_local:
            return v
        inv = {"G": "P", "P": "G", "E": "E"}
        return {inv[x] for x in v}

    if mercado == "Match Winner":
        ok = validos(o)
        if not ok:
            return None
        if ok in ({"G"}, {"P"}):   # pago anticipado de bet365: 2 goles arriba en las 5 grandes = ganada
            def f(p, eq):
                r = res(p, eq)
                if r is None:
                    return None
                if r in ok:
                    return True
                # 27/10 (Marcos): la ventaja de 2 goles se da por ganada en TODOS los partidos, no solo en las 5 grandes
                ganador = eq if ok == {"G"} else next((p[l]["id"] for l in ("local", "visitante") if p[l]["id"] != eq), None)
                return lidero_por_2(p, ganador)
            return f
        return lambda p, eq: res(p, eq) in ok
    if mercado == "Double Chance":
        ok = validos(o)
        return (lambda p, eq: res(p, eq) in ok) if ok else None
    if mercado == "First Half Winner":
        ok = validos(o)

        def f(p, eq):
            pt = partes(p, eq)
            if not pt:
                return None
            a, c = pt[0]
            return ("G" if a > c else "E" if a == c else "P") in ok
        return f if ok else None
    if mercado == "Results/Both Teams Score":
        try:
            r, b = o.split("/")
        except ValueError:
            return None
        ok = validos(r)
        if not ok:
            return None
        return lambda p, eq: res(p, eq) in ok and (min(p["goles"]) > 0) == (b == "Yes")

    # ---- estadísticas
    if mercado in STATS_OU:
        campo, ambito = STATS_OU[mercado]
        if ambito == "total":
            return lambda p, eq: cmp(valor_total(p, campo))
        propio = es_propio(ambito)
        return lambda p, eq: cmp(valor_stat(p, eq, campo, propio))
    if mercado in STATS_1X2:
        campo = STATS_1X2[mercado]
        ok = validos(o)
        if not ok:
            return None

        def f(p, eq):
            a, b = valor_stat(p, eq, campo, True), valor_stat(p, eq, campo, False)
            if a is None or b is None:
                return None
            return ("G" if a > b else "E" if a == b else "P") in ok
        return f
    if mercado == "Both Teams to Receive a Card":
        if o != "Yes":
            return None

        def f(p, eq):
            a, b = tarjetas_eq(p, eq), tarjetas_eq(p, lado(p, eq)[4])
            return None if a is None or b is None else (a > 0 and b > 0)
        return f
    return None


def media_esperada(mercado, h_loc, h_vis):
    """Media histórica de la estadística de un mercado Over/Under para este partido.
    Sirve para descartar mercados mal etiquetados (la línea central de bet365 debe
    parecerse a lo que suele pasar)."""
    if mercado not in STATS_OU:
        return None
    campo, ambito = STATS_OU[mercado]
    vals = []
    if ambito == "total":
        for p, eq in h_loc + h_vis:
            v = valor_total(p, campo)
            if v is not None:
                vals.append(v)
        return sum(vals) / len(vals) if vals else None
    # equipo del mercado: lo suyo a favor + lo que concede el rival
    suyo, rival = (h_loc, h_vis) if ambito == "home" else (h_vis, h_loc)
    a = [valor_stat(p, eq, campo, True) for p, eq in suyo]
    b = [valor_stat(p, eq, campo, False) for p, eq in rival]
    a, b = [x for x in a if x is not None], [x for x in b if x is not None]
    if not a or not b:
        return None
    return (sum(a) / len(a) + sum(b) / len(b)) / 2


def linea_central(opciones):
    """Línea Over/Under con la cuota del Over más cerca de 1,90 (la 'línea justa' de bet365)."""
    mejor = None
    for op, c in opciones:
        op = str(op)
        if not op.startswith("Over "):
            continue
        try:
            n, c = float(op.split()[1]), float(c)
        except (IndexError, ValueError):
            continue
        if mejor is None or abs(c - 1.9) < abs(mejor[1] - 1.9):
            mejor = (n, c)
    return mejor[0] if mejor else None


def mercado_fiable(mercado, opciones, h_loc, h_vis):
    if mercado not in STATS_OU:
        return True
    media, centro = media_esperada(mercado, h_loc, h_vis), linea_central(opciones)
    if media is None:
        return False
    if centro is None:
        return True
    return abs(centro - media) <= max(1.5, 0.4 * media)


# ------------------------------------------------------------ textos

def texto_pick(mercado, opcion, local, visit):
    o = str(opcion)
    if mercado in JUG_MERCADOS and " - " in o and JUG_MERCADOS[mercado][0] not in ("goles", "gol_o_asist", "amarillas"):
        # 28/10: «Away Player Shots Nicolo Barella - 1» → «Nicolo Barella: 1+ tiros»
        j, linea = o.rsplit(" - ", 1)
        try:
            return JUG_MERCADOS[mercado][1].format(j=j, n=int(float(linea)))
        except ValueError:
            pass
    if mercado in JUG_MERCADOS and " - " not in o and o.startswith(("Over ", "Under ")) and mercado.startswith(("Home ", "Away ")):
        # 02/12: «Away Player Shots Total | Over 6.5» es la línea del EQUIPO (salía «Over 6,5: 1+ tiros» en el resumen)
        eq = local if mercado.startswith("Home ") else visit
        que = "remates a puerta" if "On Target" in mercado else "remates"
        return f"{eq}: {'más' if o.startswith('Over') else 'menos'} de {o.split()[1].replace('.', ',')} {que}"
    if mercado in JUG_MERCADOS and " - " not in o:
        return JUG_MERCADOS[mercado][1].format(j=o, n=1)
    partido = f"{local}–{visit}"
    if mercado == "Both Teams Cards":
        return f"Ambos ven tarjeta en {partido}"
    n = mm = None
    if o.startswith(("Over ", "Under ")):
        n = o.split()[1].replace(".", ",")
        mm = "Más" if o.startswith("Over") else "Menos"
    eqm = {"home": local, "away": visit}
    if mercado == "Goals Over/Under":
        return f"{mm} de {n} goles en {partido}"
    if mercado == "Goals Over/Under First Half":
        return (f"Gol en la 1ª parte del {partido}" if o == "Over 0.5"
                else f"{mm} de {n} goles en la 1ª parte del {partido}")
    if mercado == "Goals Over/Under - Second Half":
        return (f"Gol en la 2ª parte del {partido}" if o == "Over 0.5"
                else f"{mm} de {n} goles en la 2ª parte del {partido}")
    if mercado == "Both Teams Score":
        return f"Ambos marcan en {partido}" if o == "Yes" else f"No marcan los dos en {partido}"
    if mercado == "Both Teams Score - First Half":
        return f"Ambos marcan en la 1ª parte del {partido}"
    if mercado == "Both Teams To Score - Second Half":
        return f"Ambos marcan en la 2ª parte del {partido}"
    if mercado in ("Total - Home", "Total - Away"):
        eq = local if mercado == "Total - Home" else visit
        if o.startswith("Over "):
            k = int(float(o.split()[1]) + 0.5)
            return f"{eq} marca" if k == 1 else f"{eq} marca {k} o más"
        return f"{eq} marca {mm.lower()} de {n} goles"
    if mercado in ("Home Team Score a Goal", "Away Team Score a Goal"):
        return f"{local if mercado.startswith('Home') else visit} marca"
    if "Score a Goal (" in mercado:
        eq = local if mercado.startswith("Home") else visit
        return f"{eq} marca en la {'1ª' if '1st' in mercado else '2ª'} parte"
    if mercado == "To Score In Both Halves By Teams":
        return f"{eqm[o.lower()]} marca en las dos partes"
    if mercado == "To Win Either Half":
        return f"{eqm[o.lower()]} gana alguna de las dos partes"
    if mercado == "Win Both Halves":
        return f"{eqm[o.lower()]} gana las dos partes"
    if mercado == "Total Goals/Both Teams To Score":
        return f"Ambos marcan y más de {o.split()[-1].replace('.', ',')} goles en {partido}"
    if mercado == "Match Winner":
        return {"Home": f"Gana el {local}", "Away": f"Gana el {visit}", "Draw": f"Empate en {partido}"}[o]
    if mercado == "Double Chance":
        return {"Home/Draw": f"{local} o empate", "Draw/Away": f"{visit} o empate",
                "Home/Away": f"No hay empate en {partido}"}[o]
    if mercado == "First Half Winner":
        return {"Home": f"{local} gana al descanso", "Away": f"{visit} gana al descanso",
                "Draw": f"Empate al descanso en {partido}"}[o]
    if mercado == "Results/Both Teams Score":
        r, b = o.split("/")
        base = {"Home": f"Gana el {local}", "Away": f"Gana el {visit}", "Draw": f"Empate en {partido}"}[r]
        return f"{base} y ambos marcan" if b == "Yes" else f"{base} y no marcan los dos"
    if mercado == "Both Teams to Receive a Card":
        return f"Los dos equipos ven tarjeta en {partido}"
    nombres = {"corners": "córners", "corners_1h": "córners en la 1ª parte", "corners_2h": "córners en la 2ª parte",
               "tarjetas": "tarjetas", "amarillas": "amarillas", "a_puerta": "tiros a puerta",
               "tiros": "tiros", "faltas": "faltas", "fueras_juego": "fueras de juego", "paradas": "paradas"}
    if mercado in STATS_OU:
        campo, ambito = STATS_OU[mercado]
        if ambito == "total":
            return f"{mm} de {n} {nombres[campo]} en {partido}"
        quien = local if ambito == "home" else visit
        if campo == "paradas":
            return f"Portero del {quien}: {mm.lower()} de {n} paradas"
        verbo = "ve" if campo in ("tarjetas", "amarillas") else "comete" if campo == "faltas" else "hace"
        return f"{quien} {verbo} {mm.lower()} de {n} {nombres[campo]}"
    if mercado in STATS_1X2:
        campo = nombres[STATS_1X2[mercado]]
        return {"Home": f"{local} hace más {campo}", "Away": f"{visit} hace más {campo}",
                "Draw": f"Mismos {campo} en {partido}"}.get(o, f"{mercado} {o}")
    return f"{mercado} {o}"


# ------------------------------------------------------------ jugadores

JUG_MERCADOS = {  # nombre bet365 → (campo del jugador, plantilla)
    "Player Shots On Target Total": ("a_puerta", "{j}: {n}+ tiros a puerta"),
    "Home Player Shots On Target Total": ("a_puerta", "{j}: {n}+ tiros a puerta"),
    "Away Player Shots On Target Total": ("a_puerta", "{j}: {n}+ tiros a puerta"),
    "Player Shots On Target": ("a_puerta", "{j}: {n}+ tiros a puerta"),
    "Player Shots Total": ("tiros", "{j}: {n}+ tiros"),
    "Home Player Shots Total": ("tiros", "{j}: {n}+ tiros"),
    "Away Player Shots Total": ("tiros", "{j}: {n}+ tiros"),
    "Home Player Shots": ("tiros", "{j}: {n}+ tiros"),
    "Away Player Shots": ("tiros", "{j}: {n}+ tiros"),
    "Player Fouls Committed": ("faltas_c", "{j} comete {n}+ faltas"),
    "Home Player Fouls Committed": ("faltas_c", "{j} comete {n}+ faltas"),
    "Away Player Fouls Committed": ("faltas_c", "{j} comete {n}+ faltas"),
    "Goalkeeper Saves": ("paradas", "{j}: {n}+ paradas"),
    "Home Goalkeeper Saves": ("paradas", "{j}: {n}+ paradas"),
    "Away Goalkeeper Saves": ("paradas", "{j}: {n}+ paradas"),
    "Player to be booked": ("amarillas", "{j} ve tarjeta"),
    "Anytime Goal Scorer": ("goles", "{j} marca"),
    "Player to Score or Assist": ("gol_o_asist", "{j} marca o da asistencia"),
}


def norm(t):
    t = unicodedata.normalize("NFKD", t or "").encode("ascii", "ignore").decode().lower()
    return " ".join(t.replace("-", " ").replace(".", " ").split())


TIROS_CUOTA_DEBIL = 3.5                          # equipo con cuota de ganar ≥ 3,5: sin picks de tiros de sus jugadores
TIROS_MARGEN_MEDIA = {"tiros": 0.3, "a_puerta": 0.0}   # 1+ tiros pide media ≥ 1,3; 1+ a puerta, media ≥ 1


SUFIJOS = {"jr", "jr.", "junior", "jnr", "filho", "neto", "sr"}


def sin_sufijo(t):
    """05/11 (Marcos: «Vinicius sí jugó»): «Vinicius Jr.» y «Vinícius Júnior» son el mismo; fuera el sufijo final."""
    t = [x.strip(".") for x in t]
    while len(t) > 1 and t[-1] in SUFIJOS:
        t = t[:-1]
    return t


def mismo_jugador(a, b):
    a, b = sin_sufijo(norm(a).split()), sin_sufijo(norm(b).split())
    if not a or not b:
        return False
    return a == b or (a[-1] == b[-1] and a[0][0] == b[0][0])


def plantilla_fija(eq, hist):
    """Jugadores titulares fijos de eq: 60'+ en 4 de sus 5 últimos partidos, incluido el último.
    Devuelve {id: {"nombre", "pos", "partidos": [registros con 60'+ (80' porteros), recientes primero]}}."""
    ult = hist.get(eq, [])[:5]
    if len(ult) < 4:
        return {}
    cuenta, info = defaultdict(int), {}
    for i, p in enumerate(ult):
        for j in (p.get("jugadores") or {}).get(str(eq)) or []:
            if (j.get("min") or 0) >= 60:
                cuenta[j["id"]] += 1
                if i == 0:
                    info[j["id"]] = j
    fijos = {pid: {"nombre": info[pid]["nombre"], "pos": info[pid].get("pos")}
             for pid in info if cuenta[pid] >= 4}
    for pid, d in fijos.items():
        regs = []
        for p in hist.get(eq, []):
            for j in (p.get("jugadores") or {}).get(str(eq)) or []:
                if j["id"] != pid:
                    continue
                minimo = 80 if d["pos"] == "G" else 60
                if (j.get("min") or 0) >= minimo:
                    r = dict(j)
                    if d["pos"] == "G" and not r.get("paradas"):
                        r["paradas"] = stat_eq(p, eq, "paradas")
                    r["gol_o_asist"] = (r.get("goles") or 0) + (r.get("asist") or 0)
                    regs.append(r)
        d["partidos"] = regs[:ULTIMOS]
    return fijos


def picks_jugadores(prox, hist, base, cuota_max=JUG_CUOTA_MAX, frec_min=FREC_MIN):
    partido = prox["partido"]
    loc, vis = partido["teams"]["home"], partido["teams"]["away"]
    fijos = {"home": plantilla_fija(loc["id"], hist), "away": plantilla_fija(vis["id"], hist)}
    # 26/10 (Vinicius Lopes, 0 tiros con el Santa Clara ante el Benfica): los tiros de un jugador dependen de
    # que su equipo tenga el balón. Si su equipo es claro no favorito (cuota de ganar ≥ 3,5), fuera.
    ganar = {str(v): float(c) for v, c in (prox.get("cuotas") or {}).get("Match Winner") or [] if c}
    debil = {"home": ganar.get("Home", 0) >= TIROS_CUOTA_DEBIL, "away": ganar.get("Away", 0) >= TIROS_CUOTA_DEBIL}
    salida = []
    for mercado, opciones in (prox.get("cuotas") or {}).items():
        if mercado not in JUG_MERCADOS:
            continue
        campo, plantilla = JUG_MERCADOS[mercado]
        if campo not in JUG_CAMPOS:
            continue
        lados = ["home"] if mercado.startswith("Home") else ["away"] if mercado.startswith("Away") else ["home", "away"]
        for valor, cuota in opciones:
            try:
                cuota = float(cuota)
            except (TypeError, ValueError):
                continue
            if not (CUOTA_MIN <= cuota <= cuota_max):
                continue
            valor = str(valor).strip()
            if campo in ("amarillas", "goles", "gol_o_asist"):
                nombre, n = valor, 1
            else:
                if " - " not in valor:
                    continue
                nombre, n = valor.rsplit(" - ", 1)
                try:
                    n = int(float(n))
                except ValueError:
                    continue
            for ld in lados:
                jug = next(((pid, d) for pid, d in fijos[ld].items() if mismo_jugador(nombre, d["nombre"])), None)
                if not jug:
                    continue
                pid, d = jug
                if (campo == "paradas") != (d["pos"] == "G"):
                    break
                regs = d["partidos"]
                if len(regs) < MIN_PARTIDOS:
                    break
                si = sum(1 for r in regs if (r.get(campo) or 0) >= n)
                frec = si / len(regs)
                if campo in ("tiros", "a_puerta"):
                    # que tire de verdad (da igual la posición: laterales que suben, centrales que tiran las
                    # faltas...): media de los últimos partidos por encima de la línea, y su equipo no es víctima
                    media = sum(r.get(campo) or 0 for r in regs) / len(regs)
                    if debil[ld] or media < n + TIROS_MARGEN_MEDIA[campo]:
                        break
                if frec < max(frec_min, JUG_FREC_CAMPO.get(campo, 0)) or not (0 < frec - 1 / cuota <= VENTAJA_MAX):
                    break
                equipo = loc["name"] if ld == "home" else vis["name"]
                salida.append(dict(base, mercado=mercado, opcion=valor, cuota=cuota, frecuencia=round(frec, 3),
                                   ventaja=round(frec - 1 / cuota, 3), tipo="jugador", jugador=nombre.strip(),
                                   equipo=equipo, jugador_id=pid, campo=campo, n=n,
                                   texto=plantilla.format(j=nombre.strip(), n=n),
                                   detalle=f"{nombre.strip()} {si}/{len(regs)}"))
                break
    # por jugador y dato, la línea más alta que cumple
    mejor = {}
    for p in salida:
        k = (p["jugador"], p["campo"])
        if k not in mejor or (p["frecuencia"], p["n"]) > (mejor[k]["frecuencia"], mejor[k]["n"]):
            mejor[k] = p
    return list(mejor.values())


# ------------------------------------------------------------ cálculo

def sustituto_de(partido, j):
    """El jugador que entró por j (eventos 'subst'); None si no lo cambiaron o no se sabe."""
    todos = [x for lista in (partido.get("jugadores") or {}).values() for x in lista]
    for e in partido.get("eventos") or []:
        if e.get("tipo") != "subst":
            continue
        a, b = e.get("jugador"), e.get("otro")
        for este, otro in ((a, b), (b, a)):
            if este and otro and mismo_jugador(este, j.get("nombre")):
                cand = [x for x in todos if mismo_jugador(otro, x.get("nombre")) and x is not j]
                # solo si j es el que SALE: jugó hasta el minuto del cambio
                if len(cand) == 1 and abs((j.get("min") or 0) - (e.get("min") or 0)) <= 5:
                    return cand[0]
    return None


def jugador_a_90(partido, j, sustituto, campo, n, valor):
    """Pata de jugador en un partido con prórroga: solo cuentan los 90 minutos. Goles, asistencias y tarjetas
    salen de los eventos hasta el 90. Tiros, faltas o paradas no se pueden separar: si el jugador (o el que
    entró por él) jugó la prórroga y aun contándola no llega, es roja; si llega, no se sabe (None: revisar a mano)."""
    nombres = [x.get("nombre") for x in (j, sustituto) if x]
    ev = [e for e in partido.get("eventos") or [] if (e.get("min") or 0) <= 90]
    goles = [e for e in ev if e.get("tipo") == "Goal" and e.get("detalle") not in ("Own Goal", "Missed Penalty")]
    de = lambda quien: any(mismo_jugador(quien, x) for x in nombres)
    if campo == "goles":
        return sum(1 for e in goles if de(e.get("jugador"))) >= n
    if campo == "amarillas":
        return sum(1 for e in ev if e.get("tipo") == "Card" and e.get("detalle") == "Yellow Card" and de(e.get("jugador"))) >= n
    if campo == "gol_o_asist":
        if not any("otro" in e for e in goles) and goles:
            return None if valor >= n else False   # datos viejos sin asistencias en los eventos
        return sum(1 for e in goles if de(e.get("jugador")) or de(e.get("otro"))) >= n
    jugo_prorroga = any((x.get("min") or 0) > 90 for x in (j, sustituto) if x)
    if not jugo_prorroga:
        return valor >= n
    return False if valor < n else None


def tiro_dudoso(partido, j, campo, n, valor):
    """13/12 (Marcos: «cómo puedes fallar tanto»; Quansah tuvo un tiro bloqueado al 7' y la fuente le daba 0):
    API-Football no siempre apunta al jugador los tiros bloqueados, y bet365 sí los paga. Un pick de tiros que se
    queda a UNO de la línea no se da por rojo si su equipo tiene tiros sin dueño (tiros del equipo > suma de los de
    sus jugadores): queda pendiente y avisa al privado para mirarlo. Si ya hay corrección a mano, manda la corrección."""
    if campo != "tiros" or valor is None or valor >= n or n - valor > 1:
        return False
    global _CORRECCIONES
    if _CORRECCIONES is None:
        _CORRECCIONES = leer(DATOS / "correcciones.json", []) or []
    if any(str(c.get("partido")) == str(partido.get("id")) and c.get("campo") == campo
           and mismo_jugador(c.get("jugador"), j.get("nombre")) for c in _CORRECCIONES):
        return False
    for eq, lista in (partido.get("jugadores") or {}).items():
        if any(x is j or (x.get("id") and x.get("id") == j.get("id")) for x in lista):
            total = ((partido.get("stats") or {}).get(str(eq)) or {}).get("tiros")
            suma = sum(x.get("tiros") or 0 for x in lista)
            return total is not None and total > suma
    return False


_CORRECCIONES = None


def corregir_partido(partido):
    """08/11 (Marcos: «el tiro de Weghorst lo han quitado»): bet365 a veces quita o da una estadística después.
    datos/correcciones.json = [{"partido": id, "jugador": "Wout Weghorst", "campo": "a_puerta", "valor": 1}]
    pisa ese dato del jugador para corregir picks y verdes como paga bet365."""
    global _CORRECCIONES
    if _CORRECCIONES is None:   # se lee una vez por ejecución
        _CORRECCIONES = leer(DATOS / "correcciones.json", []) or []
    corr = [c for c in _CORRECCIONES if str(c.get("partido")) == str(partido.get("id"))]
    if not corr:
        return partido
    import copy
    partido = copy.deepcopy(partido)
    for c in corr:
        for lista in (partido.get("jugadores") or {}).values():
            for j in lista:
                if mismo_jugador(c["jugador"], j.get("nombre")):
                    j[c["campo"]] = c["valor"]
    return partido


def evaluar_pick(pick, partido):
    """Evalúa una selección estructurada; None significa que faltan datos, no un fallo."""
    partido = corregir_partido(partido)
    mercado = pick.get("mercado")
    equipo_total = str(pick.get("opcion") or "").startswith(("Over ", "Under ")) and mercado in STATS_OU   # 26/11
    if not equipo_total and (pick.get("tipo") == "jugador" or pick.get("jugador_id") or mercado in JUG_MERCADOS):
        campo = pick.get("campo") or (JUG_MERCADOS.get(mercado) or (None,))[0]
        nombre = pick.get("jugador")
        n = pick.get("n")
        if (nombre is None and not pick.get("jugador_id")) or n is None:
            opcion = str(pick.get("opcion") or "")
            if campo in ("amarillas", "goles", "gol_o_asist"):
                nombre, n = nombre or opcion, 1 if n is None else n
            else:
                try:
                    jugador, linea = opcion.rsplit(" - ", 1)
                    nombre, n = nombre or jugador, int(float(linea)) if n is None else n
                except ValueError:
                    return None
        candidatos = [j for lista in (partido.get("jugadores") or {}).values() for j in lista
                      if (j.get("id") == pick["jugador_id"] if pick.get("jugador_id")
                          else mismo_jugador(nombre, j.get("nombre")))]
        if len(candidatos) != 1 or not campo:
            return None
        j = candidatos[0]
        if not j.get("min"):
            return None  # No convertir un jugador sin participación en un acierto o una pérdida.
        def dato(x):
            if campo == "gol_o_asist":
                return None if x.get("goles") is None or x.get("asist") is None else x["goles"] + x["asist"]
            return x.get(campo)
        valor = dato(j)
        if valor is not None and valor < n:
            # bet365: si al jugador lo cambian, lo que haga el que entra por él también cuenta
            # (01/11, Marcos: también en «marca o da asistencia», como el Sub On Play On de bet365)
            sustituto = sustituto_de(partido, j)
            if sustituto and dato(sustituto) is not None:
                valor += dato(sustituto)
        if partido.get("estado") in PRORROGA and valor is not None:
            return jugador_a_90(partido, j, sustituto_de(partido, j), campo, n, valor)
        if tiro_dudoso(partido, j, campo, n, valor):
            return None   # revisar a mano (avisos.tiros_dudosos)
        return None if valor is None else valor >= n
    f = evaluador(mercado, pick.get("opcion"), True)
    partido = a_90(partido)   # 90 minutos: la prórroga no cuenta
    if not f or None in (partido.get("goles") or [None]):
        return None
    r = f(partido, partido["local"]["id"])
    dudosos = set(partido.get("prorroga_inciertos") or [])
    campo = (STATS_OU.get(mercado) or (None,))[0] or STATS_1X2.get(mercado)
    if r is not None and campo in dudosos:
        # con la prórroga dentro el valor es un tope: si con el tope y con 0 sale lo mismo, es seguro
        if mercado in STATS_1X2:
            return None
        cero = dict(partido, stats={eq: dict(st, **{c: 0 for c in dudosos if st.get(c) is not None})
                                    for eq, st in partido["stats"].items()})
        return r if f(cero, partido["local"]["id"]) == r else None
    return r


def no_jugo(pick, partido):
    """07/11: pata de jugador cuyo jugador no llegó a jugar (convocado sin minutos): bet365 la anula.
    Solo si se le encuentra en la lista con 0 minutos; si no se le encuentra (nombre distinto) no se decide."""
    mercado = pick.get("mercado")
    if not (pick.get("tipo") == "jugador" or pick.get("jugador_id") or mercado in JUG_MERCADOS):
        return False
    if partido.get("estado") not in TERMINADOS:
        return False
    nombre = pick.get("jugador")
    if not nombre and not pick.get("jugador_id"):
        o = str(pick.get("opcion") or "")
        nombre = o.rsplit(" - ", 1)[0] if " - " in o else o
    cands = [j for lista in (partido.get("jugadores") or {}).values() for j in lista
             if (j.get("id") == pick["jugador_id"] if pick.get("jugador_id") else mismo_jugador(nombre, j.get("nombre")))]
    # 17/11: Kobel (90 minutos) salía «anulada» porque la fuente no traía sus minutos (None ≠ 0): sin el dato, no se decide
    m = cands[0].get("min") if len(cands) == 1 else None
    return len(cands) == 1 and m is not None and str(m).strip() in ("0", "0.0") and not sustituto_de(partido, cands[0])


def historial():
    idx = defaultdict(list)
    for f in PARTIDOS.glob("*.json"):
        p = leer(f)
        if not p or p.get("estado") not in TERMINADOS or not p.get("goles") or None in p["goles"]:
            continue
        idx[p["local"]["id"]].append(p)
        idx[p["visitante"]["id"]].append(p)
    for l in idx.values():
        l.sort(key=lambda p: p["fecha"], reverse=True)
    return idx


def frecuencia(func, partidos):
    vals = [func(p, eq) for p, eq in partidos]
    vals = [v for v in vals if v is not None]
    return (sum(vals), len(vals)) if vals else (0, 0)


def campo_ok(f_loc, f_vis, h_loc, h_vis, id_loc, id_vis):
    """El local lo cumple en casa y el visitante fuera (si hay partidos suficientes en ese campo)."""
    casa = [(p, e) for p, e in h_loc if (p.get("local") or {}).get("id") == id_loc]
    fuera = [(p, e) for p, e in h_vis if (p.get("visitante") or {}).get("id") == id_vis]
    for func, lista in ((f_loc, casa), (f_vis, fuera)):
        s, n = frecuencia(func, lista)
        if n >= MIN_CAMPO and s / n < FREC_CAMPO:
            return False
    return True


def picks_partido(prox, hist, ahora, cuota_max=CUOTA_MAX, frec_min=FREC_MIN, frec_eq=FREC_EQUIPO,
                  jugadores=True, antes_de=None):
    """antes_de: fecha ISO; solo usa partidos anteriores (para la prueba con partidos ya jugados)."""
    partido = prox["partido"]
    inicio = datetime.fromisoformat(partido["fixture"]["date"])
    if antes_de is None and (inicio <= ahora or partido["fixture"]["status"]["short"] not in ("NS", "TBD")):
        return []
    loc, vis = partido["teams"]["home"], partido["teams"]["away"]
    if antes_de:
        hist = {k: [p for p in v if p["fecha"] < antes_de] for k, v in hist.items()}
    h_loc = [(p, loc["id"]) for p in hist.get(loc["id"], [])[:ULTIMOS]]
    h_vis = [(p, vis["id"]) for p in hist.get(vis["id"], [])[:ULTIMOS]]
    base = {"partido_id": partido["fixture"]["id"],
            "fecha": inicio.astimezone(MADRID).strftime("%Y-%m-%dT%H:%M"),
            "competicion": COMPETICION.get(partido["league"]["id"], partido["league"]["name"]),
            "liga_id": partido["league"]["id"], "local": loc["name"], "visitante": vis["name"]}
    if len(h_loc) < MIN_PARTIDOS or len(h_vis) < MIN_PARTIDOS:
        if partido["league"]["id"] in COPAS and not antes_de:
            return picks_copa(prox, hist, base, h_loc, h_vis, jugadores)
        return []
    salida = []
    for mercado, opciones in (prox.get("cuotas") or {}).items():
        if mercado in JUG_MERCADOS or not mercado_fiable(mercado, opciones, h_loc, h_vis):
            continue
        for opcion, cuota in opciones:
            try:
                cuota = float(cuota)
            except (TypeError, ValueError):
                continue
            tope = max(cuota_max, GANADOR_CUOTA_MAX) if mercado == "Match Winner" else cuota_max
            if cuota < CUOTA_MIN or cuota > tope or excluido(mercado, opcion):
                continue
            f_loc = evaluador(mercado, opcion, True)
            f_vis = evaluador(mercado, opcion, False)
            if not f_loc:
                continue
            a, na = frecuencia(f_loc, h_loc)
            b, nb = frecuencia(f_vis, h_vis)
            if na < MIN_PARTIDOS or nb < MIN_PARTIDOS:
                continue
            fa, fb = a / na, b / nb
            frec = (a + b) / (na + nb)
            implicita = 1 / cuota
            # campo_ok() (local en casa / visitante fuera) probado el 23/10 con 1.723 picks:
            # los que quitaba acertaban igual (79,7 % frente a 80,9 %), así que no se aplica.
            minimo, min_eq = max(frec_min, FREC_TIPO.get(tipo_de(mercado), 0)), frec_eq
            if mercado == "Match Winner":   # ganador: lo más importante (petición 25/10), con pago anticipado
                minimo, min_eq = GANADOR_FREC_MIN, 0.45   # el rival puede no perder tanto si el favorito gana mucho
            if frec < minimo or min(fa, fb) < min_eq \
                    or not (0 < frec - implicita <= VENTAJA_MAX):
                continue
            en_contra_loc = mercado in ("Total - Away",) or (mercado in STATS_OU and STATS_OU[mercado][1] == "away")
            en_contra_vis = mercado in ("Total - Home",) or (mercado in STATS_OU and STATS_OU[mercado][1] == "home")
            salida.append(dict(
                base, mercado=mercado, opcion=opcion, tipo=tipo_de(mercado),
                texto=texto_pick(mercado, opcion, loc["name"], vis["name"]),
                cuota=cuota, frecuencia=round(frec, 3), ventaja=round(frec - implicita, 3),
                detalle=(f"{loc['name']}{' (en contra)' if en_contra_loc else ''} {a}/{na} · "
                         f"{vis['name']}{' (en contra)' if en_contra_vis else ''} {b}/{nb}")))
    if jugadores and not antes_de:
        salida += picks_jugadores(prox, hist, base, cuota_max=max(cuota_max, JUG_CUOTA_MAX),
                                  frec_min=max(JUG_FREC_MIN, frec_min))
    return salida


# 27/10: copas contra equipos de categorías que no seguimos (Fleetwood–Arsenal, Manacor–Villarreal…):
# solo hay datos de un equipo, así que solo se miran sus mercados (gana, gana o empata, marca, +1,5 suyos),
# con su propia racha, más exigente, y solo si las casas también lo ven favorito.
COPAS = {143, 48, 45, 137, 81, 66, 96, 90}
COPA_FREC_MIN = 0.80
COPA_CUOTA_GANAR_MAX = 1.80   # nuestro equipo tiene que ser favorito claro


def picks_copa(prox, hist, base, h_loc, h_vis, jugadores=True):
    loc_ok, vis_ok = len(h_loc) >= MIN_PARTIDOS, len(h_vis) >= MIN_PARTIDOS
    if loc_ok == vis_ok:
        return []
    lado = "local" if loc_ok else "visitante"
    eq, h = (base["local"], h_loc) if loc_ok else (base["visitante"], h_vis)
    cuotas = prox.get("cuotas") or {}
    ganar = {str(o): float(c) for o, c in cuotas.get("Match Winner") or [] if c}
    if ganar.get("Home" if loc_ok else "Away", 99) > COPA_CUOTA_GANAR_MAX:
        return []
    suyos = {"Match Winner": ["Home" if loc_ok else "Away"],
             "Double Chance": ["Home/Draw" if loc_ok else "Draw/Away"],
             "Total - Home" if loc_ok else "Total - Away": ["Over 0.5", "Over 1.5", "Over 2.5"]}
    muy_favorito = ganar.get("Home" if loc_ok else "Away", 99) <= 1.20   # contra un equipo de muy abajo
    salida = []
    for mercado, validas in suyos.items():
        for opcion, cuota in cuotas.get(mercado) or []:
            try:
                cuota = float(cuota)
            except (TypeError, ValueError):
                continue
            if opcion not in validas or cuota < CUOTA_MIN or cuota > CUOTA_MAX:
                continue
            f = evaluador(mercado, opcion, loc_ok)
            if not f:
                continue
            a, na = frecuencia(f, h)
            # 3+ goles suyos solo si es muy favorito: contra uno de muy abajo marca más que en su liga
            minimo = 0.5 if opcion == "Over 2.5" else COPA_FREC_MIN
            if opcion == "Over 2.5" and (not muy_favorito or cuota > 1.70):
                continue
            if na < MIN_PARTIDOS or a / na < minimo or (opcion != "Over 2.5" and a / na - 1 / cuota <= 0):
                continue
            salida.append(dict(base, mercado=mercado, opcion=opcion, tipo=tipo_de(mercado),
                               texto=texto_pick(mercado, opcion, base["local"], base["visitante"]),
                               cuota=cuota, frecuencia=round(a / na, 3), ventaja=round(a / na - 1 / cuota, 3),
                               detalle=f"{eq} {a}/{na} · rival de categoría inferior", copa=True))
    if jugadores:
        salida += [dict(p, copa=True) for p in picks_jugadores(prox, hist, base, cuota_max=JUG_CUOTA_MAX)
                   if p.get("equipo") == eq]
    return salida


def aplicar_aprendizaje(picks, ap=None):
    """Pone a cada pick su probabilidad aprendida de los resultados reales y quita los que, con
    suficientes partidos jugados de su tipo, ya no superan a la cuota (lo que falla una y otra vez
    deja de salir). Sin aprendizaje todavía, no cambia nada."""
    import aprender
    ap = ap if ap is not None else (leer(DATOS / "aprendizaje.json") or {})
    if not ap:
        return picks
    salida = []
    for p in picks:
        pr = aprender.prob_aprendida(p, ap)
        if pr is None:
            salida.append(p)
            continue
        p["prob_aprendida"] = round(pr, 3)
        if pr < 1 / p["cuota"] and aprender.evidencia(p, ap) >= aprender.MIN_EVIDENCIA:
            continue
        salida.append(p)
    return salida


def combinar(picks, minimo, maximo, max_patas, min_patas=2, max_por_tipo=1):
    """Elige picks (uno por partido, sin repetir tipo de mercado) empezando por los más
    fiables hasta caer en el rango de cuota."""
    elegidos, usados, tipos, total = [], set(), defaultdict(int), 1.0
    for p in sorted(picks, key=lambda x: -calidad(x)):
        if es_sin_empate(p["mercado"], p["opcion"]):
            continue
        if p["partido_id"] in usados or tipos[p["tipo"]] >= max_por_tipo:
            continue
        if total * p["cuota"] > maximo:
            continue
        elegidos.append(p)
        usados.add(p["partido_id"])
        tipos[p["tipo"]] += 1
        total *= p["cuota"]
        if total >= minimo and len(elegidos) >= min_patas:
            return {"picks": elegidos, "cuota": round(total, 2)}
        if len(elegidos) >= max_patas:
            break
    return None


def combis_del_dia(picks):
    """Tres combis sin repetir selección entre ellas (si no da, la loca puede reutilizar).
    La segura nunca lleva más de 2 patas."""
    reglas = [("segura", 1.45, 1.75, 2, 2, 1), ("cuota_3", 2.9, 3.6, 5, 3, 1), ("loca", 8.0, 20.0, 9, 5, 2)]
    usados, partidos, res = set(), set(), {}
    for nombre, mn, mx, patas, min_p, por_tipo in reglas:
        libres = [p for p in picks if (p["partido_id"], p["mercado"], p["opcion"]) not in usados]
        # lección del 25/10: los picks de un mismo partido caen juntos (Auxerre, Sunderland…), así que
        # cada combi intenta primero con partidos que no estén ya en otra combi
        otros = [p for p in libres if p["partido_id"] not in partidos]
        c = (combinar(otros, mn, mx, patas, min_p, por_tipo)
             or combinar(otros, mn, mx, patas, min_p, por_tipo + 1)
             or combinar(libres, mn, mx, patas, min_p, por_tipo)
             or combinar(libres, mn, mx, patas, min_p, por_tipo + 1)      # si no hay variedad suficiente
             or None)   # nunca se reutiliza una selección de otra combi
        res[nombre] = c
        if c:
            usados.update((p["partido_id"], p["mercado"], p["opcion"]) for p in c["picks"])
            partidos.update(p["partido_id"] for p in c["picks"])
    return res


# ---------- estilos de combi (26/10) ----------
# Tema fijo por día de la semana (0 = lunes). Si ese día no hay picks del tema, no hay combi de tema:
# no se guarda para otro día. Las tarjetas no van como tema porque casi nunca pasan los filtros.
TEMAS = {
    0: ("goles", "⚽ LUNES DE GOLES", lambda p: p["tipo"] == "goles"),
    1: ("corners", "🚩 MARTES DE CÓRNERS", lambda p: p["tipo"] == "corners"),
    2: ("remates", "🎯 MIÉRCOLES DE REMATES", lambda p: p["tipo"] == "jugador" and p.get("campo") in ("tiros", "a_puerta")
        or p["tipo"] in ("tiros", "tiros a puerta")),
    3: ("casa", "🏠 JUEVES DE LOS DE CASA", lambda p: lado_pick(p) == "local"),
    4: ("favoritos", "👑 VIERNES DE FAVORITOS", lambda p: p["tipo"] == "resultado" and p["mercado"] != "Double Chance"
        or p["mercado"] == "Double Chance" and p["cuota"] >= 1.30),
    5: ("fuera", "✈️ SÁBADO DE LOS DE FUERA", lambda p: lado_pick(p) == "visitante"),
    6: ("seguros", "🛡️ DOMINGO DE SEGUROS", lambda p: p["cuota"] <= 1.40),
}
LIGA_BANDERA = {"LaLiga": "🇪🇸 COMBI LALIGA", "Premier": "🏴󠁧󠁢󠁥󠁮󠁧󠁿 COMBI PREMIER", "Serie A": "🇮🇹 COMBI SERIE A",
                "Bundesliga": "🇩🇪 COMBI BUNDESLIGA", "Ligue 1": "🇫🇷 COMBI LIGUE 1",
                "Champions": "⭐ COMBI CHAMPIONS", "Champions League": "⭐ COMBI CHAMPIONS",
                "Europa League": "🟠 COMBI EUROPA LEAGUE", "Conference": "🟢 COMBI CONFERENCE",
                "Conference League": "🟢 COMBI CONFERENCE", "Segunda": "🇪🇸 COMBI SEGUNDA",
                "Championship": "🏴󠁧󠁢󠁥󠁮󠁧󠁿 COMBI CHAMPIONSHIP", "Eredivisie": "🇳🇱 COMBI EREDIVISIE",
                "Primeira Liga": "🇵🇹 COMBI LIGA PORTUGAL"}


def lado_pick(p):
    """A qué equipo favorece el pick: 'local', 'visitante' o None (si es de los dos)."""
    m, o = p.get("mercado", ""), str(p.get("opcion", ""))
    if m in ("Total - Home", "Home Corners Over/Under", "Home Team Total Cards") or m.startswith("Home "):
        return "local"
    if m in ("Total - Away", "Away Corners Over/Under", "Away Team Total Cards") or m.startswith("Away "):
        return "visitante"
    if m in ("Match Winner", "To Win Either Half", "First Half Winner"):
        return {"Home": "local", "Away": "visitante"}.get(o)
    if m == "Double Chance":
        return {"Home/Draw": "local", "Draw/Away": "visitante"}.get(o)
    return None


def combis_estilo(dia, buenos, amplios, usados):
    """Combis de estilo del día: tema fijo, liga, «la que nadie se atreve» y, los sábados, «de 1 € a 500 €».
    buenos: picks estrictos; amplios: los del 65 % ya filtrados por lo aprendido. No repite selecciones
    de las combis principales (usados)."""
    libre = lambda l: [p for p in l if (p["partido_id"], p["mercado"], p["opcion"]) not in usados]
    todos = {(p["partido_id"], p["mercado"], p["opcion"]): p for p in amplios + buenos}   # los buenos mandan
    con_valor = lambda p: p.get("prob_aprendida") is None or p["prob_aprendida"] >= 1 / p["cuota"] - 0.05
    pool = sorted((p for p in libre(list(todos.values())) if con_valor(p)), key=lambda x: -calidad(x))
    res = {}
    dsem = datetime.fromisoformat(dia).weekday()
    clave_t, titulo, filtro = TEMAS[dsem]
    tema = [p for p in pool if filtro(p)]
    c = combinar(tema, 2.0, 6.0, 4, 2, 9) or combinar(tema, 1.6, 6.0, 4, 2, 9)
    if c:
        res["tema"] = dict(c, titulo=titulo, tema=clave_t)
        usados |= {(p["partido_id"], p["mercado"], p["opcion"]) for p in c["picks"]}
        pool = libre(pool)
    # liga: la competición con más picks (Champions/Europa primero si tienen 3+)
    por_liga = defaultdict(list)
    for p in pool:
        por_liga[p["competicion"]].append(p)
    ligas = sorted(por_liga, key=lambda l: (l in ("Champions", "Champions League", "Europa League"), len(por_liga[l])), reverse=True)
    for liga in ligas:
        if len(por_liga[liga]) >= 3 and liga in LIGA_BANDERA:
            c = combinar(por_liga[liga], 3.0, 8.0, 4, 3, 2)
            if c:
                res["liga"] = dict(c, titulo=LIGA_BANDERA[liga], liga=liga)
                usados |= {(p["partido_id"], p["mercado"], p["opcion"]) for p in c["picks"]}
                pool = libre(pool)
                break
    # la que nadie se atreve: pocas patas, todas de cuota alta
    altas = [p for p in pool if p["cuota"] >= 1.70]
    c = combinar(altas, 4.0, 12.0, 3, 2, 2)
    if c:
        res["atreve"] = c
        usados |= {(p["partido_id"], p["mercado"], p["opcion"]) for p in c["picks"]}
        pool = libre(pool)
    # sábados: de 1 € a 500 € (muchas patas; sale con los picks de todo el día, puede repetir con otras combis)
    if dsem == 5:
        # es la de 1 € para soñar: sin el filtro de lo aprendido (no habría 8 patas), con los mínimos del bot
        from combis_dia import liga_conocida
        grande = sorted([x for x in todos.values() if liga_conocida(x.get("liga_id"), x.get("partido_id"))],
                        key=lambda x: -calidad(x))   # 20/11: sin ligas raras (si no, el revisor la para en Telegram)
        c = combinar(grande, 400.0, 900.0, 18, 8, 6)
        if c:
            res["500"] = c
    return res


# Mercados que dicen casi lo mismo dentro de un partido: no se juntan en la combi del partido
FAMILIA = {"Goals Over/Under": "goles_total", "Total Goals/Both Teams To Score": "goles_total",
           "Both Teams Score": "ambos", "Results/Both Teams Score": "resultado",
           "Match Winner": "resultado", "Double Chance": "resultado"}


def combi_partido(picks):
    """Combi de un solo partido de cuota ~9-11 (para aumentos/aseguradas de bet365):
    mezcla resultado/goles, una estadística y al menos un jugador si lo hay. Sin repetir tipo."""
    picks = [p for p in picks if not es_sin_empate(p["mercado"], p["opcion"])]
    if not picks:
        return None
    orden = sorted(picks, key=lambda x: -calidad(x))
    elegidos, tipos, familias, total = [], set(), set(), 1.0
    jugadores_usados = set()
    # 1º el mejor jugador, luego el resto por fiabilidad
    jug = [p for p in orden if p["tipo"] == "jugador"]
    resto = [p for p in orden if p["tipo"] != "jugador"]
    for p in jug[:1] + resto + jug[1:]:
        fam = FAMILIA.get(p["mercado"], p["mercado"])
        clave_tipo = p["tipo"] if p["tipo"] != "jugador" else f"jugador-{p['campo']}"
        if clave_tipo in tipos or fam in familias or p.get("jugador") in jugadores_usados - {None}:
            continue
        if total * p["cuota"] > PARTIDO_RANGO[1]:
            continue
        elegidos.append(p)
        tipos.add(clave_tipo)
        familias.add(fam)
        if p.get("jugador"):
            jugadores_usados.add(p["jugador"])
        total *= p["cuota"]
        if total >= PARTIDO_RANGO[0]:
            return {"picks": elegidos, "cuota_sumada": round(total, 2)}
        if len(elegidos) >= 6:
            break
    return None


# ------------------------------------------------------------ información extra (25/10)
# árbitro (tarjetas), lesionados y sancionados, temporada del jugador, otras casas, movimiento de
# cuota y pronóstico de la API. Se aplica a cada pick después de calcularlo.
ARB_MIN_PARTIDOS = 4
ARB_FREC_MIN = 0.60        # un "más de X tarjetas" necesita que el árbitro lo cumpla en ≥ 60 % de sus partidos
LESION_MAX_TITULARES = 2   # con 2+ titulares fijos fuera, nada de "gana" ni "marca" para ese equipo
TEMPORADA_MARGEN = 0.10    # el jugador también tiene que cumplirlo en la temporada (con 10 puntos de margen)
PRED_MIN = 45              # el pronóstico de la API tiene que darle al equipo ≥ 45 % para un "gana"


def nombre_arbitro(r):
    return (r or "").split(",")[0].strip()


def indice_arbitros():
    """{árbitro: [tarjetas totales de cada partido que pitó]} con el calendario y los partidos guardados."""
    idx = defaultdict(list)
    for cal in DATOS.glob("calendario_*.json"):
        for fx in leer(cal, []) or []:
            arb = nombre_arbitro(fx["fixture"].get("referee"))
            if not arb or fx["fixture"]["status"]["short"] not in TERMINADOS:
                continue
            p = leer(PARTIDOS / f"{fx['fixture']['id']}.json")
            if not p or not p.get("stats"):
                continue
            t = [(s.get("amarillas") or 0) + (s.get("rojas") or 0) for s in p["stats"].values()]
            if len(t) == 2:
                idx[arb].append(sum(t))
    return idx


def habituales(equipo_id, hist, ultimos=8, minimo=4):
    """Titulares habituales: 60'+ en al menos 4 de los últimos 8 partidos (aunque no jugaran el último,
    que es justo lo que pasa con un lesionado)."""
    cuenta, info = defaultdict(int), {}
    for p in hist.get(equipo_id, [])[:ultimos]:
        for j in (p.get("jugadores") or {}).get(str(equipo_id)) or []:
            if (j.get("min") or 0) >= 60:
                cuenta[j["id"]] += 1
                info.setdefault(j["id"], {"nombre": j["nombre"], "pos": j.get("pos")})
    return {pid: info[pid] for pid, n in cuenta.items() if n >= minimo}


def titulares_fuera(prox, equipo_id, hist):
    fijos = habituales(equipo_id, hist)
    fuera = [l["jugador"] for l in prox.get("lesiones") or [] if l.get("equipo") == equipo_id]
    return [d["nombre"] for d in fijos.values() if any(mismo_jugador(n, d["nombre"]) for n in fuera)], fuera


def temporada_jugador(hist, equipo_id, jugador_id, campo, n):
    si = tot = 0
    for p in hist.get(equipo_id, []):
        for j in (p.get("jugadores") or {}).get(str(equipo_id)) or []:
            if j.get("id") == jugador_id and (j.get("min") or 0) >= 60:
                tot += 1
                si += (j.get(campo) or 0) >= n
    return si, tot


def enriquecer(picks, prox, hist, arbitros):
    partido = prox["partido"]
    loc, vis = partido["teams"]["home"], partido["teams"]["away"]
    arb = nombre_arbitro(partido["fixture"].get("referee"))
    tarj_arb = arbitros.get(arb, []) if arb else []
    pred = prox.get("prediccion") or {}
    otras = prox.get("cuotas_otras") or {}
    hist_c = prox.get("cuotas_hist") or {}
    fuera = {loc["id"]: titulares_fuera(prox, loc["id"], hist), vis["id"]: titulares_fuera(prox, vis["id"], hist)}
    import prueba_xg as xg
    lam_xg = xg.lambdas(hist, loc["id"], vis["id"])
    import contexto   # 26/10: posición en la tabla de cada equipo (no es lo mismo 1º vs 19º que 5º vs 8º)
    pos = contexto.posiciones(partido["league"]["id"], partido["fixture"]["date"], loc["id"], vis["id"])
    salida = []
    for p in picks:
        m, o = p["mercado"], p["opcion"]
        eq_id = None
        if m == "Match Winner" or m in ("Total - Home", "Total - Away"):
            eq_id = loc["id"] if (o == "Home" or m == "Total - Home") else vis["id"] if (o == "Away" or m == "Total - Away") else None
        # lesionados / sancionados
        if p.get("tipo") == "jugador" and any(mismo_jugador(n, p.get("jugador")) for _, l in fuera.values() for n in l):
            continue
        if eq_id and len(fuera[eq_id][0]) >= LESION_MAX_TITULARES and (m == "Match Winner" or o.startswith("Over")):
            continue
        # pronóstico de la API para el ganador
        if m == "Match Winner" and o in ("Home", "Away"):
            pc = pred.get("local" if o == "Home" else "visitante")
            try:
                if pc and int(str(pc).rstrip("%")) < PRED_MIN:
                    continue
            except ValueError:
                pass
        # árbitro: tarjetas totales
        if m == "Cards Over/Under" and o.startswith("Over") and len(tarj_arb) >= ARB_MIN_PARTIDOS:
            linea = float(o.split()[1])
            fa = sum(t > linea for t in tarj_arb) / len(tarj_arb)
            if fa < ARB_FREC_MIN:
                continue
            p = dict(p, detalle=f"{p.get('detalle', '')} · árbitro {arb} {sum(t > linea for t in tarj_arb)}/{len(tarj_arb)}")
        # temporada entera del jugador
        if p.get("tipo") == "jugador" and p.get("jugador_id") and p.get("campo") and p.get("n"):
            eq_j = loc["id"] if p.get("equipo") == loc["name"] else vis["id"]
            si, tot = temporada_jugador(hist, eq_j, p["jugador_id"], p["campo"], p["n"])
            if tot >= MIN_PARTIDOS and si / tot < p["frecuencia"] - TEMPORADA_MARGEN and si / tot < JUG_FREC_CAMPO.get(p["campo"], FREC_MIN) - TEMPORADA_MARGEN:
                continue
            if tot:
                p = dict(p, temporada=f"{si}/{tot}")
        # otras casas y movimiento de cuota
        med = (otras.get(m) or {}).get(str(o))
        if med:
            p = dict(p, valor_mercado=round(p["cuota"] / med - 1, 3))
        serie = hist_c.get(f"{m}|{o}") or []
        if len(serie) >= 2:
            p = dict(p, movimiento=round(float(serie[-1][1]) / float(serie[0][1]) - 1, 3), cuota_inicial=float(serie[0][1]))
        if arb:
            p = dict(p, arbitro=arb, arbitro_tarjetas=round(sum(tarj_arb) / len(tarj_arb), 1) if tarj_arb else None)
        # 26/10: probabilidad según el xG reciente (prueba_xg.py: en los mercados de goles predice mejor que la frecuencia)
        if f"{m}|{o}" in xg.MERCADOS and lam_xg:
            p = dict(p, prob_xg=round(xg.prob_xg(f"{m}|{o}", *lam_xg), 3),
                     xg_esperado=round(lam_xg[0] + lam_xg[1], 2))
        if pos:
            lado = ("local" if p.get("equipo") == loc["name"] else "visitante") if p.get("tipo") == "jugador" \
                else lado_pick(p)
            p = dict(p, posiciones=list(pos), contexto=contexto.de_pick(pos, lado))
        salida.append(p)
    return salida


# ------------------------------------------------------------ combi "gana o empata" (25/10)
DOBLE_FREC_MIN, DOBLE_FREC_EQ, DOBLE_CUOTA_MIN, DOBLE_RANGO = 0.70, 0.55, 1.25, (5.0, 20.0)
DOBLE_PATAS = (5, 6)   # 5-6 equipos (petición 25/10)


def candidatos_doble(prox, hist, arbitros):
    """'X o empate' (1X / X2) de un partido que se cumplen en ≥ 80 % (y ≥ 65 % en cada equipo), cuota ≥ 1,25."""
    partido = prox["partido"]
    if partido["fixture"]["status"]["short"] not in ("NS", "TBD") or \
            datetime.fromisoformat(partido["fixture"]["date"]) <= datetime.now(timezone.utc):
        return []
    loc, vis = partido["teams"]["home"], partido["teams"]["away"]
    h_loc = [(p, loc["id"]) for p in hist.get(loc["id"], [])[:ULTIMOS]]
    h_vis = [(p, vis["id"]) for p in hist.get(vis["id"], [])[:ULTIMOS]]
    if len(h_loc) < MIN_PARTIDOS or len(h_vis) < MIN_PARTIDOS:
        return []
    inicio = datetime.fromisoformat(partido["fixture"]["date"])
    base = {"partido_id": partido["fixture"]["id"], "fecha": inicio.astimezone(MADRID).strftime("%Y-%m-%dT%H:%M"),
            "competicion": COMPETICION.get(partido["league"]["id"], partido["league"]["name"]),
            "liga_id": partido["league"]["id"], "local": loc["name"], "visitante": vis["name"]}
    salida = []
    for opcion, cuota in (prox.get("cuotas") or {}).get("Double Chance", []):
        if opcion not in ("Home/Draw", "Draw/Away"):
            continue
        try:
            cuota = float(cuota)
        except (TypeError, ValueError):
            continue
        if cuota < DOBLE_CUOTA_MIN:
            continue
        a, na = frecuencia(evaluador("Double Chance", opcion, True), h_loc)
        b, nb = frecuencia(evaluador("Double Chance", opcion, False), h_vis)
        if na < MIN_PARTIDOS or nb < MIN_PARTIDOS:
            continue
        frec = (a + b) / (na + nb)
        if frec < DOBLE_FREC_MIN or min(a / na, b / nb) < DOBLE_FREC_EQ or frec <= 1 / cuota:
            continue
        eq = loc["name"] if opcion == "Home/Draw" else vis["name"]
        salida.append(dict(base, mercado="Double Chance", opcion=opcion, cuota=cuota, frecuencia=round(frec, 3),
                           ventaja=round(frec - 1 / cuota, 3), tipo="resultado", texto=f"{eq} o empate",
                           detalle=f"{loc['name']} {a}/{na} · {vis['name']} {b}/{nb}"))
    return enriquecer(salida, prox, hist, arbitros)


def combi_doble(cands):
    """5-6 'gana o empata' de partidos distintos, cuota total entre 5 y 20, los de más calidad primero."""
    elegidos, vistos, total = [], set(), 1.0
    for p in sorted(cands, key=lambda x: -calidad(x)):
        if p["partido_id"] in vistos or total * p["cuota"] > DOBLE_RANGO[1] or len(elegidos) >= DOBLE_PATAS[1]:
            continue
        elegidos.append(p)
        vistos.add(p["partido_id"])
        total *= p["cuota"]
    if len(elegidos) >= DOBLE_PATAS[0] and total >= DOBLE_RANGO[0]:
        return {"picks": elegidos, "cuota": round(total, 2)}
    return None


def main():
    ahora = datetime.now(timezone.utc)
    hist = historial()
    arbitros = indice_arbitros()
    todos, por_partido, dobles, amplios = [], {}, {}, defaultdict(list)
    for f in sorted(EXTRA.glob("*.json")):
        prox = leer(f)
        if not (prox and prox.get("partido")):
            continue
        todos.extend(aplicar_aprendizaje(enriquecer(picks_partido(prox, hist, ahora), prox, hist, arbitros)))
        for c in aplicar_aprendizaje(candidatos_doble(prox, hist, arbitros)):
            dobles.setdefault(c["fecha"][:10], []).append(c)
        flojos = aplicar_aprendizaje(enriquecer(picks_partido(prox, hist, ahora, cuota_max=PARTIDO_CUOTA_MAX,
                                          frec_min=PARTIDO_FREC_MIN, frec_eq=PARTIDO_FREC_MIN - 0.05), prox, hist, arbitros))
        if flojos:
            por_partido[prox["partido"]["fixture"]["id"]] = flojos
            amplios[flojos[0]["fecha"][:10]].extend(flojos)

    por_dia = defaultdict(list)
    for p in todos:
        por_dia[p["fecha"][:10]].append(p)
    combis_dia = {dia: combis_del_dia(sorted(l, key=lambda x: -calidad(x)))
                  for dia, l in por_dia.items()}
    partidos_dia = defaultdict(list)
    for fid, flojos in por_partido.items():
        dia = flojos[0]["fecha"][:10]
        # una selección va como mucho en 2 posts: si ya está en una combi del día, fuera de la del partido
        en_combis = {(p["partido_id"], p["mercado"], p["opcion"])
                     for c in (combis_dia.get(dia) or {}).values() if c for p in c["picks"]}
        c = combi_partido([p for p in flojos if (p["partido_id"], p["mercado"], p["opcion"]) not in en_combis])
        if c:
            partidos_dia[dia].append(dict(c, partido_id=fid, fecha=c["picks"][0]["fecha"],
                                          local=c["picks"][0]["local"], visitante=c["picks"][0]["visitante"],
                                          competicion=c["picks"][0]["competicion"]))

    salida = {"generado": datetime.now(MADRID).strftime("%Y-%m-%d %H:%M"),
              "criterios": {"cuota_min": CUOTA_MIN, "frecuencia_min": FREC_MIN,
                            "frecuencia_equipo_min": FREC_EQUIPO, "ultimos_partidos": ULTIMOS},
              "dias": {}}
    for dia in sorted(set(por_dia) | set(partidos_dia)):
        picks = sorted(por_dia[dia], key=lambda x: -calidad(x))
        mejores, vistos = [], set()
        for p in picks:
            if p["partido_id"] not in vistos:
                mejores.append(p)
                vistos.add(p["partido_id"])
        salida["dias"][dia] = {
            "picks": picks,
            "mejores_por_partido": mejores,
            "combis": dict(combis_dia.get(dia) or combis_del_dia(picks), doble=combi_doble(dobles.get(dia, []))),
            "estilos": combis_estilo(dia, picks, amplios.get(dia, []), {
                (p["partido_id"], p["mercado"], p["opcion"])
                for c in (combis_dia.get(dia) or {}).values() if c for p in c["picks"]}),
            "combis_partido": sorted(partidos_dia[dia], key=lambda c: c["fecha"]),
        }

    (DATOS / "picks.json").write_text(json.dumps(salida, ensure_ascii=False, indent=1), encoding="utf-8")
    escribir_md(salida)
    tipos = defaultdict(int)
    for p in todos:
        tipos[p["tipo"]] += 1
    print(f"Picks: {len(todos)} en {len(por_dia)} días · por tipo: {dict(tipos)} · "
          f"combis de partido: {sum(len(v) for v in partidos_dia.values())}")


def num(c):
    return f"{c:.2f}".replace(".", ",")


def escribir_md(s):
    dias_es = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]
    out = ["# Picks del Analista", "",
           f"_Generado el {s['generado']} (hora España). Cuotas de Bet365. Criterio: cuota ≥ "
           f"{CUOTA_MIN:.2f}, cumplido en ≥ {FREC_MIN:.0%} de los últimos {ULTIMOS} partidos de los dos "
           f"equipos (≥ {FREC_EQUIPO:.0%} en cada uno) y por encima de lo que dice la cuota. Jugadores: "
           f"titulares fijos, ≥ {FREC_MIN:.0%} en sus últimos partidos._", ""]
    for dia, d in s["dias"].items():
        f = datetime.fromisoformat(dia)
        out += [f"## {dias_es[f.weekday()]} {f.strftime('%d/%m')}", ""]
        for nombre, titulo in (("segura", "🧠 Combi de datos"), ("cuota_3", "💥 Combi cuota 3-4"), ("loca", "🤪 Combi loca")):
            c = d["combis"][nombre]
            if c:
                out.append(f"**{titulo} · cuota {num(c['cuota'])}**")
                out += [f"- {p['texto']} ({num(p['cuota'])}) · {p['detalle']}" for p in c["picks"]]
                out.append("")
        for c in d.get("combis_partido") or []:
            out.append(f"**🎯 Combi del partido {c['local']}–{c['visitante']} · cuota sumada {num(c['cuota_sumada'])}**")
            out += [f"- {p['texto']} ({num(p['cuota'])}) · {p['detalle']}" for p in c["picks"]]
            out.append("")
        out += ["| Hora | Pick | Tipo | Cuota | Se cumplió | Detalle |", "|---|---|---|---|---|---|"]
        for p in d["picks"]:
            out.append(f"| {p['fecha'][11:]} | {p['texto']} | {p['tipo']} | {p['cuota']:.2f} | "
                       f"{p['frecuencia']:.0%} | {p['detalle']} |")
        out.append("")
    (RAIZ / "PICKS.md").write_text("\n".join(out), encoding="utf-8")


if __name__ == "__main__":
    main()
