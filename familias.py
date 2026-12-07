"""
07/12 (Marcos: «¿por qué el bot ha hecho esos picks?… quiero que el bot haga los mejores picks y dejarlo solo… cada
día los hace peor. Vamos a arreglar el bot»). El pick suelto de Telegram se elegía por la probabilidad del modelo
(prob_aprendida), y el modelo se pasa de optimista justo en lo que peor sale: en datos/registro_aciertos.json (todo
lo que el bot apuntó y se resolvió, a cuota 1,30-2,00) las faltas de jugador aciertan el 57 % cuando la cuota ya dice
68 %; la doble oportunidad 52 % (68 %), ambos marcan 48 % (63 %)… y aun así el 8/12 salieron 3 de faltas.

Aquí se mira, con lo que de verdad ha pasado, qué FAMILIAS de pick ganan a la cuota y cuáles no:
  ventaja = acierto real (encogido hacia la cuota si hay pocos casos) − acierto que ya dice la cuota
y a Telegram (sueltos, extras, rescate y escalera) solo van las familias sin ventaja negativa. La tabla se rehace
sola cada vez con el registro, así que si una familia mejora, vuelve.
"""
import json
from functools import lru_cache
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
REGISTRO = RAIZ / "datos" / "registro_aciertos.json"
CUOTA = (1.30, 2.00)
ENCOGER = 10      # casos «de mentira» al ritmo de la cuota: con pocos datos, ni premio ni castigo
MIN_CASOS = 15    # por debajo, la familia no se juzga (pasa)
LISTON = -0.03    # ventaja por debajo de esto → fuera de Telegram


def familia(p):
    m = str(p.get("mercado") or "")
    if "Player" in m or p.get("tipo") == "jugador":
        if "Foul" in m:
            return "jugador:faltas"
        if "On Target" in m:
            return "jugador:tiros a puerta"
        if "Shots" in m:
            return "jugador:tiros"
        return "jugador:" + m
    if m in ("Home Corners Over/Under", "Away Corners Over/Under"):
        return f"{m}|{str(p.get('opcion') or '').split()[0]}"
    if m in ("Goals Over/Under", "Total - Home", "Total - Away"):
        return f"{m}|{str(p.get('opcion') or '').split()[0]}"   # «Over» y «Under» son familias distintas
    return m


@lru_cache(maxsize=1)
def _tabla_cache(mtime):
    try:
        reg = json.loads(REGISTRO.read_text(encoding="utf-8"))
    except Exception:
        return {}
    t = {}
    for v in reg.values():
        c = v.get("cuota") or 0
        if v.get("acierto") is None or not (CUOTA[0] <= c <= CUOTA[1]):
            continue
        a = t.setdefault(familia(v), {"n": 0, "aciertos": 0, "implicita": 0.0})
        a["n"] += 1
        a["aciertos"] += bool(v["acierto"])
        a["implicita"] += 1 / c
    for a in t.values():
        imp = a["implicita"] / a["n"]
        a["implicita"] = round(imp, 3)
        a["real"] = round(a["aciertos"] / a["n"], 3)
        a["ventaja"] = round((a["aciertos"] + ENCOGER * imp) / (a["n"] + ENCOGER) - imp, 3)
    return t


def tabla():
    try:
        return _tabla_cache(REGISTRO.stat().st_mtime)
    except FileNotFoundError:
        return {}


def ventaja(p, t=None):
    a = (t if t is not None else tabla()).get(familia(p))
    if not a or a["n"] < MIN_CASOS:
        return 0.0
    return a["ventaja"]


def apta(p, t=None):
    """¿Esta familia de pick puede ir suelta a Telegram? (no pierde contra su cuota en lo que llevamos)."""
    return ventaja(p, t) >= LISTON


if __name__ == "__main__":
    for f, a in sorted(tabla().items(), key=lambda x: -x[1]["n"]):
        if a["n"] >= MIN_CASOS:
            print(f"{'✅' if a['ventaja'] >= LISTON else '❌'} {f:42} n={a['n']:3} real {a['real']:.0%} "
                  f"cuota {a['implicita']:.0%} ventaja {a['ventaja']:+.3f}")
