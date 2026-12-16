"""16/12 (segunda orden, punto 4: «Documentar qué líneas suelen faltar más»). Qué líneas trae el feed de bet365
(datos/proximos, vía API-Football) por mercado: cuántas líneas por partido y en cuántos partidos falta el mercado.
Uso: python3 lineas_feed.py
"""
import json
from collections import defaultdict

from bot import DATOS

MERCADOS = ("Home Corners Over/Under", "Away Corners Over/Under", "Corners Over Under", "Total Corners (1st Half)",
            "Goals Over/Under", "Total - Home", "Total - Away", "Home Player Shots", "Away Player Shots",
            "Player Fouls Committed", "Away Player Shots On Target Total", "Cards Over/Under", "Corners 1x2")


def informe():
    lineas, partidos = defaultdict(list), 0
    for f in (DATOS / "proximos").glob("*.json"):
        try:
            ex = json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            continue
        if not ex.get("cuotas"):
            continue
        partidos += 1
        for m in MERCADOS:
            lineas[m].append(len((ex["cuotas"].get(m) or [])))
    out = [f"Feed de bet365: {partidos} partidos con cuotas", "",
           "| Mercado | Partidos que lo traen | Líneas por partido (media) | Partidos con 1 sola línea (Over+Under) |",
           "|---|---|---|---|"]
    for m in MERCADOS:
        v = lineas[m]
        con = [x for x in v if x]
        out.append(f"| {m} | {len(con)}/{partidos} | {sum(con) / len(con) if con else 0:.1f} | {sum(1 for x in con if x <= 2)} |")
    return "\n".join(out)


if __name__ == "__main__":
    print(informe())
