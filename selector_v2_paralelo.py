"""16/12 tarde (orden de Marcos, punto 11): «Prueba el selector nuevo (selector_v2), que está hecho pero apagado, una
semana en paralelo y sin publicar. Luego enséñame la comparación.»

Cada día, a partir de las 10:00 (una vez), se apunta en datos/selector_v2_paralelo/AAAA-MM-DD.json:
  - «nuevo»: lo que habría sacado selector_v2 (picks del canal y escalera), con cuota de bet365 y % estimado;
  - «actual»: lo que el selector de ahora (sistema_picks.plan_dia) deja pasar de los picks del bot ese día.
No publica nada ni toca la cola. Al cabo de la semana: python3 selector_v2_paralelo.py --comparar DESDE HASTA
→ tabla de aciertos de los dos (resultado de cada selección con escalera.resultado) y lo que se publicó de verdad.
"""
import json
import sys
from datetime import datetime, timedelta

from bot import DATOS, MADRID, RAIZ, leer

CARPETA = DATOS / "selector_v2_paralelo"
DESDE_HORA = "10:00"
INICIO = "2026-12-17"   # una semana: del 17 al 23/12


def _fila(p):
    return {"sel": f"{p['partido_id']}|{p['mercado']}|{p['opcion']}", "texto": p.get("texto"), "cuota": p.get("cuota"),
            "prob": p.get("prob"), "partido": f"{p.get('local', '')} – {p.get('visitante', '')}".strip(" –"),
            "liga_id": p.get("liga_id")}


def foto_del_dia(dia):
    import selector_v2 as S
    import sistema_picks as SP
    cands = S.candidatos(dia)
    nuevo = [_fila(p) for p in S.plan(cands, dia=dia)]
    esc = S.escalera(dia)
    auto = [dict(p, _auto=True) for p in leer(RAIZ / "publicaciones" / "auto.json", []) or []
            if str(p.get("fecha", ""))[:10] == dia]
    auto = [p for p in auto if SP.es_pick_auto(p)]
    plan = SP.plan_dia(dia, auto) if auto else {}
    actual = [{"sel": (p.get("sel") or [""])[0], "texto": (p.get("texto") or "").split("\n")[0][:80],
               "cuota": (p.get("cuotas") or [None])[0], "id": p["id"]} for p in auto if plan.get(p["id"], ("no",))[0] == "sale"]
    return {"dia": dia, "hecho": datetime.now(MADRID).strftime("%Y-%m-%dT%H:%M"), "nuevo": nuevo,
            "escalera_nueva": _fila(esc) if esc else None, "actual": actual,
            "candidatos_nuevo": len(cands)}


def main(ahora=None):
    ahora = ahora or datetime.now(MADRID)
    dia = ahora.strftime("%Y-%m-%d")
    if dia < INICIO or ahora.strftime("%H:%M") < DESDE_HORA:
        return None
    f = CARPETA / f"{dia}.json"
    if f.exists():
        return None
    CARPETA.mkdir(parents=True, exist_ok=True)
    d = foto_del_dia(dia)
    f.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"selector_v2 en paralelo: {len(d['nuevo'])} picks nuevos, {len(d['actual'])} del actual ({dia})")
    return d


def _res(sel, resolver):
    return resolver(sel) if sel else "pendiente"


def comparar(desde, hasta, resolver=None):
    """Tabla para Marcos: aciertos del selector nuevo, del actual y de lo publicado (registro_telegram)."""
    if resolver is None:
        from registro_picks import resultado_sel as resolver
    reg = leer(DATOS / "registro_telegram.json", {}) or {}
    reg = list(reg.values()) if isinstance(reg, dict) else reg
    filas, tot = [], {"nuevo": [0, 0], "actual": [0, 0], "publicado": [0, 0], "escalera": [0, 0]}
    d = datetime.fromisoformat(desde)
    while d.strftime("%Y-%m-%d") <= hasta:
        dia = d.strftime("%Y-%m-%d")
        d += timedelta(days=1)
        x = leer(CARPETA / f"{dia}.json")
        if not x:
            continue
        cuenta = {}
        for k, lista in (("nuevo", x["nuevo"]), ("actual", x["actual"]),
                         ("escalera", [x["escalera_nueva"]] if x.get("escalera_nueva") else []),
                         ("publicado", [{"sel": (r.get("sel") or [""])[0] if isinstance(r.get("sel"), list) else r.get("sel")}
                                        for r in reg if str(r.get("fecha", ""))[:10] == dia and r.get("publicado")
                                        and not r.get("borrado")])):
            rs = [_res(p.get("sel"), resolver) for p in lista]
            v, cerr = rs.count("verde"), sum(1 for r in rs if r in ("verde", "rojo"))
            tot[k][0] += v
            tot[k][1] += cerr
            cuenta[k] = f"{v}/{cerr}" + (f" (+{len(rs) - cerr} sin cerrar)" if len(rs) > cerr else "")
        filas.append(f"| {dia} | {cuenta['nuevo']} | {cuenta['actual']} | {cuenta['publicado']} | {cuenta['escalera']} |")
    pct = lambda a: f"{a[0]}/{a[1]} ({a[0] / a[1]:.0%})" if a[1] else "—"
    return "\n".join(["| Día | Selector nuevo | Selector actual | Publicado | Escalera nueva |", "|---|---|---|---|---|"]
                     + filas + [f"| **Total** | **{pct(tot['nuevo'])}** | **{pct(tot['actual'])}** | **{pct(tot['publicado'])}** "
                                f"| **{pct(tot['escalera'])}** |"])


if __name__ == "__main__":
    if "--comparar" in sys.argv:
        a = [x for x in sys.argv[1:] if not x.startswith("--")]
        print(comparar(a[0] if a else INICIO, a[1] if len(a) > 1 else datetime.now(MADRID).strftime("%Y-%m-%d")))
    else:
        main()
