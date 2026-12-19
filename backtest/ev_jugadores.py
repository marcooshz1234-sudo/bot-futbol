"""20/12. EV/ROI del modelo de jugador con las cuotas reales que se guardaron (datos/registro_aciertos.json: picks de
jugador del bot con su cuota de bet365 y su resultado). Solo los que jugaron más de 45' (el modelo es «si es titular»).
  python3 backtest/ev_jugadores.py → informes/backtest_ev_jugadores_20dic.json"""
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "backtest"))
import correr as C       # noqa: E402
import ev_cuotas as EVC  # noqa: E402
import jugadores as J    # noqa: E402


def main():
    J.correr()
    d = json.loads((RAIZ / "datos" / "registro_aciertos.json").read_text(encoding="utf-8"))
    L = list(d.values()) if isinstance(d, dict) else d
    filas = []
    for x in L:
        if not x.get("jugador_id") or x.get("acierto") not in (True, False, 0, 1) or not x.get("cuota"):
            continue
        p = J.PRED.get((x["partido_id"], x["jugador_id"], x.get("campo"), x.get("n")))
        if p is None:
            continue
        filas.append({"c": float(x["cuota"]), "y": int(bool(x["acierto"])), "p": p, "f": x.get("frecuencia"),
                      "campo": x.get("campo")})
    ys = [f["y"] for f in filas]
    out = {"n": len(filas), "acierto_real": round(sum(ys) / len(ys), 3),
           "brier": {"1/cuota": round(C.brier([1 / f["c"] for f in filas], ys), 4),
                     "modelo": round(C.brier([f["p"] for f in filas], ys), 4),
                     "frecuencia bot": round(C.brier([min(max(f["f"], .005), .995) for f in filas if f["f"] is not None],
                                                     [f["y"] for f in filas if f["f"] is not None]), 4)},
           "media": {"1/cuota": round(sum(1 / f["c"] for f in filas) / len(filas), 3),
                     "modelo": round(sum(f["p"] for f in filas) / len(filas), 3)},
           "estrategias": {
               "todos": EVC.roi([(f["c"], f["y"]) for f in filas]),
               "modelo EV > 0": EVC.roi([(f["c"], f["y"]) for f in filas if f["p"] * f["c"] > 1]),
               "modelo EV > +10 %": EVC.roi([(f["c"], f["y"]) for f in filas if f["p"] * f["c"] > 1.10]),
               "modelo EV ≤ 0": EVC.roi([(f["c"], f["y"]) for f in filas if f["p"] * f["c"] <= 1]),
           },
           "por_campo": {k: EVC.roi([(f["c"], f["y"]) for f in filas if f["campo"] == k and f["p"] * f["c"] > 1])
                         for k in ("tiros", "a_puerta", "faltas_c")}}
    (RAIZ / "informes" / "backtest_ev_jugadores_20dic.json").write_text(json.dumps(out, ensure_ascii=False, indent=1),
                                                                        encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
