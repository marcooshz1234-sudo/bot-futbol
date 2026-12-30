"""23/12 (Marcos: «intenta que saque el bot las cuotas de otros lados»): cuotas de bet365 desde OddsPapi.

Desde el 22/12 API-Football está en el plan gratis y no da cuotas de esta temporada. Mientras sea así, este script
pone en datos/proximos/<id>.json las cuotas de bet365 que da OddsPapi (secreto ODDSPAPI_KEY, plan gratis de 250
peticiones al mes), con los MISMOS nombres de mercado que usaba API-Football («Match Winner», «Both Teams Score»,
«Home Corners Over/Under»…), para que Threads, Instagram, las plantillas y los «sel» sigan funcionando igual.

- Solo partidos de las grandes competiciones en las próximas 36 h, y cada uno como mucho cada 10 h.
- Las cuotas viejas de API-Football se quitan (no se publica con cuotas pasadas: «que no vuelva a pasar»).
- Tope: 25 peticiones al día y 230 al mes (datos/oddspapi_uso.json).
- Mercados: ganador, doble oportunidad, ambos marcan (y por partes), goles (total, por partes y por equipo),
  ganar las dos partes / alguna parte, marcar en las dos partes, portería a cero y córners (1X2, total, por equipo
  y 1.ª parte). Tarjetas y jugadores no los da OddsPapi gratis.
"""
import json
import os
import sys
import time
from datetime import datetime, timedelta, timezone
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from bot import DATOS, MADRID, leer
from fuente_espn import api_football_caducada, parecido

API = "https://api.oddspapi.io/v4"
USO = DATOS / "oddspapi_uso.json"
MERCADOS = DATOS / "oddspapi_mercados.json"
PROXIMOS = DATOS / "proximos"
TOPE_DIA, TOPE_MES = int(os.environ.get("ODDSPAPI_TOPE_DIA") or 25), 230
REFRESCO = timedelta(hours=10)
VENTANA = timedelta(hours=float(os.environ.get("ODDSPAPI_VENTANA_H") or 36))
# torneo de OddsPapi → liga de API-Football (la de datos/calendario_<liga>.json)
TORNEOS = {17: 39, 8: 140, 23: 135, 35: 78, 34: 61, 7: 2, 679: 3, 34480: 848, 329: 143, 19: 45, 21: 48,
           328: 137, 217: 81, 335: 66, 18: 40}

LADO = {"Team 1": "Home", "Team 2": "Away"}
TRES = {"1": "Home", "X": "Draw", "2": "Away"}
DOBLE = {"1X": "Home/Draw", "12": "Home/Away", "2X": "Draw/Away", "X2": "Draw/Away"}
SIMPLE = {"Full Time Result": "Match Winner", "First Half Result": "First Half Winner",
          "Second Half Result": "Second Half Winner", "Corners - 1X2": "Corners 1x2"}
SI_NO = {"Both Teams To Score": "Both Teams Score", "Both Teams To Score First Half": "Both Teams Score - First Half",
         "Both Teams To Score Second Half": "Both Teams To Score - Second Half"}
LINEAS = {"Over Under Full Time": "Goals Over/Under", "Over Under First Half": "Goals Over/Under First Half",
          "Over Under Second Half": "Goals Over/Under - Second Half", "Over Under Team 1": "Total - Home",
          "Over Under Team 2": "Total - Away", "Corners - Over Under Full Time": "Corners Over Under",
          "Corners - Over Under Team 1": "Home Corners Over/Under",
          "Corners - Over Under Team 2": "Away Corners Over/Under",
          "Corners - Over Under First Half": "Total Corners (1st Half)"}
EQUIPO_SI = {"To Win Both Halves": "Win Both Halves", "To Win Either Halves": "To Win Either Half",
             "To Score in Both Halves": "To Score In Both Halves By Teams"}


def linea(h):
    h = float(h)
    return str(int(h)) if h == int(h) else str(h)


def convertir(bookmaker_odds, defs):
    """bookmakerOdds['bet365']['markets'] de OddsPapi → {mercado de API-Football: [[opción, "cuota"], …]}."""
    out = {}
    for mid, m in (bookmaker_odds or {}).get("markets", {}).items():
        d = defs.get(str(mid))
        if not d or m.get("marketActive") is False:
            continue
        nombre, h, salidas = d
        for oid, o in (m.get("outcomes") or {}).items():
            pj = ((o or {}).get("players") or {}).get("0") or {}
            precio = pj.get("price")
            if not precio or pj.get("active") is False or float(precio) <= 1.0:
                continue
            op = salidas.get(str(oid))
            clave = valor = None
            if nombre in SIMPLE:
                clave, valor = SIMPLE[nombre], TRES.get(op)
            elif nombre == "Double Chance Full Time":
                clave, valor = "Double Chance", DOBLE.get(op)
            elif nombre in SI_NO:
                clave, valor = SI_NO[nombre], op if op in ("Yes", "No") else None
            elif nombre in LINEAS and op in ("Over", "Under"):
                # líneas asiáticas (2,25 / 1,75 / 4) fuera: en bet365 van aparte; enteras solo en córners totales
                if float(h) % 0.5 or (float(h) == int(float(h)) and LINEAS[nombre] != "Corners Over Under"):
                    continue
                clave, valor = LINEAS[nombre], f"{op} {linea(h)}"
            elif nombre.endswith("Clean Sheet") and op in ("Yes", "No"):
                clave, valor = f"Clean Sheet - {LADO[nombre[:6]]}", op
            else:
                for k, api in EQUIPO_SI.items():
                    if nombre.endswith(k) and op == "Yes":
                        clave, valor = api, LADO.get(nombre[:6])
            if clave and valor:
                lst = out.setdefault(clave, [])
                if not any(v == valor for v, _ in lst):
                    lst.append([valor, f"{float(precio):.2f}"])
    return out


def bajar(ruta, clave, **kw):
    url = f"{API}/{ruta}?" + "&".join(f"{k}={v}" for k, v in dict(kw, apiKey=clave).items())
    for intento in range(3):
        try:
            with urlopen(Request(url, headers={"User-Agent": "bot-futbol"}), timeout=40) as r:
                return json.loads(r.read().decode("utf-8"))
        except HTTPError as e:
            if e.code == 429:
                time.sleep(3)
                continue
            print(f"  ! OddsPapi {ruta}: {e.code} {e.read()[:200]!r}")
            return None
        except (URLError, TimeoutError, ValueError) as e:
            print(f"  ! OddsPapi {ruta}: {e}")
            time.sleep(3)
    return None


def nuestros_partidos(ahora):
    """Partidos del calendario (formato API-Football) de las ligas de TORNEOS en las próximas 36 h."""
    res = []
    for lg in set(TORNEOS.values()):
        for f in leer(DATOS / f"calendario_{lg}.json", []) or []:
            try:
                ini = datetime.fromisoformat(f["fixture"]["date"].replace("Z", "+00:00"))
            except (KeyError, ValueError):
                continue
            if ahora + timedelta(minutes=20) < ini < ahora + VENTANA and f["fixture"]["status"]["short"] in ("NS", "TBD"):
                res.append(f)
    return res


def casar(f, fixtures):
    ini = datetime.fromisoformat(f["fixture"]["date"].replace("Z", "+00:00"))
    mejor, nota_mejor = None, 0
    for x in fixtures:
        if TORNEOS.get(x.get("tournamentId")) != f["league"]["id"]:
            continue
        try:
            h = datetime.fromisoformat(x["startTime"].replace("Z", "+00:00"))
        except (KeyError, ValueError):
            continue
        if abs((h - ini).total_seconds()) > 6 * 3600:
            continue
        pl = parecido(f["teams"]["home"]["name"], x.get("participant1Name") or "")
        pv = parecido(f["teams"]["away"]["name"], x.get("participant2Name") or "")
        if min(pl, pv) >= 0.6 and pl + pv > nota_mejor:
            mejor, nota_mejor = x, pl + pv
    return mejor


def guardar_uso(uso):
    USO.write_text(json.dumps(uso, ensure_ascii=False), encoding="utf-8")


def main(forzar=False):
    if not forzar and not api_football_caducada():
        print("OddsPapi (cuotas): API-Football sigue dando cuotas, no hace falta")
        return
    clave = os.environ.get("ODDSPAPI_KEY")
    if not clave:
        print("OddsPapi (cuotas): sin ODDSPAPI_KEY")
        return
    ahora = datetime.now(timezone.utc)
    hoy, mes = ahora.astimezone(MADRID).strftime("%Y-%m-%d"), ahora.astimezone(MADRID).strftime("%Y-%m")
    uso = leer(USO, {}) or {}
    if uso.get("mes") != mes:
        uso = {"mes": mes, "total": 0, "dias": {}}
    usadas_hoy = uso["dias"].get(hoy, 0)

    def queda():
        return usadas_hoy < TOPE_DIA and uso["total"] < TOPE_MES

    partidos = []
    for f in nuestros_partidos(ahora):
        ex = leer(PROXIMOS / f"{f['fixture']['id']}.json", {}) or {}
        hora = ex.get("cuotas_hora") if ex.get("cuotas_fuente") == "oddspapi-bet365" else None
        try:
            vieja = not hora or ahora - datetime.fromisoformat(hora) > REFRESCO
        except ValueError:
            vieja = True
        if vieja:
            partidos.append(f)
    print(f"OddsPapi (cuotas): {len(partidos)} partidos por actualizar · llevamos {usadas_hoy} hoy y {uso['total']} este mes")
    if not partidos or not queda():
        return
    defs = leer(MERCADOS, {}) or {}
    # 30/12: la lista general de partidos viene recortada y en días llenos no traía la Premier («sin partido en
    # OddsPapi» en los 7 del 30/12): se pide por torneo, solo los de las ligas que hacen falta
    rango = {"from": ahora.strftime("%Y-%m-%d"), "to": (ahora + VENTANA).strftime("%Y-%m-%d")}
    inverso = {}
    for t, lg in TORNEOS.items():
        inverso.setdefault(lg, t)
    fixtures = []
    for lg in sorted({f["league"]["id"] for f in partidos}):
        if lg not in inverso or not queda():
            continue
        fx = bajar("fixtures", clave, sportId=10, tournamentId=inverso[lg], **rango)
        usadas_hoy += 1
        uso["total"] += 1
        fixtures += fx if isinstance(fx, list) else (fx or {}).get("data") or []
    hechos = 0
    PROXIMOS.mkdir(parents=True, exist_ok=True)
    prioridad = [39, 140, 2, 3, 135, 78, 61, 143, 848]   # con pocas peticiones, primero Premier, LaLiga y Europa
    for f in sorted(partidos, key=lambda f: (prioridad.index(f["league"]["id"]) if f["league"]["id"] in prioridad
                                              else 99, f["fixture"]["date"])):
        if not queda():
            print("OddsPapi (cuotas): tope de peticiones alcanzado")
            break
        x = casar(f, fixtures)
        nombre = f"{f['teams']['home']['name']}–{f['teams']['away']['name']}"
        if not x:
            print(f"  sin partido en OddsPapi: {nombre}")
            continue
        r = bajar("odds", clave, fixtureId=x["fixtureId"], bookmakers="bet365")
        usadas_hoy += 1
        uso["total"] += 1
        time.sleep(1.2)
        b365 = ((r or {}).get("bookmakerOdds") or {}).get("bet365")
        cuotas = convertir(b365, defs)
        if not cuotas:
            print(f"  sin cuotas de bet365: {nombre}")
            continue
        ruta = PROXIMOS / f"{f['fixture']['id']}.json"
        ex = leer(ruta, {}) or {}
        ex.setdefault("partido", f)
        ex.setdefault("lesiones", [])
        ex.setdefault("h2h", [])
        ex.setdefault("prediccion", {})
        ex["cuotas"], ex["cuotas_otras"] = cuotas, {}
        ex["cuotas_hora"] = ahora.isoformat()
        ex["cuotas_fuente"] = "oddspapi-bet365"
        ex["actualizado"] = ex.get("actualizado") or ahora.isoformat()
        hist = ex.setdefault("cuotas_hist", {})   # mismo formato que bot.py: {"Mercado|Opción": [[hora, cuota]]}
        marca = ahora.astimezone(MADRID).strftime("%Y-%m-%dT%H:%M")
        for m, ops in cuotas.items():
            for op, c in ops:
                serie = hist.setdefault(f"{m}|{op}", [])
                if not serie or serie[-1][1] != c:
                    serie.append([marca, c])
                    del serie[:-12]
        ruta.write_text(json.dumps(ex, ensure_ascii=False), encoding="utf-8")
        hechos += 1
        print(f"  {nombre}: {len(cuotas)} mercados de bet365")
    uso["dias"] = {k: v for k, v in uso["dias"].items() if k >= (ahora - timedelta(days=10)).strftime("%Y-%m-%d")}
    uso["dias"][hoy] = usadas_hoy
    guardar_uso(uso)
    print(f"OddsPapi (cuotas): {hechos} partidos con cuotas · {usadas_hoy} peticiones hoy, {uso['total']} este mes")


if __name__ == "__main__":
    main(forzar="--forzar" in sys.argv)
