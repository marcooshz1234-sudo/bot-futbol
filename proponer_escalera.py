"""16/12 (orden de Marcos, punto 1: «En el momento en que tengas la propuesta de escalera, la metes en la cola con
requiere_ok = true. Nunca la dejas solo como pregunta. Si a las 10:30 no he contestado, sale la tuya. El bot no
publica la suya automáticamente si hay una tuya pendiente»).

Uso (lo corre Claude, a mano o desde la tarea programada de la mañana):
    python3 proponer_escalera.py AAAA-MM-DD FID "Mercado" "Opción" CUOTA "Texto del pick" "Por qué (datos)" [HH:MM]

Qué hace:
  - Mete en publicaciones/cola.json el post «AAAA-MM-DD-escalera» (mismo id que la del bot: la cola manda, así la
    del bot no sale) con requiere_ok, ok_auto "10:30" (sale sola a esa hora si Marcos no dice nada) y la foto de marca.
  - Apunta el escalón en datos/escalera.json como «manual» (el bot no lo cambia).
  - Comprueba la cuota: de @1,80 a @2,20 (escalera.ESCALERA_CUOTA). Fuera de rango, no la mete.
No publica nada por sí mismo: lo publica publicar_telegram a su hora.
"""
import json
import sys
from datetime import datetime

from bot import DATOS, MADRID, RAIZ

COLA = RAIZ / "publicaciones" / "cola.json"
ESTADO = DATOS / "escalera.json"
OK_AUTO = None   # 16/12 tarde (Marcos: «la escalera no sale sola: ni la tuya de las 10:30 si no contesto»)


def _c(x):
    return f"{x:.2f}".replace(".", ",")


def _eur(x):
    return f"{x:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".") + "€"


BANDERAS = {39: "🏴󠁧󠁢󠁥󠁮󠁧󠁿", 45: "🏴󠁧󠁢󠁥󠁮󠁧󠁿", 48: "🏴󠁧󠁢󠁥󠁮󠁧󠁿", 140: "🇪🇸", 143: "🇪🇸", 141: "🇪🇸", 135: "🇮🇹", 137: "🇮🇹",
            78: "🇩🇪", 81: "🇩🇪", 61: "🇫🇷", 66: "🇫🇷", 2: "🏆", 3: "🏆", 848: "🏆"}


def bandera(liga):
    return BANDERAS.get(liga, "⚽")


def proponer(dia, fid, mercado, opcion, cuota, texto_pick, porque, hora_partido=None, ok_auto=OK_AUTO, ahora=None,
             pid=None, prob=None, forzar=False):
    """pid: otro id si el de hoy ya se usó (repuesta: -escalera-r3…). ok_auto=None: solo sale con el ✅ de Marcos."""
    import escalera as E
    cuota = float(cuota)
    if not (E.ESCALERA_CUOTA[0] <= cuota <= E.ESCALERA_CUOTA[1]):
        raise ValueError(f"cuota {cuota} fuera de la escalera ({E.ESCALERA_CUOTA[0]}-{E.ESCALERA_CUOTA[1]}); "
                         "para el plan B de 2 picks fáciles, usa proponer_plan_b()")
    if E.rechazada(dia) and not forzar:   # 16/12 tarde: «si rechazo una con ❌, no se prepara otra en su lugar»
        raise ValueError(f"Marcos rechazó (❌) la escalera del {dia}: no se prepara otra salvo que él la pida (forzar=True)")
    ok_auto = None   # nunca sale sola
    est = json.loads(ESTADO.read_text(encoding="utf-8"))
    act = est.get("actual") or {}
    if act and act.get("dia") and act["dia"] < dia and not act.get("resultado"):
        raise ValueError(f"la escalera del {act['dia']} aún no se ha cerrado: la de {dia} se propone cuando acabe")
    escalon = act.get("escalon") if act.get("dia") == dia else est.get("escalon", 1)
    stake = float(act.get("stake") if act.get("dia") == dia else est.get("stake", 20.0))
    ex = {}
    try:
        ex = json.loads((DATOS / "proximos" / f"{int(fid)}.json").read_text(encoding="utf-8")).get("partido") or {}
    except Exception:
        pass
    L = (ex.get("teams") or {}).get("home", {}).get("name", "")
    V = (ex.get("teams") or {}).get("away", {}).get("name", "")
    comp = (ex.get("league") or {}).get("name", "")
    comp = {"League Cup": "Copa de la Liga", "Coppa Italia": "Copa de Italia", "Copa del Rey": "Copa del Rey",
            "FA Cup": "FA Cup", "DFB Pokal": "Copa de Alemania", "Coupe de France": "Copa de Francia"}.get(comp, comp)
    liga = (ex.get("league") or {}).get("id")
    if not hora_partido and ex:
        hora_partido = datetime.fromisoformat(ex["fixture"]["date"].replace("Z", "+00:00")).astimezone(MADRID).strftime("%H:%M")
    try:
        from combis_dia import nombre_es
        Ln, Vn = nombre_es(L), nombre_es(V)
    except Exception:
        Ln, Vn = L, V
    texto = (f"🪜 Reto escalera · Día {escalon}/7\n\n"
             f"{bandera(liga)} {Ln} – {Vn} · {hora_partido or ''} ({comp})\n🍀 {texto_pick}\n\n"
             f"🔎 Por qué: {porque}\n\n📈 Cuota @{_c(cuota)}\n💶 {_eur(stake)} → {_eur(stake * cuota)}\n\n"
             "🔔 Activad las notificaciones 👀")
    pid = pid or f"{dia}-escalera"
    ahora = ahora or datetime.now(MADRID)
    fecha = f"{dia}T11:00" if ahora.strftime("%Y-%m-%d") < dia or ahora.strftime("%H:%M") < "11:00" else ahora.strftime("%Y-%m-%dT%H:%M")
    post = {"id": pid, "fecha": fecha, "texto": texto, "sel": [f"{fid}|{mercado}|{opcion}"],
            "cuotas": [cuota], "foto": None, "origen": "claude", "directo": True, "solo_en": ["telegram"],
            "sin_instagram": True, "requiere_ok": True,
            "aviso": (f"🪜 Escalera que propone Claude. Si no dices nada, sale sola a las {ok_auto}." if ok_auto
                      else "🪜 Escalera de hoy. Sale cuando le des a ✅ Publicar."),
            "nota": f"proponer_escalera.py {ahora:%d/%m %H:%M}"}
    if ok_auto:
        post["ok_auto"] = ok_auto
    if prob is not None:
        post["prob_estimada"] = prob
    cola = json.loads(COLA.read_text(encoding="utf-8"))
    lista = cola if isinstance(cola, list) else cola["posts"]
    previo = next((p for p in lista if p["id"] == pid), None)
    if previo and (previo.get("mensaje_id") or previo.get("enviado")):
        raise ValueError(f"{pid} ya salió (mensaje {previo.get('mensaje_id')}): no se pisa")
    lista[:] = [p for p in lista if p["id"] != pid] + [post]
    COLA.write_text(json.dumps(cola, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    est["actual"] = {"dia": dia, "escalon": escalon, "stake": stake, "cuota": cuota, "hora": fecha[11:16], "manual": True,
                     "picks": [{"partido_id": int(fid), "fecha": f"{dia}T{hora_partido or '21:00'}", "liga_id": liga,
                                "competicion": comp, "local": L, "visitante": V, "mercado": mercado, "opcion": opcion,
                                "cuota": cuota, "texto": texto_pick, "detalle": porque, "manual": True}],
                     "anterior": est.get("historial", [None])[-1] if est.get("historial") else None,
                     "nota": "propuesta de Claude (proponer_escalera.py), en espera de OK" + (f"; sale sola a las {ok_auto}" if ok_auto else "")}
    ESTADO.write_text(json.dumps(est, ensure_ascii=False, indent=1), encoding="utf-8")
    return post


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) < 7:
        print(__doc__)
        sys.exit(1)
    p = proponer(*a[:7], hora_partido=a[7] if len(a) > 7 else None)
    print(f"✅ En cola {p['id']} (requiere_ok: solo sale con el ✅ de Marcos)\n\n{p['texto']}")
