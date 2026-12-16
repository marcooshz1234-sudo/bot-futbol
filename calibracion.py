"""16/12 (orden de Marcos, punto 3.2: «Bucle de aprendizaje»). Esqueleto de la calibración del bot.

Lee datos/registro_telegram.json (registro_picks.py, se actualiza cada hora con los resultados) y, cada 40-50 picks
cerrados nuevos o cada domingo, mira:
  - sobre/infraestimación: % estimado frente al acierto real, por tramos;
  - rendimiento por mercado (familia: goles, resultado, córners, jugador…);
  - rendimiento por rango de cuota;
  - jugador frente a equipo;
  - competiciones problemáticas;
  - publicados frente a no publicados (si el filtro está quitando picks buenos o dejando malos).
Y manda a Marcos (privado «Operaciones») un resumen con PROPUESTAS CONCRETAS de ajuste. No cambia nada solo:
los cambios de listón los aprueba Marcos (y luego se tocan en sistema_picks.py con su test).
Uso: python3 calibracion.py [--forzar]   (también la llama registro_picks.main)
"""
import json
import sys
from collections import defaultdict
from datetime import datetime

from bot import DATOS, MADRID, leer

REGISTRO = DATOS / "registro_telegram.json"
ESTADO = DATOS / "calibracion_estado.json"
INFORME = DATOS / "calibracion_informe.md"
CADA = 40                     # «cada 40-50 picks»
MIN_GRUPO = 8                 # con menos casos no se propone nada de ese grupo
TRAMOS_PROB = ((0.0, 0.70), (0.70, 0.75), (0.75, 0.80), (0.80, 0.85), (0.85, 1.01))
TRAMOS_CUOTA = ((1.0, 1.40), (1.40, 1.55), (1.55, 1.70), (1.70, 1.90), (1.90, 2.30), (2.30, 99))


def cerrados(reg):
    return [r for r in reg.values() if r.get("resultado") in ("verde", "rojo")]


def _pct(xs):
    return sum(xs) / len(xs) if xs else None


def agrupa(filas, clave):
    g = defaultdict(list)
    for r in filas:
        k = clave(r)
        if k is not None:
            g[k].append(r["resultado"] == "verde")
    return {k: (len(v), sum(v), _pct(v)) for k, v in g.items()}


def tramo(x, tramos):
    try:
        x = float(x)
    except (TypeError, ValueError):
        return None
    for lo, hi in tramos:
        if lo <= x < hi:
            return f"{lo:.2f}-{hi:.2f}" if hi < 10 else f"{lo:.2f}+"
    return None


def analisis(reg):
    f = cerrados(reg)
    pub = [r for r in f if r.get("publicado") and not r.get("borrado")]
    out = {"n": len(f), "n_publicados": len(pub)}
    out["por_prob"] = {}
    for lo, hi in TRAMOS_PROB:
        xs = [r for r in f if r.get("prob_estimada") is not None and lo <= float(r["prob_estimada"]) < hi]
        if xs:
            est = sum(float(r["prob_estimada"]) for r in xs) / len(xs)
            real = _pct([r["resultado"] == "verde" for r in xs])
            out["por_prob"][f"{lo:.0%}-{min(hi, 1):.0%}"] = (len(xs), round(est, 3), round(real, 3))
    out["por_mercado"] = agrupa(f, lambda r: r.get("familia") or "?")
    out["por_cuota"] = agrupa(f, lambda r: tramo(r.get("cuota"), TRAMOS_CUOTA))
    out["jugador_vs_equipo"] = agrupa(f, lambda r: "jugador" if "jugador" in str(r.get("familia")) else "equipo")
    out["por_competicion"] = agrupa(f, lambda r: r.get("competicion") or (f"liga {r['liga_id']}" if r.get("liga_id") else "?"))
    out["por_fuente"] = agrupa(f, lambda r: r.get("fuente_stats"))
    out["publicado_vs_no"] = agrupa(f, lambda r: "publicado" if r.get("publicado") else "no publicado")
    # 16/12 (segunda orden, punto 4): los picks cuya línea no venía en el feed de bet365, aparte
    out["linea_sin_feed"] = agrupa(f, lambda r: "línea no estaba en el feed" if r.get("linea_sin_feed") else "línea en el feed")
    return out


def propuestas(a):
    """Propuestas concretas a partir del análisis (texto para Marcos)."""
    p = []
    for t, (n, est, real) in a["por_prob"].items():
        if n >= MIN_GRUPO and real < est - 0.08:
            p.append(f"Los del tramo {t} aciertan {real:.0%} con {est:.0%} estimado ({n} picks): sobreestimamos. "
                     f"Propuesta: subir el listón 3-5 puntos o restar 0,05 a ese tipo de pick.")
        elif n >= MIN_GRUPO and real > est + 0.08:
            p.append(f"Los del tramo {t} aciertan {real:.0%} con {est:.0%} estimado ({n}): infraestimamos; "
                     "se podría bajar el listón 2-3 puntos ahí para sacar más picks.")
    for k, (n, ok, pct) in a["por_mercado"].items():
        if n >= MIN_GRUPO and pct < 0.60:
            p.append(f"Mercado «{k}»: {ok}/{n} ({pct:.0%}). Propuesta: listón propio de 80 % para «{k}» o quitarlo.")
    for k, (n, ok, pct) in a["por_cuota"].items():
        if n >= MIN_GRUPO and pct < 0.55:
            p.append(f"Cuotas {k}: {ok}/{n} ({pct:.0%}). Propuesta: no publicar en ese rango sin 80 %.")
    for k, (n, ok, pct) in a["por_competicion"].items():
        if n >= 6 and pct < 0.55:
            p.append(f"Competición «{k}»: {ok}/{n} ({pct:.0%}). Propuesta: sacarla de Telegram.")
    pv = a["publicado_vs_no"]
    if all(x in pv for x in ("publicado", "no publicado")) and pv["no publicado"][0] >= MIN_GRUPO \
            and pv["no publicado"][2] > pv["publicado"][2] + 0.05:
        p.append(f"Los que el filtro NO dejó salir aciertan {pv['no publicado'][2]:.0%} y los publicados "
                 f"{pv['publicado'][2]:.0%}: el filtro está quitando picks buenos. Propuesta: revisar qué regla los frena.")
    return p or ["Sin cambios: nada se aparta lo bastante (o aún hay pocos picks por grupo)."]


def texto(a, ahora):
    def bloque(t, d):
        filas = sorted(d.items(), key=lambda kv: -kv[1][0])
        return [t] + [f"  • {k}: {ok}/{n} ({pct:.0%})" for k, (n, ok, pct) in filas[:8]]
    lin = [f"📊 CALIBRACIÓN DEL BOT · {ahora:%d/%m %H:%M}", f"{a['n']} picks cerrados ({a['n_publicados']} publicados)", "",
           "Estimado vs real:"] + [f"  • {t}: {n} picks, estimado {e:.0%}, real {r:.0%}" for t, (n, e, r) in a["por_prob"].items()]
    lin += [""] + bloque("Por mercado:", a["por_mercado"]) + [""] + bloque("Por cuota:", a["por_cuota"])
    lin += [""] + bloque("Jugador vs equipo:", a["jugador_vs_equipo"]) + [""] + bloque("Competiciones:", a["por_competicion"])
    lin += [""] + bloque("Fuente:", a["por_fuente"]) + [""] + bloque("Filtro:", a["publicado_vs_no"])
    lin += [""] + bloque("Cuota de bet365 en el feed:", a.get("linea_sin_feed") or {})
    lin += ["", "🛠️ Propuestas (no se aplica nada sin tu OK):"] + [f"  {i}. {x}" for i, x in enumerate(propuestas(a), 1)]
    return "\n".join(lin)


def toca(ahora, n_cerrados, estado):
    """Cada 40 picks cerrados nuevos o el domingo (una vez)."""
    ult_n = estado.get("n", 0)
    domingo = ahora.weekday() == 6 and estado.get("dia") != ahora.strftime("%Y-%m-%d")
    return n_cerrados - ult_n >= CADA or (domingo and n_cerrados > ult_n)


def main(ahora=None, forzar=False):
    ahora = ahora or datetime.now(MADRID)
    reg = leer(REGISTRO, {}) or {}
    est = leer(ESTADO, {}) or {}
    a = analisis(reg)
    if not (forzar or toca(ahora, a["n"], est)):
        return None
    t = texto(a, ahora)
    INFORME.write_text(t + "\n", encoding="utf-8")
    est.update({"n": a["n"], "dia": ahora.strftime("%Y-%m-%d"), "hora": ahora.strftime("%Y-%m-%dT%H:%M")})
    ESTADO.write_text(json.dumps(est) + "\n", encoding="utf-8")
    # el aviso lo manda avisos.py (clave «calibracion-…», tipo Operaciones) al ver el informe nuevo
    print(t)
    return t


if __name__ == "__main__":
    main(forzar="--forzar" in sys.argv)
