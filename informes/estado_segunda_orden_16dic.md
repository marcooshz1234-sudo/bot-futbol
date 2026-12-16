# Estado de la SEGUNDA ORDEN del 16/12 (fortalecimiento del sistema)

Hecho el miércoles 16/12/2026 entre las 12:45 y las 13:20 (hora de Madrid), después de entregar `estado_orden_16dic.md`. Commit `d315e48613`. **No se ha publicado nada en el canal.**

---

## 1. Qué he cambiado exactamente

| Archivo | Nuevo o cambiado | Cambio |
|---|---|---|
| `filtros.py` | **nuevo** | Las comprobaciones centrales, iguales para bot, Claude y tipsters: `ya_existe_publicado(partido_id, mercado, dia, publicados, opcion=…)`, `escalera_duplicada`, `mismo_partido`, `manual_reciente`, `manual_tapa`, `calidad`, `revisar`, y `familia_partido` (goles y resultado juntos, córners, jugador-tiros, jugador-faltas, jugador-goles, tarjetas). |
| `publicar_telegram.py` | cambiado | Antes de mandar **cualquier** pick o escalera a Telegram llama a `filtros.revisar`. Resultados posibles: «no» (caduca con el motivo apuntado en el post: queda constancia), «espera» (vuelve a mirar en la siguiente vuelta), «requiere_ok» (le pone `requiere_ok` y el aviso; te llega a Operaciones con ✅ Publicar) u «ok». Lo aprobado por ti (botón o `ok_auto`) cuenta como `ok_marcos`. |
| `sistema_picks.py` | cambiado | `limites(dia)`: en día grande, hasta **7 picks y 3 del mismo tipo** (`LIMITES_DIA_GRANDE`); el resto de días, 5 y 2. `plan_dia` lo usa. El listón (`LISTON` 0,75, `LISTON_DURO` 0,78, `LISTON_JUGADOR` 0,85) no se toca. |
| `grandes_ligas.py` | cambiado | `dia_grande(dia)` (jornada europea con 4+ partidos o 8+ de las 5 grandes) y `dia_flojo(dia)` (sin Europa y con menos de 8 de las 5 grandes). |
| `selector_v2.py` | cambiado (sigue **sin activar**) | `LISTON_MERCADO`: listón propio por mercado. `sin_cuota_en_feed(dia)`: líneas de córners fuertes por datos que el feed no trae, para mirarlas en bet365. Los cupos de `plan()` usan `limites(dia)` y Segunda entra solo en día flojo. |
| `registro_picks.py` | cambiado | `linea_feed(sel)`: si el partido está en el feed pero esa línea no, `cuota_correcta: false`, nota en `notas` y campo `linea_sin_feed` (qué falta y qué trae el feed). |
| `calibracion.py` | cambiado | Nuevo bloque «Cuota de bet365 en el feed»: acierto de los picks con la línea en el feed frente a los que no la tenían. |
| `lineas_feed.py` | **nuevo** | Informe de qué líneas trae el feed por mercado (sección 4). |
| `destinos.py`, `alineaciones_posts.py` | cambiados | `dm(texto, tipo=None)`. Los avisos técnicos de publicar («no se pudo hacer su foto», «sin mercado reconocido», «no consigue guardar») van a «Técnico»; los de decisión, a «Operaciones». |
| `REGLAS.md`, `CLAUDE.md`, bitácora, proyecto | cambiados | Normas nuevas: anti-duplicados y mismo partido, mismas reglas para todos (`ok_marcos`), cantidad flexible y día flojo. |

## 2. Qué queda pendiente

1. **Activar `selector_v2`** (con listón por mercado y más variedad). Está listo pero, como pide la orden, antes tienes que ver la vista previa (sección 4) y decir que sí.
2. **«Menos de» y otros prohibidos.** Son los que más volumen añadirían con calidad (sección 4), pero los prohibiste el 11/12. Lo decides tú.
3. **Relleno del mínimo diario («menor»).** `filtros.revisar` lo deja pasar porque lo decidiste el 11/12 (mínimo 4, con Stake 2/10). La orden dice «listón estricto»: si quieres quitar el relleno, es una línea en `filtros.revisar`.
4. **Grupos Operaciones y Técnico:** sigue pendiente que los crees y escribas `/operaciones` y `/tecnico` (de la primera orden).
5. **Líneas que no trae el feed:** ya se detectan y se apuntan. Para tener su cuota real hace falta mirarla en bet365 (Claude con Chrome, o tú). No hay fuente gratis que la dé.

## 3. Cómo comprobar el freno anti-duplicados

- **Código:** `filtros.ya_existe_publicado(partido_id, mercado, dia, publicados, opcion=…)` devuelve el motivo o `None`. `publicados` = lo de hoy en Telegram con `mensaje_id`, sin lo borrado. Se aplica a todos los orígenes porque `publicar_telegram` llama a `filtros.revisar` para todo `es_pick(p)`: picks del bot, de Claude, copias de tipster y escaleras.
- **Escalera repetida:** `-escalera`, `-escalera-r`, `-escalera-r2`… comparten día. Si una ya salió y no está en `borrados.json`, la siguiente no sale («ya salió la escalera de hoy (…); una -r solo sale si la anterior está borrada»).
- **Constancia:** el post queda con `"caducada": "<motivo>"` en la cola o en `enviados.json`, y el registro (`datos/registro_telegram.json`) lo guarda como `motivo_no_publicado`.
- **Pruebas:**
  - `python3 -m unittest tests.test_segunda_orden_16dic` (clases `AntiDuplicados`, `EscaleraYPick`, `Timing`, `MismasReglasCalidad`).
  - En seco con la cola de hoy (sin publicar nada): el pick de McTominay da `ok` (escalera de córners + remates del mismo partido, familias distintas) y la copia «Gana el Napoli» da `requiere_ok` (no pasa el filtro de calidad).
  - Así habría ido esta mañana: la escalera del Palace (892) habría salido porque la de Lourosa (890) ya estaba borrada. Una segunda escalera sin borrar la primera, no.

## 4. Cómo comprobar la ampliación de mercados

**Inventario (mercados que mira el bot y que ignora):** está en `estado_orden_16dic.md`, sección 7. Resumen:
- **Sí mira:** goles (más de, equipo marca, ambos marcan sí), gol en la 1.ª parte, córners (total y de equipo), ganador, doble oportunidad, gana una parte y jugador (remates, a puerta, faltas).
- **Nuevos (selector_v2):** más córners que el rival; gana y marcan los dos; más de X y marcan los dos (los dos últimos necesitan tu OK porque llevan «Both Teams» en el nombre).
- **Ignorados por norma tuya:** 2.ª parte, las dos partes, descanso, «menos de», ambos marcan NO, tarjetas, paradas.
- **Ignorados porque el feed casi no los trae:** tiros de equipo, fueras de juego, faltas de jugador (9 de 155 partidos).

**Listón por mercado** (`selector_v2.LISTON_MERCADO`; manda el más alto entre este y el general):

| Mercado | Listón |
|---|---|
| Equipo marca / más de X goles / córners de equipo | 75 % |
| Córners totales | 76 % |
| Ambos marcan, gol en la 1.ª parte | 77 % |
| Ganador, doble oportunidad, gana una parte, más córners que el rival | 78 % (resultado va 3 de 6 en el canal) |
| Más de 2,5 goles | 78 % y 8 puntos (sistema_picks, «duro») |
| Gana y marcan los dos / más de X y marcan los dos | 80 % |
| Jugador | 85 % |

**Vista previa de un día de ejemplo** (sábado 19/12, con listón por mercado, cupos de día grande y líneas sin feed): `python3 selector_v2.py 2026-12-19`
```
SELECTOR NUEVO (casa/fuera + rival + bet365) · 2026-12-19
Candidatos que pasan el listón: 4 (selector actual: 1)

| # | Pick | Partido · hora | Cuota bet365 | Datos | % | Tipo | ¿Sale? |
|---|---|---|---|---|---|---|---|
| 1 | Real Sociedad marca | Barcelona–Real Sociedad · 21:00 | @1,57 | Real Sociedad fuera 10/10 · Barcelona en casa 8/10 | 87% | goles | SÍ |
| 2 | Espanyol marca | Valencia–Espanyol · 16:15 | @1,44 | Espanyol fuera 9/9 · Valencia en casa 6/8 | 84% | goles | SÍ |
| 3 | Ambos marcan en Barcelona–Real Sociedad | Barcelona–Real Sociedad · 21:00 | @1,62 | Barcelona en casa 8/10 · Real Sociedad fuera 9/10 | 81% | goles | no (cupo) |
| 4 | Ambos marcan en FSV Mainz 05–1. FC Köln | FSV Mainz 05–1. FC Köln · 15:30 | @1,50 | FSV Mainz 05 en casa 6/7 · 1. FC Köln fuera 6/8 | 78% | goles | SÍ |

Escalera (@1,80-2,20): ninguna pasa el listón

Líneas fuertes que el feed de bet365 NO trae (mirar la cuota en bet365 a mano):
  • Más de 6,5 córners en Barcelona–Real Sociedad (Barcelona–Real Sociedad): 78% · Barcelona en casa 8/10 · Real Sociedad fuera 8/10 · cuota justa ~@1,29
  • Sevilla saca 4 o más córners (Sevilla–Racing Santander): 78% · Sevilla en casa 6/8 · Racing Santander fuera 7/8 · cuota justa ~@1,29
  • Más de 7,5 córners en Sassuolo–Parma (Sassuolo–Parma): 78% · Sassuolo en casa 7/9 · Parma fuera 6/7 · cuota justa ~@1,28
  • Más de 6,5 córners en Osasuna–Villarreal (Osasuna–Villarreal): 78% · Osasuna en casa 6/8 · Villarreal fuera 8/9 · cuota justa ~@1,28
  • Villarreal saca 2 o más córners (Osasuna–Villarreal): 79% · Osasuna en casa 7/8 · Villarreal fuera 7/9 · cuota justa ~@1,27
  • FC Augsburg saca 4 o más córners (FC Augsburg–SC Paderborn 07): 80% · FC Augsburg en casa 5/7 · SC Paderborn 07 fuera 7/7 · cuota justa ~@1,25
  • Más de 7,5 córners en Bournemouth–Coventry (Bournemouth–Coventry): 80% · Bournemouth en casa 9/10 · Coventry fuera 6/8 · cuota justa ~@1,25
  • Más de 8,5 córners en Liverpool–Tottenham (Liverpool–Tottenham): 80% · Liverpool en casa 9/10 · Tottenham fuera 6/8 · cuota justa ~@1,25
Escalera con listón propio PROPUESTO (62 % y 8 puntos de ventaja, no activo): Más de 9,5 córners en RB Leipzig–Borussia Dortmund @1,85 (68%; RB Leipzig en casa 6/9 · Borussia Dortmund fuera 7/10); Osasuna gana una parte @1,91 (62%; Osasuna en casa 5/8 · Villarreal fuera 6/10); Borussia Dortmund saca 5 o más córners @1,83 (63%; Borussia Dortmund fuera 6/10 · RB Leipzig en casa 6/9)

Si quitaras alguna prohibición, pasarían el listón además: Goals Over/Under Under (4), Total Goals/Both Teams To Score o/yes (1), Home Corners Over/Under Under (1), Goals Over/Under First Half Under (1), Total - Home Under (1)

```
Lo que más ampliaría con calidad sería quitar la prohibición de los «menos de» (4 «menos de X goles» pasan el listón ese día). Las líneas fuertes que el feed no trae salen aparte, con su cuota justa, para mirarlas en bet365.

## 5. Estado de los filtros de cantidad y variedad

| | Antes | Ahora |
|---|---|---|
| Listón de calidad | 75 % / 5 puntos; 78 %/8 duro; jugador 85 % | **Igual** (y en selector_v2, además, el listón por mercado) |
| Picks al día | 5 siempre | **7 en día grande**, 5 el resto (`sistema_picks.limites`) |
| Del mismo tipo | 2 siempre | **3 en día grande**, 2 el resto |
| De jugador | 1 al día | 1 al día (sin cambio: va 4 de 6) |
| Por partido | 2 y nunca goles+resultado | 2 y nunca dos de la misma familia (`filtros.mismo_partido`) |
| Mínimo diario | 4 con relleno «menor» (Stake 2/10) | Igual (pendiente de que decidas, sección 2.3) |

Días grandes y flojos con el calendario actual: 16/12 flojo, 17/12 grande (Europa), 19/12 y 20/12 grandes, 21/12 flojo.

## 6. Cómo queda la regla de escalera + pick del mismo partido

- **Regla:** escalera y pick (o dos picks) del mismo partido **solo si son de familias distintas**: córners + remates de jugador, sí; córners + córners, no; «marca» + «gana», no (goles y resultado son la misma familia). Y como mucho 2 cosas del mismo partido al día.
- **Dónde está:** `filtros.mismo_partido` (que usa `ya_existe_publicado` y `familia_partido`), llamado desde `filtros.revisar` en `publicar_telegram` para cualquier origen. La vieja `choque_partido` sigue detrás como segunda red (misma lógica).
- **Hoy:** la escalera de córners de la Fiorentina + McTominay 3+ remates del mismo partido → **permitido**.
- **Test:** `EscaleraYPick.test_familias_distintas_si_iguales_no`.

## 7. Tests añadidos o actualizados

- **Nuevo** `tests/test_segunda_orden_16dic.py` (**14 tests**):
  - `AntiDuplicados` (3): misma familia/selección/otro partido/otro día; la `-escalera-r` hereda el bloqueo; da igual el origen.
  - `EscaleraYPick` (1): córners + remates sí; córners + córners no; máximo 2.
  - `Timing` (2): el bot espera si Claude acaba de publicar; lo manual tapa al bot del mismo concepto (también la escalera).
  - `MismasReglasCalidad` (2): bot no / Claude y tipster requiere_ok / `ok_marcos`; escalera por su rango.
  - `Limites` (2): día grande 7 y 3 sin tocar el listón; día flojo/grande.
  - `ListonPorMercado` (1).
  - `LineaSinFeed` (2): la nota de la línea que falta; `cuota_correcta=false` en el registro.
  - `JugadorConAlineacion` (1): espera antes de 70 min y sin once; a 10 min sin once, no sale.
- **Actualizado** `tests/test_orden_16dic.py`: el registro usa `linea_feed`.
- Suite completa: **OK (868 tests, 1 saltado)**, más `node tests/test_panel.cjs` OK.

**Punto 7 (jugador solo con alineación confirmada):** ya se cumplía y ahora tiene test. `alineacion_tg.estado` espera desde 70 minutos antes del partido, sale solo si el jugador es titular y, sin once a 10 minutos del partido, no sale (`alineaciones_posts.sustituto` mete el siguiente candidato que no dependa del once). `titulares_confirmados: true` solo lo pone Claude cuando ha visto el once en UEFA o en prensa.

## 8. Riesgos que debe revisar otra IA

1. **`filtros.revisar` puede dejar en espera posts que antes salían.** Un pick de Claude que no pase el listón ahora espera tu OK. Si ya dijiste que sí, Claude tiene que ponerle `"ok_marcos": true` (está en CLAUDE.md). Si se le olvida, el post no se pierde: te llega con ✅ Publicar.
2. **`es_manual`** decide qué es «a mano»: viene de la cola con origen claude/analista/marcos, o su id lleva `-pick-claude`/`-escalera-r`. Los posts del bot en `auto.json` con origen «analista» cuentan como bot. Si alguien mete en la cola un post con origen «bot», se trata como del bot.
3. **La espera de 10 minutos** tras un post manual puede retrasar un pick del bot hasta la siguiente vuelta. Si su hora pasa de 45 minutos de retraso (`MAX_RETRASO`), caduca.
4. **Día grande con 7 picks:** solo si pasan el listón. En la vista previa del 19/12 pasan 4 de equipo más los de jugador. No se rellena hasta 7.
5. **`familia_partido` agrupa goles y resultado** (regla del 24/11). Con eso, «marca el Madrid» + «gana el Madrid» del mismo partido no salen juntos aunque la orden ponga como ejemplo solo córners + remates.
6. **Las líneas sin feed** se miden con el histórico de API-Football, que puede diferir de StatsHub: hoy la Fiorentina daba 8/10 fuera en StatsHub y menos en el histórico del bot.
