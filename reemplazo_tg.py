"""06/12 (Marcos: «y si no sale, que salga otra cosa»): cuando un pick de Telegram no sale (jugador que no es
titular, sin alineación…), se busca otro en el momento y se mete en la cola para la siguiente vuelta.

- Solo picks que NO dependen de la alineación (nada de remates/faltas de jugador): equipo marca, gana, X o empate,
  goles del partido, líneas de equipo… con las mismas reglas del rescate (cuota 1,35-1,80, dato propio ≥ 6/10,
  nunca tarjetas, ni dos de goles/resultado del mismo partido, ligas conocidas).
- De un partido que empiece al menos dentro de 1 h.
- Como mucho 3 reemplazos al día.
"""

from datetime import datetime, timedelta

from bot import MADRID

MAX_DIA = 3


def es_de_jugador(p):
    return "Player" in p.get("mercado", "") and " - " in str(p.get("opcion", ""))


def buscar(dia, ahora, cola):
    import combis_dia as C
    ya = set()
    try:
        for s_, n_ in C.ya_publicadas(dia, red="telegram").items():
            if n_ and s_.split("|")[0].isdigit():
                a, m, o = s_.split("|", 2)
                ya.add((int(a), m, o))
    except Exception as e:
        print("reemplazo_tg (ya):", e)
    for p in cola:   # lo que ya está en cola para hoy (aunque no haya salido)
        if str(p.get("id", "")).startswith(dia):
            for s_ in p.get("sel") or []:
                a, m, o = s_.split("|", 2)
                if a.isdigit():
                    ya.add((int(a), m, o))
    orig = C.pool_rachas
    C.pool_rachas = lambda d: [q for q in orig(d) if not es_de_jugador(q)]
    try:
        hora = ahora.replace(second=0, microsecond=0)
        r = C._rescate([], hora, ya, [], [f"{a}|{m}|{o}" for a, m, o in ya], 1.35, 1.80, dia)
    finally:
        C.pool_rachas = orig
    if r and not es_de_jugador(r[0]):
        return r[0]
    return None


def reemplazar(caido, cola, ahora=None):
    """Mete en `cola` (en memoria) un pick que sustituye a `caido`. Devuelve el post o None."""
    ahora = ahora or datetime.now(MADRID)
    dia = ahora.strftime("%Y-%m-%d")
    hechos = [p for p in cola if str(p.get("id", "")).startswith(f"{dia}-pick-reemplazo")]
    if len(hechos) >= MAX_DIA:
        return None
    try:
        p = buscar(dia, ahora, cola)
    except Exception as e:
        print("reemplazo_tg:", e)
        return None
    if not p:
        print(f"reemplazo_tg: nada para sustituir a {caido.get('id')}")
        return None
    import plantillas as PL
    post = {"id": f"{dia}-pick-reemplazo-{len(hechos) + 1}",
            "fecha": (ahora + timedelta(minutes=2)).strftime("%Y-%m-%dT%H:%M"), "foto": None,
            "origen": "reemplazo", "directo": True,
            "sel": [f"{p['partido_id']}|{p['mercado']}|{p['opcion']}"], "cuotas": [p["cuota"]],
            "texto": PL.texto_seguro(p, dia),
            "nota": f"06/12 (Marcos: «si no sale, que salga otra cosa»): en lugar de {caido.get('id')}"}
    cola.append(post)
    print(f"reemplazo_tg: {post['id']} ({p.get('texto')}) en lugar de {caido.get('id')}")
    return post
