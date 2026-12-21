"""
11/12 (Marcos: «ORDEN_CLAUDE_SISTEMA_PICKS», docs_internos/ORDEN_SISTEMA_PICKS_11dic.md): nuevo sistema de selección de los
picks de Telegram. Lo que manda es el % de acierto, no el volumen:

  - probabilidad estimada ≥ 78 % y ventaja sobre la cuota de bet365 (1/cuota) ≥ 5 puntos;
  - cuota del suelto entre 1,35 y 1,80;
  - mercados con mal histórico en el canal (faltas y remates de jugador) y el «más de 2,5 goles»: ≥ 82 % y ventaja ≥ 8;
  - fuera por defecto: ambos marcan, «menos de», goles/resultado al descanso, tarjetas del partido, paradas;
  - como mucho 2 picks del mismo partido y nunca dos de la misma familia (dos faltas, dos de goles, dos de resultado);
  - cada pick que sale en Telegram se apunta con su % estimado para medir la calibración (calibracion_tg.py).

La probabilidad del bot es la `fuerza` de picks_datos (el lado más flojo de los dos equipos, encogido hacia el 65 %
con pocos partidos), que es más estricta que la media ponderada de la orden.
"""
import json
import re
from datetime import datetime
from pathlib import Path

from bot import DATOS, EXTRA, MADRID, leer

LISTON = 0.75   # 11/12 13:24 (Marcos: «más de un 75 % yo creo que está bien»); la orden decía 78
VENTAJA = 0.05
LISTON_DURO = 0.78   # 11/12 21:42 (Marcos): antes 82
VENTAJA_DURA = 0.08
CUOTA = (1.40, 1.90)   # 15/12 (Marcos: «muchas dobles… centrarnos en cuotas entre 1,40 y 1,80 o 90»): sueltos, sin dobles
MAX_DIA = 5             # 11/12 21:42 (Marcos: «con 4 o 5 me vale»)
MAX_POR_TIPO = 2        # variedad: como mucho 2 del mismo tipo al día
LISTON_JUGADOR = 0.85   # 13/12 (Marcos: «arréglalo todo»): el finde, equipos 10/10 y jugadores 1/4
MAX_JUGADOR_DIA = 1     # 13/12: como mucho un pick de jugador al día
MAX_POR_PARTIDO = 2
CALIBRACION = DATOS / "calibracion_tg.json"


def clase(mercado, opcion):
    """'prohibido' | 'duro' (listón 82 % y ventaja 8) | 'normal'."""
    m, o = str(mercado), str(opcion)
    if m == "Both Teams Score" and o == "Yes":
        return "normal"        # 11/12 21:42: ambos marcan sí, vuelve
    if "First Half" in m and o == "Over 0.5":
        return "normal"        # 11/12 21:42: gol en la 1.ª parte, vuelve
    if (m == "Both Teams Score" or "Both Teams" in m or o.startswith("Under") or "First Half" in m
            or "1st Half" in m or "Half Time" in m or "HT" == m or "Card" in m or "Saves" in m or o in ("No",)):
        return "prohibido"
    if "Player" in m:          # faltas 4/10 y remates 4/12 en el histórico del canal
        return "duro"
    if m == "Goals Over/Under" and o.startswith("Over"):
        try:
            if float(o.split()[1]) >= 2.5:
                return "duro"
        except (IndexError, ValueError):
            pass
    return "normal"


def familia(mercado, opcion=""):
    """Para la correlación: dos picks del mismo partido no pueden ser de la misma familia."""
    m = str(mercado)
    if "Player" in m:
        return "jugador:faltas" if "Foul" in m else "jugador:tiros"
    if m in ("Goals Over/Under", "Total - Home", "Total - Away", "Both Teams Score") or m.startswith("Goals"):
        return "goles"
    if m in ("Match Winner", "Double Chance", "To Win Either Half", "Asian Handicap", "Win Both Halves"):
        return "resultado"
    if "Corner" in m:
        return "corners"
    if "Shot" in m:
        return "tiros"
    return m


def prob_de_sel(sel):
    """La fuerza de picks_datos para una selección «fid|mercado|opción» (None si no pasa ni el listón base)."""
    try:
        import picks_datos as PD
        fid, m, o = str(sel).split("|", 2)
        ex = leer(EXTRA / f"{fid}.json", {}) or {}
        for p in PD.de_partido(ex, PD._hist(), 1.0, 50.0):
            if p["mercado"] == m and str(p["opcion"]) == o:
                return prob_bot(p)
    except Exception as e:
        print("sistema_picks (prob):", str(e)[:120])
    return None


def muestra(detalle):
    """El menor número de partidos de las fracciones «7/8» del detalle del bot (None si no hay)."""
    import re
    ns = [int(b) for _, b in re.findall(r"(\d+)/(\d+)", str(detalle or ""))]
    return min(ns) if ns else None


def prob_bot(p):
    """La fuerza de picks_datos con la penalización de muestra de la orden (§5): con menos de 10 partidos −5 puntos,
    con menos de 8 −10. Así un 7/7 de un jugador (85 %) baja a 75 % y no pasa solo por tener pocos partidos."""
    f = float(p.get("fuerza") or p.get("prob_aprendida") or 0)
    n = muestra(p.get("detalle"))
    if n is not None and n < 6:   # 11/12 21:42: solo castiga con menos de 6 partidos
        f -= 0.05
    return round(f, 3)


def evaluar(sel, cuota, prob=None):
    """{'ok', 'motivo', 'prob', 'ventaja', 'clase'} de una selección con su cuota de bet365."""
    try:
        _, m, o = str(sel).split("|", 2)
    except ValueError:
        return {"ok": False, "motivo": "selección mal escrita", "prob": None, "ventaja": None, "clase": None}
    cl = clase(m, o)
    res = {"ok": False, "motivo": "", "prob": prob, "ventaja": None, "clase": cl}
    if cl == "prohibido":
        res["motivo"] = f"mercado fuera por la orden del 11/12 ({m} {o})"
        return res
    try:
        c = float(cuota)
    except (TypeError, ValueError):
        res["motivo"] = "sin cuota"
        return res
    if not (CUOTA[0] <= c <= CUOTA[1]):
        res["motivo"] = f"cuota {c} fuera de {CUOTA[0]}-{CUOTA[1]}"
        return res
    if prob is None:
        prob = prob_de_sel(sel)
        res["prob"] = prob
    if prob is None:
        res["motivo"] = "sin datos para estimar la probabilidad"
        return res
    ventaja = round(prob - 1 / c, 3)
    res["ventaja"] = ventaja
    lis, ven = (LISTON_DURO, VENTAJA_DURA) if cl == "duro" else (LISTON, VENTAJA)
    if "Player" in m:
        lis = max(lis, LISTON_JUGADOR)
    if prob < lis:
        res["motivo"] = f"probabilidad {prob:.0%} < {lis:.0%}"
    elif ventaja < ven:
        res["motivo"] = f"ventaja {ventaja:+.0%} < {ven:.0%}"
    else:
        res["ok"] = True
    return res


def evaluar_post(p):
    """Un post de Telegram: pasa si todas sus selecciones pasan. Usa p['prob_estimada'] si la trae (puesta a mano)."""
    sels = [s for s in p.get("sel") or [] if s]
    cuotas = list(p.get("cuotas") or [])
    if not sels:
        return {"ok": True, "motivo": "sin selecciones"}
    prob = p.get("prob_estimada")
    for i, s in enumerate(sels):
        r = evaluar(s, cuotas[i] if i < len(cuotas) else None, prob if len(sels) == 1 else None)
        if not r["ok"]:
            return r
    return r


def correlacion(p, publicados):
    """Motivo si choca con lo ya publicado hoy en Telegram (máx. 2 por partido y nunca dos de la misma familia)."""
    for s in p.get("sel") or []:
        try:
            fid, m, o = str(s).split("|", 2)
        except ValueError:
            continue
        mismos = [x for x in publicados if str(x).split("|", 1)[0] == fid]
        if len(mismos) >= MAX_POR_PARTIDO:
            return f"ya hay {MAX_POR_PARTIDO} picks de ese partido"
        f = familia(m, o)
        if any(familia(*str(x).split("|", 2)[1:]) == f for x in mismos):
            return f"ya hay un pick de {f} de ese partido"
        if "Player" in m:   # el mismo jugador, una sola cosa (Upamecano tiro + falta)
            jug = o.rsplit(" - ", 1)[0]
            if any("Player" in str(x) and str(x).split("|", 2)[2].rsplit(" - ", 1)[0] == jug for x in mismos):
                return f"ya hay un pick de {jug}"
    return None


AUTO_TG = ("-pick-seguro", "-pick-tip", "-pick-extra")


def es_pick_auto(p):
    """Los picks sueltos que genera el bot (o copia de tipsters) para Telegram: pasan por la orden al publicar."""
    return bool(p.get("_auto")) and any(k in p.get("id", "") for k in AUTO_TG)


def apuntar(p, ahora=None):
    """Guarda cada pick publicado en Telegram con su % estimado (para calibrar cada 40-50 picks)."""
    ahora = ahora or datetime.now(MADRID)
    reg = leer(CALIBRACION, []) or []
    if any(x.get("id") == p.get("id") for x in reg):
        return
    sels = [s for s in p.get("sel") or [] if s]
    if len(sels) != 1:
        return
    cuota = (p.get("cuotas") or [None])[0]
    prob = p.get("prob_estimada")
    if prob is None:
        prob = prob_de_sel(sels[0])
    _, m, o = sels[0].split("|", 2)
    reg.append({"id": p["id"], "dia": ahora.strftime("%Y-%m-%d"), "sel": sels[0], "cuota": cuota,
                "prob": prob, "prob_cuota": round(1 / float(cuota), 3) if cuota else None,
                "familia": familia(m, o), "clase": clase(m, o), "origen": p.get("origen")})
    CALIBRACION.write_text(json.dumps(reg, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


# 11/12 13:20 (Marcos: «cambia lo de la orden para que mínimo sean 2-3 cada día y más los fines de semana»).
# Mínimo de picks sueltos en Telegram (los del bot + los puestos a mano; la escalera no cuenta): entre semana 3, sábado
# y domingo 5. Primero salen los que pasan el listón; si no llegan, se completa con los siguientes mejores (nunca
# prohibidos, con cuota 1,35-1,80 y sin chocar por partido), marcados como «menor confianza».
MINIMO = {"semana": 3, "finde": 3}   # 11/12 21:42: 4-5 al día; 21/12 13:42 (Marcos «sí»): 3-5 al día, mejor 3 buenos que 5 forzados
ETIQUETA = "🟡 Pick de menor confianza"


def minimo_dia(dia):
    return MINIMO["finde"] if datetime.fromisoformat(dia).weekday() >= 5 else MINIMO["semana"]


# 16/12 (segunda orden, punto 3: «los límites de cantidad deben ser más flexibles, especialmente en jornadas grandes»).
# El LISTÓN de calidad no cambia; lo que se relaja en un día grande es el TOPE de cantidad y de variedad.
LIMITES_DIA_GRANDE = {"max_dia": 7, "max_por_tipo": 3}


def limites(dia):
    """(máximo de picks al día, máximo del mismo tipo) para ese día."""
    try:
        import grandes_ligas
        if grandes_ligas.dia_grande(dia):
            return LIMITES_DIA_GRANDE["max_dia"], LIMITES_DIA_GRANDE["max_por_tipo"]
    except Exception:
        pass
    return MAX_DIA, MAX_POR_TIPO


def plan_dia(dia, posts, ya_sels=(), n_manuales=0):
    """posts: los picks del bot de ese día (sin publicar). → {id: ("sale"|"menor", None) o ("no", motivo)}.
    ya_sels: selecciones ya publicadas hoy en Telegram; n_manuales: picks sueltos de ese día puestos a mano."""
    evs = []
    for p in posts:
        ev = evaluar_post(p)
        evs.append((p, ev))
    plan, usadas = {}, list(ya_sels)
    tipos = {}
    def tipo(post):
        s = str((post.get("sel") or ["||"])[0]).split("|")
        return familia(s[1] if len(s) > 1 else "", s[2] if len(s) > 2 else "")
    porid = {p["id"]: p for p in posts}
    es_j = lambda post: any("Player" in str(s) for s in post.get("sel") or [])
    ya_jug = sum(1 for s in ya_sels if "Player" in str(s))
    max_dia, max_tipo = limites(dia)   # 16/12: en días grandes, hasta 7 y 3 del mismo tipo
    def lleno(post):   # 11/12 21:42: máximo 5 al día y como mucho 2 del mismo tipo; 13/12: 1 de jugador al día
        hay = n_manuales + sum(1 for v in plan.values() if v[0] in ("sale", "menor")) - sum(1 for v in plan.values() if v[0] == "doble") / 2
        jugs = ya_jug + sum(1 for k, v in plan.items() if v[0] in ("sale", "menor") and k in porid and es_j(porid[k]))
        return hay >= max_dia or tipos.get(tipo(post), 0) >= max_tipo or (es_j(post) and jugs >= MAX_JUGADOR_DIA)
    buenos = sorted([(p, e) for p, e in evs if e.get("ok")], key=lambda x: -(x[1].get("prob") or 0))
    for p, e in buenos:
        mot = correlacion(p, usadas) or (f"ya hay {max_dia} en el día, {max_tipo} de ese tipo o 1 de jugador" if lleno(p) else None)
        if mot:
            plan[p["id"]] = ("no", mot)
            continue
        plan[p["id"]] = ("sale", None)
        if _cuota(p) >= CUOTA_DOBLE:   # los de la doble no gastan tipo
            tipos[tipo(p)] = tipos.get(tipo(p), 0) + 1
        usadas += list(p.get("sel") or [])
    # 11/12 13:24: los buenos de menos de 1,40 van de dos en dos (doble); el que no tiene pareja no sale
    ok_posts = [p for p, _ in evs if plan.get(p["id"], ("",))[0] == "sale"]
    pares, solos = parejas(ok_posts)
    for a, b in pares:
        plan[a["id"]] = ("doble", b["id"])
        plan[b["id"]] = ("no", f"va en la doble con {a['id']}")
    for a in solos:
        plan[a["id"]] = ("no", "cuota de menos de 1,40 sin pareja buena para la doble")
    falta = minimo_dia(dia) - n_manuales - sum(1 for v in plan.values() if v[0] in ("sale", "doble"))
    resto = sorted([(p, e) for p, e in evs if not e.get("ok")], key=lambda x: -(x[1].get("prob") or 0))
    for p, e in resto:
        rellenable = (e.get("clase") != "prohibido" and e.get("prob") is not None and "cuota" not in (e.get("motivo") or "")
                      and _cuota(p) >= CUOTA_DOBLE)
        mot = correlacion(p, usadas) or (f"ya hay {max_dia} en el día, {max_tipo} de ese tipo o 1 de jugador" if lleno(p) else None)
        if falta > 0 and rellenable and not mot:
            plan[p["id"]] = ("menor", None)
            tipos[tipo(p)] = tipos.get(tipo(p), 0) + 1
            usadas += list(p.get("sel") or [])
            falta -= 1
        else:
            plan[p["id"]] = ("no", mot or e.get("motivo"))
    return plan


def con_etiqueta(texto):
    """14/12 (Marcos: «¿cómo vas a poner "pick de menor confianza"? Tenemos que ser un canal de confianza; pon como
    mucho el stake»): ya no se escribe ninguna etiqueta. El pick de relleno sale con stake 2/10 y nada más."""
    texto = texto.replace(f"{ETIQUETA}\n\n", "").replace(ETIQUETA, "")
    if re.search(r"Stake \d+/10", texto):
        return re.sub(r"Stake \d+/10", "Stake 2/10", texto)
    return texto


# 11/12 13:24 (Marcos: «si los picks son de cuota menos de 1,40, siempre junta 2. Pero también solo si los ves
# buenos»). Un pick bueno de menos de 1,40 nunca sale solo: se junta con otro bueno de menos de 1,40 de otro partido
# en una doble (que cuenta como un pick para el mínimo del día). Si no tiene pareja, no sale.
CUOTA_DOBLE = 1.40


def _cuota(p):
    try:
        return float((p.get("cuotas") or [0])[0])
    except (TypeError, ValueError):
        return 0.0


def _partido(p):
    return str((p.get("sel") or ["?"])[0]).split("|", 1)[0]


def parejas(posts_ok):
    """[(a, b)] de picks buenos de menos de 1,40 de partidos distintos, por orden de hora, y los que se quedan solos."""
    bajos = sorted([p for p in posts_ok if 0 < _cuota(p) < CUOTA_DOBLE], key=lambda p: p.get("fecha", ""))
    pares, solos, usados = [], [], set()
    for i, a in enumerate(bajos):
        if a["id"] in usados:
            continue
        b = next((x for x in bajos[i + 1:] if x["id"] not in usados and _partido(x) != _partido(a)), None)
        if b:
            pares.append((a, b))
            usados |= {a["id"], b["id"]}
        else:
            solos.append(a)
    return pares, solos


def texto_doble(a, b):
    """Una doble con los dos picks («partido · hora» + «🍀 pick @cuota» de cada uno) y la cuota total."""
    def partes(p):
        lineas = [l for l in (p.get("texto") or "").splitlines() if l.strip()]
        partido = next((l for l in lineas if " – " in l and "·" in l), "")
        pick = next((l for l in lineas if l.strip().startswith("🍀")), "")
        return partido, pick
    total = round(_cuota(a) * _cuota(b), 2)
    pa, ka = partes(a)
    pb, kb = partes(b)
    c = f"{total:.2f}".replace(".", ",")
    return f"Doble del día, dos que vemos muy claros 🍀\n\n{pa}\n{ka}\n\n{pb}\n{kb}\n\n📈 Cuota @{c}\n🧠 Stake 3/10\n\n🔞 Juega con cabeza"
