"""20/12 (Marcos, fases 2-4: «registro automático de cuotas de bet365 que permita construir un histórico real… no
inventes cuotas de cierre que no hayas capturado»).

Archivo de cuotas. El bot ya baja las cuotas de cada partido próximo (bot.py → datos/proximos/<id>.json, cada 6 h, y
cuotas_frescas.py → datos/cuotas_frescas.json, cada 30 min cerca de los posts), pero borra esos ficheros 6 h después
del partido. Esto los guarda antes, SIN pedir nada nuevo a la API:

  datos/cuotas_historico/AAAA-MM/<fixture>.json.gz
  {"fixture", "liga", "inicio", "local", "visitante",
   "bet365": {"<mercado>|<opción>": {"mercado", "seleccion", "linea", "serie": [[visto_desde, cuota, visto_hasta, fuente], …]}},
   "otras":  {… igual, con la mediana de las otras casas …},
   "ultima_antes_inicio": {"<mercado>|<opción>": [hora, cuota]}}   ← solo con capturas reales antes del inicio

«visto_hasta» es la última vez que se vio ESA cuota: la última captura antes del inicio es eso, una captura, no
«la cuota de cierre» (si la última foto es de 3 h antes, pone 3 h antes).
No toca nada de la publicación. Lo llama el bucle de Telegram cada 5 min.
"""
import gzip
import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
PROXIMOS = RAIZ / "datos" / "proximos"
FRESCAS = RAIZ / "datos" / "cuotas_frescas.json"
ARCHIVO = RAIZ / "datos" / "cuotas_historico"


def linea(opcion):
    """La línea numérica de una opción («Over 2.5» → 2.5, «Kubo - 2» → 2), o None (Home, Yes…)."""
    m = re.search(r"(-?\d+(?:\.\d+)?)\s*$", str(opcion))
    return float(m.group(1)) if m else None


def _ts(x):
    d = datetime.fromisoformat(str(x).replace("Z", "+00:00"))
    return (d if d.tzinfo else d.replace(tzinfo=timezone.utc)).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M")


def anotar(bloque, mercado, opcion, ts, cuota, fuente):
    """Añade una observación. Si la cuota es la misma que la última, solo alarga «visto_hasta»."""
    try:
        cuota = round(float(cuota), 3)
    except (TypeError, ValueError):
        return False
    if cuota <= 1.0:
        return False
    k = f"{mercado}|{opcion}"
    e = bloque.setdefault(k, {"mercado": mercado, "seleccion": opcion, "linea": linea(opcion), "serie": []})
    s = e["serie"]
    if s and s[-1][1] == cuota and s[-1][0] <= ts:
        if ts > s[-1][2]:
            s[-1][2] = ts
            return True
        return False
    if any(p[0] == ts and p[1] == cuota for p in s):
        return False
    s.append([ts, cuota, ts, fuente])
    s.sort(key=lambda p: p[0])
    return True


def ultima_antes(bloque, inicio):
    out = {}
    for k, e in bloque.items():
        antes = [p for p in e["serie"] if p[0] < inicio]
        if antes:
            p = max(antes, key=lambda p: p[0])
            out[k] = [p[2] if p[2] < inicio else p[0], p[1]]
    return out


def ruta(fid, inicio):
    return ARCHIVO / inicio[:7] / f"{fid}.json.gz"


def leer(r):
    try:
        with gzip.open(r, "rt", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def guardar(r, d):
    r.parent.mkdir(parents=True, exist_ok=True)
    with gzip.GzipFile(r, "wb", mtime=0) as f:   # mtime=0: el mismo contenido da el mismo fichero (git no ve cambios)
        f.write(json.dumps(d, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8"))


def de_proximo(ex):
    """(cabecera, observaciones bet365, observaciones otras) de un datos/proximos/<id>.json."""
    p = ex.get("partido") or {}
    fx, lg, tm = p.get("fixture") or {}, p.get("league") or {}, p.get("teams") or {}
    cab = {"fixture": fx.get("id"), "inicio": _ts(fx["date"]) if fx.get("date") else None,
           "liga": lg.get("id"), "liga_nombre": lg.get("name"),
           "local": (tm.get("home") or {}).get("name"), "visitante": (tm.get("away") or {}).get("name")}
    b, o = [], []
    for k, serie in (ex.get("cuotas_hist") or {}).items():
        m, op = k.split("|", 1)
        for ts, c in serie:
            b.append((m, op, _ts(ts), c, "proximos_hist"))
    hora = ex.get("cuotas_hora")
    if hora:
        t = _ts(hora)
        for m, ops in (ex.get("cuotas") or {}).items():
            for op, c in ops:
                b.append((m, op, t, c, "proximos"))
        for m, ops in (ex.get("cuotas_otras") or {}).items():
            for op, c in ops.items():
                o.append((m, op, t, c, "otras_mediana"))
    return cab, b, o


def capturar(proximos=PROXIMOS, frescas=FRESCAS, ahora=None):
    ahora = ahora or datetime.now(timezone.utc)
    cambios = 0
    vistos = {}
    for f in sorted(Path(proximos).glob("*.json")):
        try:
            ex = json.loads(f.read_text(encoding="utf-8"))
            cab, b, o = de_proximo(ex)
        except Exception:
            continue
        if not cab["fixture"] or not cab["inicio"]:
            continue
        vistos[str(cab["fixture"])] = (cab, b, o)
    try:
        fr = json.loads(Path(frescas).read_text(encoding="utf-8"))
    except Exception:
        fr = {}
    for fid, v in fr.items():
        if fid in vistos and v.get("hora"):
            t = _ts(v["hora"])
            vistos[fid][1].extend((m, op, t, c, "frescas") for m, ops in (v.get("cuotas") or {}).items()
                                  for op, c in ops.items())
    for fid, (cab, b, o) in vistos.items():
        r = ruta(fid, cab["inicio"])
        d = leer(r) or dict(cab, bet365={}, otras={})
        hubo = False
        for m, op, t, c, fu in b:
            if t < cab["inicio"]:   # desde el inicio ya es cuota en directo: no vale
                hubo |= anotar(d["bet365"], m, op, t, c, fu)
        for m, op, t, c, fu in o:
            if t < cab["inicio"]:
                hubo |= anotar(d["otras"], m, op, t, c, fu)
        d.update({k: v for k, v in cab.items() if v is not None})
        if hubo or "ultima_antes_inicio" not in d:
            d["ultima_antes_inicio"] = ultima_antes(d["bet365"], cab["inicio"])
            guardar(r, d)
            cambios += 1
    return cambios


def main():
    n = capturar()
    print(f"Cuotas histórico: {n} partidos actualizados")


if __name__ == "__main__":
    main()
