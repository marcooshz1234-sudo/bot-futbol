"""Lo que ha salido HOY en el canal de Telegram, con su estado: la ÚNICA fuente para contestar «¿cómo vamos?».

15/12 (Marcos: «siempre se te pasa una; cada vez que te pido el resumen del día se te olvida una… no puedo estar todos los
días corrigiendo el mismo fallo»). Claude contaba los picks a mano y se dejaba las copias de tipsters (el Málaga del 15/12).
Este script cuenta exactamente lo mismo que el resumen del bot (resumen_dia.posts_dia + en_telegram): todo lo que tiene
mensaje_id en Telegram ese día, sea del bot, de Claude o copia de un canal. Verdes, resúmenes y avisos no cuentan.

Uso:  python3 hoy_telegram.py [AAAA-MM-DD]
"""
import json
import sys
from datetime import datetime

import resumen_dia as R
from bot import MADRID, leer

NO_CUENTA = ("verde", "-balance-", "-resumen", "buenos-dias", "rojo-", "-pleno", "mensaje-canal", "escalera-por-",
             "semanal", "noche-europea")
ICONO = {"verde": "✅", "rojo": "❌", "anulada": "⏸️"}


def publicados(dia):
    """[(id, mensaje_id, hora, texto_corto)] de todo lo que salió en Telegram ese día (cola y bot)."""
    cola = leer(R.COLA, []) or []
    env = leer(R.RAIZ / "publicaciones" / "enviados.json", {}) or {}
    auto = {p["id"]: p for p in (leer(R.RAIZ / "publicaciones" / "auto.json", []) or [])}
    borr = set(leer(R.RAIZ / "publicaciones" / "borrados.json", []) or [])
    out = {}
    for p in cola:
        if p.get("mensaje_id") and p["id"][:10] == dia:
            out[p["id"]] = (p["mensaje_id"], str(p.get("enviado", ""))[11:16], p.get("texto") or "")
    for k, v in env.items():
        if v.get("mensaje_id") and k[:10] == dia and k not in out:
            out[k] = (v["mensaje_id"], str(v.get("enviado", ""))[11:16], (auto.get(k) or {}).get("texto") or "")
    return [(k, *v) for k, v in sorted(out.items(), key=lambda kv: kv[1][0])
            if k not in borr and not any(n in k for n in NO_CUENTA)]


def estado(dia):
    datos = leer(R.RAIZ / "docs" / "datos.json", {}) or {}
    est = {x["id"]: x for x in datos.get("publicados_hoy", [])}
    filas = []
    for pid, mid, hora, texto in publicados(dia):
        x = est.get(pid) or {}
        picks = x.get("picks") or []
        desc = " + ".join(q.get("texto", "") for q in picks) or next((l for l in texto.splitlines() if "@" in l), texto[:60])
        filas.append((pid, mid, hora, x.get("estado") or "sin datos", desc))
    return filas


def main():
    dia = sys.argv[1] if len(sys.argv) > 1 else datetime.now(MADRID).strftime("%Y-%m-%d")
    filas = estado(dia)
    v = sum(1 for f in filas if f[3] == "verde")
    r = sum(1 for f in filas if f[3] == "rojo")
    print(f"TELEGRAM {dia}: {len(filas)} picks · {v} verdes · {r} rojos · {len(filas) - v - r} sin cerrar")
    for pid, mid, hora, est, desc in filas:
        print(f"{ICONO.get(est, '⏳')} {hora} msg {mid} · {pid[11:]} · {desc}")
    # 15/12: las copias de tipsters que no pasan el filtro esperan el «✅ Publicar» de Marcos: Claude se las enseña
    cola = leer(R.COLA, []) or []
    ctl = leer(R.RAIZ / "publicaciones" / "control.json", {}) or {}
    esperan = [p for p in cola if p["id"][:10] == dia and p.get("origen") == "tipster" and p.get("requiere_ok")
               and not p.get("mensaje_id") and not p.get("caducada") and p["id"] not in ctl.get("cancelados", [])]
    if esperan:
        print(f"\nCOPIAS ESPERANDO TU OK ({len(esperan)}):")
        for p in esperan:
            l = next((x for x in (p.get("texto") or "").splitlines() if "@" in x), "")
            print(f"⏸️ {p['fecha'][11:16]} · {p['id'][11:]} · {l.strip()} · {p.get('aviso', '')[:80]}")


if __name__ == "__main__":
    main()
