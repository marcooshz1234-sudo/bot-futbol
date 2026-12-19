"""20/12 (Marcos: «vale» al modo sombra; nombre: «EL BECARIO»). MODO SOMBRA del modelo nuevo: NO decide nada ni toca la publicación.

Cada 10 min, para los partidos próximos (datos/proximos) y sus cuotas de bet365, apunta en datos/sombra/AAAA-MM.json:
  - p_modelo: probabilidad del modelo ganador del backtest (Poisson goles+xG para goles/resultado, binomial negativa
    para córners/tiros/a puerta), con lo jugado hasta ahora;
  - p_mercado: probabilidad de bet365 SIN margen cuando están los dos lados (más/menos, sí/no, 1X2); si no, None;
  - ev = p_modelo·cuota − 1, cuota_justa = 1/p_modelo, ventaja = p_modelo − p_mercado;
  - nivel orientativo: A (EV ≥ 5 % y ventaja de 3 a 12 puntos sobre el mercado sin margen), «A?» (ventaja de más de
    12 puntos: sospechoso, casi siempre es error del modelo), B (EV > 0), C (resto);
  - si es un pick de Telegram (cola/auto), su id y la probabilidad del sistema actual.
Se guarda la primera vez que se ve y la última antes del inicio (solo se reescribe si cambia la cuota o el modelo),
en un fichero por día de partido: datos/sombra/AAAA-MM-DD.json.gz. `python3 sombra.py --informe` compara, con los
partidos ya jugados, el modelo nuevo con el mercado y con el sistema actual (Brier y ROI por nivel).
"""
import gzip
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ / "backtest"))
import correr as C       # noqa: E402
import jugadores as J    # noqa: E402
import ev_cuotas as EVC  # noqa: E402

PROXIMOS = RAIZ / "datos" / "proximos"
SOMBRA = RAIZ / "datos" / "sombra"
VENTANA_H = 48
CUOTA_RANGO = (1.20, 3.50)
MERCADOS = ("Goals Over/Under", "Both Teams Score", "Total - Home", "Total - Away", "Match Winner", "Double Chance",
            "Corners Over Under", "Home Corners Over/Under", "Away Corners Over/Under", "Corners 1x2",
            "Shots.1x2", "Total Shots", "ShotOnTarget 1x2", "Total ShotOnGoal",
            "Results/Both Teams Score", "Total Goals/Both Teams To Score")   # 20/12: combinados, del mismo modelo de goles
JUGADOR = {"Home Player Shots": ("tiros", "h"), "Away Player Shots": ("tiros", "a"), "Player Fouls Committed": ("faltas", None)}


def prob_combinada(par, mercado, opcion):
    """Resultado + ambos marcan y goles + ambos marcan, sumando la matriz de marcadores del modelo de goles."""
    import modelos as M
    lam = par.get("mix") or par.get("goles")
    m = M.matriz_goles(lam[0], lam[1], par.get("rho", 0.0) if par.get("mix") else 0.0)
    if mercado == "Results/Both Teams Score":
        r, b = (opcion.split("/") + [""])[:2]
        f = lambda i, j: ({"Home": i > j, "Draw": i == j, "Away": i < j}.get(r) and (i > 0 and j > 0) == (b == "Yes"))
    else:
        mm = re.match(r"(o|u)/(yes|no) (\d+(?:\.\d+)?)$", opcion)
        if not mm:
            return None
        L = float(mm.group(3))
        f = lambda i, j: ((i + j > L) == (mm.group(1) == "o")) and ((i > 0 and j > 0) == (mm.group(2) == "yes"))
    return sum(m[i][j] for i in range(M.MAXG) for j in range(M.MAXG) if f(i, j))


def sin_margen(ops, opcion):
    """Probabilidad de bet365 sin margen si están todos los lados del mercado; si no, None."""
    ops = {str(o): float(c) for o, c in ops.items() if c}
    m = re.match(r"(Over|Under) (.+)$", opcion)
    mc = re.match(r"[ou]/(?:yes|no) (.+)$", opcion)
    if mc:
        grupo = [f"{a}/{b} {mc.group(1)}" for a in ("o", "u") for b in ("yes", "no")]
    elif re.match(r"(Home|Draw|Away)/(Yes|No)$", opcion):
        grupo = [f"{a}/{b}" for a in ("Home", "Draw", "Away") for b in ("Yes", "No")]
    elif m:
        otro = ("Under " if m.group(1) == "Over" else "Over ") + m.group(2)
        grupo = [opcion, otro]
    elif opcion in ("Yes", "No"):
        grupo = ["Yes", "No"]
    elif opcion in ("Home", "Draw", "Away") and {"Home", "Draw", "Away"} <= set(ops):
        grupo = ["Home", "Draw", "Away"]
    elif opcion in ("Home", "Away") and {"Home", "Away"} <= set(ops) and "Draw" not in ops:
        grupo = ["Home", "Away"]
    else:
        return None
    if not all(g in ops for g in grupo):
        return None
    inv = {g: 1 / ops[g] for g in grupo}
    return inv[opcion] / sum(inv.values())


SOSPECHOSO = 0.12   # si el modelo se separa más de 12 puntos del mercado sin margen, lo normal es que se equivoque él


def nivel(ev, ventaja):
    if ev is None:
        return None
    if ventaja is not None and ventaja > SOSPECHOSO:
        return "A?"
    if ev >= 0.05 and ventaja is not None and ventaja >= 0.03:
        return "A"
    return "B" if ev > 0 else "C"


def picks_telegram():
    """sel → (id del post, prob del sistema actual) de los picks de la cola y de auto."""
    out = {}
    try:
        reg = json.loads((RAIZ / "datos" / "registro_telegram.json").read_text(encoding="utf-8"))
        reg = {x["id"]: x for x in (reg if isinstance(reg, list) else reg.values())}
    except Exception:
        reg = {}
    for f in ("cola.json", "auto.json"):
        try:
            L = json.loads((RAIZ / "publicaciones" / f).read_text(encoding="utf-8"))
        except Exception:
            continue
        for p in (L if isinstance(L, list) else L.get("posts", [])):
            if "pick" not in p.get("id", "") and "escalera" not in p.get("id", ""):
                continue
            for s in p.get("sel") or []:
                out[s] = (p["id"], (reg.get(p["id"]) or {}).get("prob_estimada") or p.get("prob_estimada"))
    return out


def _mismo(a, b):
    try:
        import picks
        return picks.mismo_jugador(a, b)
    except Exception:
        return a.lower() == b.lower()


def anotar(ahora=None, estado=None, estado_j=None):
    ahora = ahora or datetime.now(timezone.utc)
    partidos = None if estado else C.cargar()
    hist, L, D, R = estado or C.correr(partidos, solo_estado=True)
    try:
        est_j = estado_j or J.estado(partidos)
    except Exception as e:
        print("El Becario: sin modelo de jugadores:", e)
        est_j = None
    picks = picks_telegram()
    ts = ahora.strftime("%Y-%m-%dT%H:%M")
    archivos, n = {}, 0
    for f in sorted(PROXIMOS.glob("*.json")):
        try:
            ex = json.loads(f.read_text(encoding="utf-8"))
            pa = ex["partido"]
            inicio = datetime.fromisoformat(pa["fixture"]["date"].replace("Z", "+00:00"))
        except Exception:
            continue
        if not (ahora < inicio <= ahora + timedelta(hours=VENTANA_H)):
            continue
        h, a, liga = pa["teams"]["home"]["id"], pa["teams"]["away"]["id"], pa["league"]["id"]
        _, _, par = C.predecir(hist[h], hist[a], liga, L, D, R)
        if not par:
            continue
        fid = pa["fixture"]["id"]
        dia = inicio.strftime("%Y-%m-%d")
        if dia not in archivos:
            archivos[dia] = [leer(SOMBRA / f"{dia}.json.gz") or {}, False]
        dest = archivos[dia][0]
        for mercado, lista in (ex.get("cuotas") or {}).items():
            if mercado in JUGADOR and est_j:
                n += anotar_jugador(dest, archivos, dia, ts, pa, fid, inicio, liga, par, mercado, lista, est_j, picks)
                continue
            if mercado not in MERCADOS:
                continue
            ops = {o: c for o, c in lista}
            for opcion, c in lista:
                try:
                    c = float(c)
                except (TypeError, ValueError):
                    continue
                if not CUOTA_RANGO[0] <= c <= CUOTA_RANGO[1]:
                    continue
                p = (prob_combinada(par, mercado, opcion) if mercado in ("Results/Both Teams Score",
                     "Total Goals/Both Teams To Score") else EVC.prob_modelo(par, mercado, opcion))
                if p is None:
                    continue
                pm = sin_margen(ops, opcion)
                ev, ven = p * c - 1, (p - pm if pm is not None else None)
                sel = f"{fid}|{mercado}|{opcion}"
                obs = {"ts": ts, "cuota": c, "p_mercado": None if pm is None else round(pm, 4),
                       "p_modelo": round(p, 4), "ev": round(ev, 4), "cuota_justa": round(1 / p, 3),
                       "ventaja": None if ven is None else round(ven, 4), "nivel": nivel(ev, ven)}
                if sel not in dest:
                    archivos[dia][1] = True
                r = dest.setdefault(sel, {"fixture": fid, "partido": f"{pa['teams']['home']['name']} – {pa['teams']['away']['name']}",
                                          "liga": liga, "inicio": inicio.strftime("%Y-%m-%dT%H:%M"), "mercado": mercado,
                                          "opcion": opcion, "primera": obs})
                u = r.get("ultima")
                if not u or u["cuota"] != obs["cuota"] or abs(u["p_modelo"] - obs["p_modelo"]) >= 0.005 \
                        or u["p_mercado"] != obs["p_mercado"]:
                    r["ultima"] = obs
                    archivos[dia][1] = True
                if sel in picks and r.get("pick_telegram") != picks[sel][0]:
                    r["pick_telegram"], r["prob_actual"] = picks[sel]
                    archivos[dia][1] = True
                n += 1
    for dia, (d, cambio) in archivos.items():
        if cambio:
            guardar(SOMBRA / f"{dia}.json.gz", d)
    return n


def anotar_jugador(dest, archivos, dia, ts, pa, fid, inicio, liga, par, mercado, lista, est_j, picks):
    """Mercados de jugador («Nombre - N» = N o más). Probabilidad SI ES TITULAR; bet365 solo da un lado (sin quitar
    margen), así que el nivel máximo es B."""
    st, lado_m = JUGADOR[mercado]
    hecho = 0
    for opcion, c in lista:
        mm = re.match(r"(.+?) - (\d+)$", str(opcion))
        try:
            c = float(c)
        except (TypeError, ValueError):
            continue
        if not mm or not CUOTA_RANGO[0] <= c <= CUOTA_RANGO[1]:
            continue
        nombre, nn = mm.group(1), int(mm.group(2))
        p = None
        for lado in ([lado_m] if lado_m else ["h", "a"]):
            eq = pa["teams"]["home" if lado == "h" else "away"]["id"]
            p = J.prob_jugador(est_j, eq, lado, par, nombre, st, nn, _mismo)
            if p is not None:
                break
        if p is None:
            continue
        ev = p * c - 1
        sel = f"{fid}|{mercado}|{opcion}"
        obs = {"ts": ts, "cuota": c, "p_mercado": None, "p_modelo": round(p, 4), "ev": round(ev, 4),
               "cuota_justa": round(1 / p, 3), "ventaja": None, "nivel": "B" if ev > 0 else "C"}
        if sel not in dest:
            archivos[dia][1] = True
        r = dest.setdefault(sel, {"fixture": fid, "partido": f"{pa['teams']['home']['name']} – {pa['teams']['away']['name']}",
                                  "liga": liga, "inicio": inicio.strftime("%Y-%m-%dT%H:%M"), "mercado": mercado,
                                  "opcion": opcion, "jugador": nombre, "si_titular": True, "primera": obs})
        u = r.get("ultima")
        if not u or u["cuota"] != obs["cuota"] or abs(u["p_modelo"] - obs["p_modelo"]) >= 0.005:
            r["ultima"] = obs
            archivos[dia][1] = True
        if sel in picks and r.get("pick_telegram") != picks[sel][0]:
            r["pick_telegram"], r["prob_actual"] = picks[sel]
            archivos[dia][1] = True
        hecho += 1
    return hecho


def leer(r):
    try:
        with gzip.open(r, "rt", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def guardar(r, d):
    r.parent.mkdir(parents=True, exist_ok=True)
    with gzip.GzipFile(r, "wb", mtime=0) as f:
        f.write(json.dumps(d, ensure_ascii=False, separators=(",", ":"), sort_keys=True).encode("utf-8"))


# ───────────────────────── resultado de un mercado (para el informe) ─────────────────────────
def resultado(m, mercado, opcion):
    mm = re.match(r"(Over|Under) (\d+(?:\.\d+)?)$", str(opcion))
    sobre = (lambda v, L: None if v is None else (v > L if mm.group(1) == "Over" else v < L)) if mm else None
    L = float(mm.group(2)) if mm else None
    gh, ga = m["gh"], m["ga"]
    if mercado == "Goals Over/Under" and mm:
        return sobre(gh + ga, L)
    if mercado == "Both Teams Score":
        return (gh > 0 and ga > 0) == (opcion == "Yes")
    if mercado == "Total - Home" and mm:
        return sobre(gh, L)
    if mercado == "Total - Away" and mm:
        return sobre(ga, L)
    if mercado == "Match Winner":
        return {"Home": gh > ga, "Draw": gh == ga, "Away": gh < ga}.get(opcion)
    if mercado == "Double Chance":
        return {"Home/Draw": gh >= ga, "Draw/Away": gh <= ga, "Home/Away": gh != ga}.get(opcion)
    if mercado == "Results/Both Teams Score":
        r, b = (opcion.split("/") + [""])[:2]
        return bool({"Home": gh > ga, "Draw": gh == ga, "Away": gh < ga}.get(r)) and ((gh > 0 and ga > 0) == (b == "Yes"))
    mc = re.match(r"(o|u)/(yes|no) (\d+(?:\.\d+)?)$", str(opcion))
    if mercado == "Total Goals/Both Teams To Score" and mc:
        return ((gh + ga > float(mc.group(3))) == (mc.group(1) == "o")) and ((gh > 0 and ga > 0) == (mc.group(2) == "yes"))
    pre = {"Corners": "c", "Shots": "t", "ShotOnTarget": "s", "Total Shots": "t", "Total ShotOnGoal": "s"}
    k = next((v for kk, v in pre.items() if mercado.startswith(kk) or kk in mercado), None)
    if mercado in ("Home Corners Over/Under", "Away Corners Over/Under"):
        k = "c"
    if not k or m[k + "h"] is None or m[k + "a"] is None:
        return None
    x, y = float(m[k + "h"]), float(m[k + "a"])
    if "1x2" in mercado:
        return {"Home": x > y, "Draw": x == y, "Away": x < y}.get(opcion)
    if not mm:
        return None
    if mercado.startswith("Home"):
        return sobre(x, L)
    if mercado.startswith("Away"):
        return sobre(y, L)
    return sobre(x + y, L)


def informe():
    jugados = {m["id"]: m for m in C.cargar()}
    filas = []
    for f in sorted(SOMBRA.glob("*.json.gz")):
        for sel, r in (leer(f) or {}).items():
            m = jugados.get(r["fixture"])
            if not m:
                continue
            y = resultado(m, r["mercado"], r["opcion"])
            if y is None:
                continue
            filas.append((r, int(bool(y))))
    out = {"n": len(filas)}
    if not filas:
        print("Sombra: todavía no hay partidos jugados con predicción apuntada")
        return out
    u = [(r["ultima"], y) for r, y in filas]
    con_m = [(o, y) for o, y in u if o["p_mercado"] is not None]
    out["brier_modelo"] = round(C.brier([o["p_modelo"] for o, _ in u], [y for _, y in u]), 4)
    if con_m:
        out["n_con_mercado"] = len(con_m)
        out["brier_modelo_mismos"] = round(C.brier([o["p_modelo"] for o, _ in con_m], [y for _, y in con_m]), 4)
        out["brier_mercado_sin_margen"] = round(C.brier([o["p_mercado"] for o, _ in con_m], [y for _, y in con_m]), 4)
    pk = [(r, y) for r, y in filas if r.get("prob_actual")]
    if pk:
        out["picks_telegram"] = {"n": len(pk),
                                 "brier_actual": round(C.brier([r["prob_actual"] for r, _ in pk], [y for _, y in pk]), 4),
                                 "brier_modelo": round(C.brier([r["ultima"]["p_modelo"] for r, _ in pk], [y for _, y in pk]), 4)}
    for nv in ("A", "A?", "B", "C"):
        sel = [(o["cuota"], y) for o, y in u if o["nivel"] == nv]
        out[f"nivel_{nv}"] = EVC.roi(sel)
    print(json.dumps(out, ensure_ascii=False, indent=1))
    return out


def main():
    if "--informe" in sys.argv:
        informe()
        return
    print(f"El Becario (sombra): {anotar()} cuotas apuntadas con el modelo nuevo (no decide nada)")


if __name__ == "__main__":
    main()
