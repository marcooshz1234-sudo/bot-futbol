"""16/12 tarde (órdenes de Marcos para Threads, 1-11): comprueba un día de posts de Threads contra las normas.
Uso: python3 auditar_threads.py [AAAA-MM-DD]   (los posts de ese día en auto.json + cola.json que van a Threads)
"""
import json
import re
import sys
from collections import Counter
from datetime import datetime

from bot import MADRID, RAIZ, leer

INGLES = re.compile(r"\b(BTTS|Win|WIN|Over|OVER|Under|UNDER|X1|X2|1X|Draw|DRAW|Home|Away|Yes|No|GG|NG)\b")
HORA = re.compile(r"\b\d{1,2}:\d\d\b")
MAX = 500


def es_threads(p):
    if p.get("solo_en") and "threads" not in p["solo_en"]:
        return False
    if re.search(r"verde|rojo|balance|resumen", p.get("id", "")) or p.get("verde_de"):
        return False
    return "-loca-th-" in p.get("id", "") or p.get("solo_redes") or (p.get("solo_en") and "threads" in p["solo_en"])


def tipo(p):
    m = re.search(r"-loca-th-(?:noche-)?\d{4}-(.+)$", p.get("id", ""))
    return m.group(1) if m else p.get("id", "")[11:]


def problemas_post(p):
    t = p.get("texto") or ""
    ty = tipo(p)
    out = []
    if len(t) > MAX:
        out.append(f"{len(t)} caracteres")
    m = INGLES.search(t)
    if m:
        out.append(f"inglés: «{m.group(0)}»")
    if "(fem.)" in t or re.search(r"⭐[^\n]*(?:\(fem|FEM)", t):
        out.append("femenino sin «EQUIPO – EQUIPO (FEM.)» con bandera")
    if ty == "picks":
        filas = [l for l in t.split("\n")[1:] if l.strip()]
        if any(not re.match(r"^✅\d+\. ", l) for l in filas):
            out.append("picks sin «✅1., ✅2.…»")
        if any(" – " not in l and " vs " not in l for l in filas if l.startswith("✅")):
            out.append("picks sin contra quién se juega")
    if (ty in ("picks", "tapados") or ty.startswith("lista")) and HORA.search(t):
        out.append("lista con horas")
    return out


def auditar(posts):
    """→ {norma: [detalle]} con lo que no cumple."""
    th = sorted([p for p in posts if es_threads(p)], key=lambda p: p["fecha"])
    res = {}
    textos = Counter(re.sub(r"\s+", " ", p.get("texto") or "") for p in th)
    res["2 · mismo post dos veces"] = [f"{n}× «{t[:40]}…»" for t, n in textos.items() if n > 1]
    sels = Counter(s for p in th for s in set(p.get("sel") or []))
    res["3 · selección en más de 2 posts"] = [f"{s} en {n}" for s, n in sels.items() if n > 2]
    n_corners = sum(1 for p in th if tipo(p) == "lista-corners")
    res["5 · CÓRNERS DEL DÍA más de 2"] = [f"{n_corners} veces"] if n_corners > 2 else []
    for p in th:
        for x in problemas_post(p):
            res.setdefault("6-10 · " + x.split(":")[0].split(" sin")[0], []).append(f"{p['fecha'][11:16]} {tipo(p)}: {x}")
    cab = [(p["fecha"][11:16], (p.get("texto") or " ")[:2]) for p in th]
    res["11 · mismo emoji de cabecera seguido"] = [f"{a[0]}-{b[0]}" for a, b in zip(cab, cab[1:]) if a[1] == b[1]]
    res["_total"] = [str(len(th))]
    res["_tipos"] = [", ".join(f"{k} {v}" for k, v in Counter(tipo(p) for p in th).most_common())]
    return res


def informe(res):
    out = [f"Posts de Threads: {res['_total'][0]} ({res['_tipos'][0]})"]
    for k, v in res.items():
        if k.startswith("_"):
            continue
        out.append(f"{'✅' if not v else '❌'} {k}" + ("" if not v else f": {len(v)} — " + "; ".join(v[:4])))
    return "\n".join(out)


if __name__ == "__main__":
    dia = sys.argv[1] if len(sys.argv) > 1 else datetime.now(MADRID).strftime("%Y-%m-%d")
    posts = [p for f in ("auto.json", "cola.json") for p in leer(RAIZ / "publicaciones" / f, []) or []
             if str(p.get("fecha", ""))[:10] == dia]
    print(informe(auditar(posts)))
