"""23/12 (Marcos: «intenta que saque el bot las cuotas de otros lados»): sustituto de API-Football para los
RESULTADOS y el EN DIRECTO, con la API pública de ESPN (gratis, sin clave).

API-Football pasó al plan gratis el 22/12 y ya no da la temporada actual («Free plans do not have access to this
season»). Esta clase imita la parte de API-Football que usa directo.py:
  - get("fixtures", ids="1-2-3")      → partidos con el formato de API-Football (marcador, descanso, estado,
                                         estadísticas de equipo y goles/tarjetas), con NUESTROS ids de partido y
                                         de equipo (sacados de datos/calendario_<liga>.json);
  - get("fixtures/statistics", …)     → [] (ESPN no da los córners por parte);
  - get("fixtures", date=…)           → [] (solo seguimos los partidos del calendario).
El partido se busca en el marcador de ESPN de su liga y su día, por hora de inicio y nombres de los equipos.
"""
import json
import re
import time
import unicodedata
from datetime import datetime, timedelta, timezone
from difflib import SequenceMatcher
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from bot import COMPETICIONES, DATOS, leer

BASE = "https://site.api.espn.com/apis/site/v2/sports/soccer"
# id de liga de API-Football → código de ESPN
LIGAS = {39: "eng.1", 40: "eng.2", 45: "eng.fa", 48: "eng.league_cup", 140: "esp.1", 141: "esp.2",
         143: "esp.copa_del_rey", 135: "ita.1", 137: "ita.coppa_italia", 78: "ger.1", 79: "ger.2",
         81: "ger.dfb_pokal", 61: "fra.1", 66: "fra.coupe_de_france", 2: "uefa.champions", 3: "uefa.europa",
         848: "uefa.europa.conf", 94: "por.1", 88: "ned.1", 203: "tur.1", 144: "bel.1", 179: "sco.1",
         556: "esp.super_cup", 531: "uefa.super_cup"}
ESTADOS = {"STATUS_SCHEDULED": "NS", "STATUS_FIRST_HALF": "1H", "STATUS_HALFTIME": "HT", "STATUS_SECOND_HALF": "2H",
           "STATUS_IN_PROGRESS": "LIVE", "STATUS_END_OF_REGULATION": "2H", "STATUS_OVERTIME": "ET",
           "STATUS_END_OF_EXTRATIME": "ET", "STATUS_SHOOTOUT": "P", "STATUS_FULL_TIME": "FT", "STATUS_FINAL": "FT",
           "STATUS_FINAL_AET": "AET", "STATUS_FINAL_PEN": "PEN", "STATUS_FULL_PEN": "PEN", "STATUS_POSTPONED": "PST",
           "STATUS_CANCELED": "CANC", "STATUS_ABANDONED": "ABD", "STATUS_SUSPENDED": "SUSP", "STATUS_DELAYED": "NS"}
# estadística de ESPN → nombre de API-Football (bot.STATS_CLAVE las pasa a corners, tiros, …)
STATS = {"wonCorners": "Corner Kicks", "totalShots": "Total Shots", "shotsOnTarget": "Shots on Goal",
         "foulsCommitted": "Fouls", "yellowCards": "Yellow Cards", "redCards": "Red Cards",
         "possessionPct": "Ball Possession", "offsides": "Offsides", "saves": "Goalkeeper Saves"}
VACIAS = {"fc", "cf", "afc", "sc", "ac", "ssc", "as", "us", "cd", "ud", "rcd", "sd", "rc", "real", "club", "de",
          "the", "and", "&", "hove", "albion", "calcio", "1", "vfl", "vfb", "tsg", "fsv", "sv", "bsc", "ogc", "stade",
          "olympique", "town", "city", "united", "hotspur", "wanderers", "rovers", "athletic", "athletico"}


def norm(t):
    t = unicodedata.normalize("NFKD", t or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9 ]", " ", t)


def fichas(t):
    return {w for w in norm(t).split() if w not in VACIAS and len(w) > 2}


DISTINTIVAS = {"city", "united", "wednesday", "rovers", "atletico", "athletic", "real", "sporting", "inter", "red",
               "wanderers", "county", "albion", "hotspur", "villa", "palace", "forest", "ham", "town"}


def parecido(a, b):
    """0..1: lo que se parecen dos nombres de equipo («Brighton» / «Brighton & Hove Albion»)."""
    ta, tb = set(norm(a).split()), set(norm(b).split())
    if (ta - tb) & DISTINTIVAS and (tb - ta) & DISTINTIVAS:   # Manchester City / Manchester United
        return 0.0
    fa, fb = fichas(a), fichas(b)
    if fa and fb and (fa & fb):
        return 1.0
    na, nb = norm(a).replace(" ", ""), norm(b).replace(" ", "")
    if na and nb and (na in nb or nb in na):
        return 0.95
    return SequenceMatcher(None, na, nb).ratio()


def bajar(url):
    for intento in range(3):
        try:
            with urlopen(Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=25) as r:
                return json.loads(r.read().decode("utf-8"))
        except (HTTPError, URLError, TimeoutError, ValueError) as e:
            print(f"  ! ESPN {url[-60:]}: {e}")
            time.sleep(2 + 3 * intento)
    return None


def num(v):
    try:
        f = float(str(v).replace("%", ""))
        return int(f) if f == int(f) else f
    except (TypeError, ValueError):
        return None


class ApiEspn:
    def __init__(self, clave=None):
        self.usadas = 0
        self.restantes = None
        self._marcadores = {}
        self._cal = None

    # ------------------------------------------------------------------ nuestros partidos
    def calendario(self):
        if self._cal is None:
            self._cal = {}
            for lg in set(COMPETICIONES) | set(LIGAS):
                for f in leer(DATOS / f"calendario_{lg}.json", []) or []:
                    self._cal[f["fixture"]["id"]] = f
        return self._cal

    def marcador(self, codigo, dia):
        k = (codigo, dia)
        if k not in self._marcadores:
            self.usadas += 1
            self._marcadores[k] = (bajar(f"{BASE}/{codigo}/scoreboard?dates={dia}") or {}).get("events") or []
        return self._marcadores[k]

    def buscar(self, f):
        """Evento de ESPN del partido f (formato de API-Football) o None."""
        codigo = LIGAS.get(f["league"]["id"])
        if not codigo:
            return None
        ini = datetime.fromisoformat(f["fixture"]["date"].replace("Z", "+00:00")).astimezone(timezone.utc)
        mejor, nota_mejor = None, 0
        for d in (ini, ini - timedelta(days=1), ini + timedelta(days=1)):
            for ev in self.marcador(codigo, d.strftime("%Y%m%d")):
                comp = (ev.get("competitions") or [{}])[0]
                eq = {c.get("homeAway"): (c.get("team") or {}).get("displayName", "") for c in comp.get("competitors", [])}
                pl = parecido(f["teams"]["home"]["name"], eq.get("home", ""))
                pv = parecido(f["teams"]["away"]["name"], eq.get("away", ""))
                try:
                    hora = datetime.fromisoformat(ev["date"].replace("Z", "+00:00"))
                    cerca = abs((hora - ini).total_seconds()) <= 6 * 3600
                except (KeyError, ValueError):
                    cerca = False
                nota = pl + pv + (0.5 if cerca else 0)
                if min(pl, pv) >= 0.6 and nota > nota_mejor:
                    mejor, nota_mejor = ev, nota
            if mejor:
                return mejor
        return None

    # ------------------------------------------------------------------ formato de API-Football
    def convertir(self, f, ev):
        comp = (ev.get("competitions") or [{}])[0]
        st = (comp.get("status") or ev.get("status") or {})
        estado = ESTADOS.get((st.get("type") or {}).get("name"), "NS")
        lados = {c.get("homeAway"): c for c in comp.get("competitors", [])}
        ids = {"home": f["teams"]["home"]["id"], "away": f["teams"]["away"]["id"]}
        empezado = estado not in ("NS", "PST", "CANC")
        goles = {l: (num((lados.get(l) or {}).get("score")) if empezado else None) for l in ("home", "away")}
        out = {"fixture": dict(f["fixture"], status={"long": (st.get("type") or {}).get("description"),
                                                      "short": estado,
                                                      "elapsed": num(re.sub(r"[^0-9].*", "", st.get("displayClock") or "")) if empezado else None}),
               "league": f["league"], "teams": f["teams"], "goals": goles,
               "score": {"halftime": {"home": None, "away": None},
                         "fulltime": {"home": goles["home"], "away": goles["away"]} if estado in ("FT", "AET", "PEN") else {"home": None, "away": None}},
               "statistics": [], "events": [], "players": [], "espn": ev.get("id")}
        if not empezado:
            return out
        codigo = LIGAS[f["league"]["id"]]
        self.usadas += 1
        s = bajar(f"{BASE}/{codigo}/summary?event={ev['id']}") or {}
        cab = ((s.get("header") or {}).get("competitions") or [{}])[0]
        for c in cab.get("competitors", []):
            l = c.get("homeAway")
            ls = c.get("linescores") or []
            if l in ("home", "away") and ls:
                out["score"]["halftime"][l] = num(ls[0].get("displayValue"))
        if estado in ("FT", "AET", "PEN"):
            for c in cab.get("competitors", []):   # marcador a los 90': suma de las dos partes
                l = c.get("homeAway")
                ls = [num(x.get("displayValue")) for x in (c.get("linescores") or [])[:2]]
                if l in ("home", "away") and len(ls) == 2 and None not in ls:
                    out["score"]["fulltime"][l] = ls[0] + ls[1]
        nombre_lado = {}
        for t in (s.get("boxscore") or {}).get("teams", []):
            l = t.get("homeAway") or next((c.get("homeAway") for c in cab.get("competitors", [])
                                            if (c.get("team") or {}).get("id") == (t.get("team") or {}).get("id")), None)
            if l not in ids:
                continue
            nombre_lado[(t.get("team") or {}).get("id")] = l
            lst = [{"type": STATS[x["name"]], "value": x.get("displayValue")} for x in t.get("statistics", [])
                   if x.get("name") in STATS]
            out["statistics"].append({"team": {"id": ids[l], "name": f["teams"][l]["name"]}, "statistics": lst})
        for e in s.get("keyEvents") or []:
            tipo = ((e.get("type") or {}).get("text") or "").lower()
            if "goal" in tipo:
                t, det = "Goal", ("Own Goal" if "own" in tipo else "Penalty" if "penalty" in tipo else "Normal Goal")
            elif "yellow" in tipo or "red" in tipo:
                t, det = "Card", ("Red Card" if "red" in tipo else "Yellow Card")
            else:
                continue
            l = nombre_lado.get((e.get("team") or {}).get("id"))
            reloj = (e.get("clock") or {}).get("displayValue") or ""
            m = re.match(r"(\d+)'?(?:\+(\d+))?", reloj)
            ps = [p.get("athlete", {}).get("displayName") for p in e.get("participants", [])]
            out["events"].append({"time": {"elapsed": num(m.group(1)) if m else None, "extra": num(m.group(2)) if m and m.group(2) else None},
                                  "team": {"id": ids.get(l)}, "type": t, "detail": det,
                                  "player": {"name": ps[0] if ps else None},
                                  "assist": {"name": ps[1] if len(ps) > 1 else None}, "comments": None})
        return out

    def get(self, ruta, **params):
        if ruta == "fixtures" and params.get("ids"):
            res = []
            for fid in str(params["ids"]).split("-"):
                f = self.calendario().get(int(fid))
                if not f:
                    continue
                ev = self.buscar(f)
                if ev:
                    res.append(self.convertir(f, ev))
                else:
                    print(f"  ESPN: no encuentro {f['teams']['home']['name']}–{f['teams']['away']['name']} ({fid})")
            return res
        return []


def api_football_caducada():
    """True si API-Football ya no da esta temporada (plan gratis desde el 22/12)."""
    plan = leer(DATOS / "api_plan.json", {}) or {}
    return "Free plans do not have access" in str(plan.get("error") or "")
