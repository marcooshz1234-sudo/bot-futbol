# Estado de la orden del 16/12 (ORDEN COMPLETA Y DEFINITIVA)

Hecho el miércoles 16/12/2026 entre las 12:06 y las 12:45 (hora de Madrid). Repo `marcooshz1234-sudo/bot-futbol`, commits `02e8a94542` y `b39bb98ed2`. **No se ha publicado nada en el canal** mientras se hacían estos cambios.

---

## 1. Qué he cambiado exactamente

| Archivo | Nuevo o cambiado | Qué hace |
|---|---|---|
| `tabla_manana.py` | nuevo | Protocolo de la mañana: entre las 10:00 y las 10:25 manda **una sola** tabla al privado «Operaciones». Usa la de Claude (`datos/tabla_manana/AAAA-MM-DD.md`) si existe; si a las 10:15 no está, manda la del bot (`generar_bot`, con `selector_v2`). Formato exacto de la orden y frase final obligatoria (`CABECERA`, `FRASE_FINAL`, `valida`). |
| `proponer_escalera.py` | nuevo | Mete la escalera que propone Claude en la cola **en el momento**, con `requiere_ok: true` y `ok_auto: "10:30"`. Usa el mismo id que la del bot (`AAAA-MM-DD-escalera`), así que la cola manda y la del bot no sale. Apunta el escalón en `datos/escalera.json` como `manual` (el bot no lo toca). Rechaza cuotas fuera de @1,80-2,20 y no pisa una escalera anterior sin cerrar ni una ya publicada. |
| `publicar_telegram.py` | cambiado | `ok_automatico(p, ahora)`: un post con `requiere_ok` y `ok_auto` "HH:MM" sale solo a esa hora de su día si Marcos no lo ha aprobado ni cancelado. |
| `avisos.py` | cambiado | Mete la tabla de la mañana (clave `tabla-manana-DIA`, se manda una vez) y el informe de calibración (`calibracion-…`). Cada aviso va a su privado (`destinos.tipo_de`). Con el privado «Técnico» configurado, también llegan los fallos de Threads e Instagram (antes se tiraban). |
| `selector_v2.py` | nuevo, **NO activo** | Selector «como Claude»: casa del local y fuera del visitante por separado, lo que concede el rival en la misma línea, probabilidad 55 % propio + 45 % rival (cada lado encogido hacia el 65 % con pocos partidos), competición permitida y cuota de bet365 del feed. Tres mercados nuevos. `vista_previa(dia)`, `desbloqueos(dia)` y `escalera_propuesta(dia)` solo informan. Nadie lo llama para publicar (lo comprueba un test). |
| `registro_picks.py` | nuevo | Registro de **todos** los picks de Telegram desde el 11/12, publicados o no, en `datos/registro_telegram.json`. Se rehace cada hora desde cola, auto, enviados, control y borrados, con el resultado real del partido. |
| `calibracion.py` | nuevo | Bucle de aprendizaje: cada 40 picks cerrados nuevos o el domingo, analiza y escribe `datos/calibracion_informe.md`; `avisos.py` lo manda a «Operaciones» con propuestas concretas. No cambia nada solo. |
| `destinos.py` | nuevo | Separación de avisos (Operaciones / Técnico). `/operaciones` o `/tecnico` escrito por Marcos en un grupo guarda ese grupo en `control.json` → `chats`. Nunca deja mandar un aviso al canal. |
| `asistente.py` | cambiado | `enviar(..., tipo=)` y `destino(tipo)`. Lo que espera OK (verdes y posts en espera) y los «📝 Sale a las…» van a Operaciones; «el bucle no da señales» y «no ha salido a su hora» van a Técnico. Atiende `/operaciones` y `/tecnico` en grupos. Las respuestas a lo que escribe Marcos siguen en su chat. |
| `vigilante.py`, `comprobar_redes.py`, `aprender.py`, `avisos_claves.py`, `moderar.py`, `threads_crecer.py` | cambiados | A «Técnico» (vía `destinos.enviar`). |
| `noticias.py`, `revisor.py`, `a_una_pata.py`, `alineaciones_posts.py` | cambiados | A «Operaciones». |
| `.github/workflows/telegram.yml` | cambiado | Nuevo paso `registro_picks` (cada 3 min en el bucle, aunque el script solo trabaja una vez por hora) y se guardan `datos/registro_telegram.json`, `registro_picks_estado.json`, `calibracion_estado.json`, `calibracion_informe.md` y `datos/tabla_manana/`. |
| Tarea programada «Tabla de la mañana Combilocas» | nueva | Todos los días a las **09:33 (Madrid)** Claude analiza el día (StatsHub + bet365), escribe `datos/tabla_manana/DIA.md`, propone la escalera con `proponer_escalera.py` y hace push. Corre en la nube, con aprobación automática, y avisa al móvil al acabar. Primera ejecución: jueves 17/12 a las 09:33. |
| `REGLAS.md` (+ copia en el proyecto) | cambiado | Filas nuevas: protocolo de la mañana, avisos separados, registro y calibración. |
| `informes/bitacora/2026-12.md` | cambiado | Una línea con todo lo de arriba. |

## 2. Qué queda pendiente y por qué

1. **Activar `selector_v2`.** La orden pide enseñarte antes qué picks sacaría (sección 6). Cuando digas «sí», el bot lo usará para sus picks y su escalera en vez de `picks_datos`.
2. **Crear los dos grupos de Telegram** («Combilocas Operaciones» y «Combilocas Técnico»), meter al bot y escribir `/operaciones` y `/tecnico` en cada uno. Lo tienes que hacer tú: no hay que tocar ninguna clave. Mientras no estén, todo llega a tu chat con el bot con la etiqueta 🟢 OPERACIONES · o 🔧 TÉCNICO ·.
3. **Listón de la escalera a @1,80-2,20.** Con el 75 % no sale casi nunca: a esas cuotas bet365 da entre el 45 % y el 55 %, y hace falta que los datos digan 20 puntos más. Propongo para la escalera un listón propio de **62 % y 8 puntos de ventaja** (ejemplos en la sección 6). No lo he activado: lo decides tú.
4. **Mercados nuevos prohibidos hoy.** «Gana y marcan los dos» y «más de X y marcan los dos» chocan con la regla de mercados (llevan «Both Teams» en el nombre). Salen en la vista previa como «necesita tu OK».
5. **Líneas de bet365 que faltan en el feed** (p. ej. «Fiorentina más de 2 córners»): el bot no las ve. Quedan marcadas `cuota_correcta: null` en el registro. Está en la segunda orden, punto 4.
6. **Datos y costes (punto 5).** No he cambiado de proveedor. Todo lo nuevo lee solo lo que ya se descarga (`datos/proximos`, el histórico de API-Football) y no hace llamadas nuevas a la API.

## 3. Cómo comprobar que el protocolo de la mañana está activo

- **Tarea programada:** en claude.ai → tareas programadas, «Tabla de la mañana Combilocas», 09:33 Europe/Madrid, activa.
- **Mañana entre las 10:00 y las 10:25** te llega una sola tabla al privado (con 🟢 OPERACIONES · delante mientras no haya grupo). Si es la del bot, lo pone en el título («la del bot: Claude no ha dejado la suya»).
- **Archivo de Claude:** `datos/tabla_manana/2026-12-17.md` en el repo a partir de las ~09:40.
- **Escalera en espera:** `publicaciones/cola.json` tiene `2026-12-17-escalera` con `"requiere_ok": true` y `"ok_auto": "10:30"` (si Claude encontró una que pase). Te llega con los botones ✅ Publicar / ❌ No sale. Si no contestas, sale a las 10:30.
- **Ver la tabla del bot de cualquier día:** `python3 tabla_manana.py 2026-12-19`.
- **Tests:** `python3 -m unittest tests.test_orden_16dic` (clases `TablaManana`, `OkAutomatico`, `ProponerEscalera`).

## 4. Cómo comprobar que el registro de aprendizaje guarda los campos nuevos

- `python3 -c "import json; r=json.load(open('datos/registro_telegram.json')); print(len(r)); print(list(r.values())[-1])"`
- Cada entrada tiene los campos de la orden: `id, fecha, partido, mercado, cuota, prob_estimada, fuente_stats, publicado, resultado (verde/rojo/anulado/pendiente), cuota_correcta, borrado, notas`. Además: `opcion, sel, mensaje_id, cancelado, motivo_no_publicado, origen, competicion, liga_id, familia, cuota_bet365, actualizado`.
- Estado de hoy: **67 picks desde el 11/12** (27 verdes, 7 rojos, 33 pendientes; 30 publicados y 37 no publicados). Las escaleras de hoy salen con `borrado: true` las dos que borraste.
- **Calibración:** `python3 calibracion.py --forzar` muestra el análisis y las propuestas. Con los 34 cerrados de hoy:
  - 75-80 % estimado → 90 % real;
  - 85 %+ → 50 % (solo 2 picks);
  - copias de tipsters 2 de 4;
  - los que el filtro no dejó salir 4 de 7 (57 %) frente a 23 de 27 publicados (85 %).
  Sola salta cuando haya 40 cerrados o el domingo.
- **Hallazgo:** `sistema_picks.apuntar` existía pero no lo llamaba nadie, así que `datos/calibracion_tg.json` tenía 1 solo pick y la calibración del 11/12 nunca funcionó. Lo sustituye este registro, que no depende de que nadie apunte nada.
- Tests: clases `RegistroPicks` y `Calibracion`.

## 5. Cómo comprobar que las notificaciones están separadas

- **Grupos:** escribe `/operaciones` en el grupo de Operaciones. El bot contesta «✅ Aquí llegarán los avisos de OPERACIONES…» y apunta el grupo en `publicaciones/control.json` → `"chats"`. Lo mismo con `/tecnico`.
- **A dónde va cada aviso:**

| Aviso | Destino |
|---|---|
| Tabla de la mañana, posts con requiere_ok (✅ Publicar), «📝 Sale a las…», sin escalera, tiro dudoso, INFO TOP, combis de la semana, noticias que tocan posts, revisor, alineaciones, a una pata, calibración | Operaciones |
| Fallo publicando (Telegram, Threads, Instagram), API-Football (plan, caducidad), claves de Meta, bucle sin señales, post que no salió a su hora, vigilante, spam quitado, Threads crecer, lecciones | Técnico |
| Picks, escalera, verdes, resumen | Canal (como siempre; no pasa por `destinos`) |

- **Garantía:** `destinos.enviar` se niega a mandar al canal. Lo prueba `Destinos.test_nunca_al_canal`.
- La regla de clasificación está en `destinos.TECNICAS` (por la clave del aviso) y `destinos.TEXTO_TECNICO` (por cómo empieza el texto).

## 6. Lógica de selección: el bot frente a Claude

| | Bot actual (`picks_datos` + `sistema_picks`) | Claude | Selector nuevo (`selector_v2`, sin activar) |
|---|---|---|---|
| Forma | Últimos 10 mezclando casa y fuera | Casa del local / fuera del visitante | **Casa/fuera separados** |
| Rival | Sí, pero sus últimos 10 mezclados | Lo que concede en la misma línea | **Lo que concede, en su campo** |
| Probabilidad | El peor de los dos lados (min), encogido | ~55-60 % propio + 40-45 % rival | **55 % + 45 %**, cada lado encogido |
| Cuota | Feed de bet365 | bet365 real (Chrome/StatsHub) | Feed de bet365 |
| Competición | Las permitidas del día (dejó pasar la Copa de Portugal) | Solo grandes | **5 grandes, Europa y sus copas (+ Segunda los días que toca)** |
| Listón | 75 %, 5 de ventaja; jugador 85 % | Igual | **Igual** (no baja) |

**Vista previa (lo que sacaría el selector nuevo):**

Hoy 16/12 (Copa, día flojo):
```
SELECTOR NUEVO (casa/fuera + rival + bet365) · 2026-12-16
Candidatos que pasan el listón: 1 (selector actual: 5)

| # | Pick | Partido · hora | Cuota bet365 | Datos | % | Tipo | ¿Sale? |
|---|---|---|---|---|---|---|---|
| 1 | Gol en la 1.ª parte de Crystal Palace–Sunderland | Crystal Palace–Sunderland · 20:30 | @1,40 | Crystal Palace en casa 8/10 · Sunderland fuera 8/10 | 78% | goles | SÍ |

Escalera (@1,80-2,20): ninguna pasa el listón
Escalera con listón propio PROPUESTO (62 % y 8 puntos de ventaja, no activo): Ambos marcan en Crystal Palace–Sunderland @1,80 (65%; Crystal Palace en casa 7/10 · Sunderland fuera 6/10)

Si quitaras alguna prohibición, pasarían el listón además: Total - Home Under (1)

```

Sábado 19/12:
```
SELECTOR NUEVO (casa/fuera + rival + bet365) · 2026-12-19
Candidatos que pasan el listón: 5 (selector actual: 1)

| # | Pick | Partido · hora | Cuota bet365 | Datos | % | Tipo | ¿Sale? |
|---|---|---|---|---|---|---|---|
| 1 | Real Sociedad marca | Barcelona–Real Sociedad · 21:00 | @1,57 | Real Sociedad fuera 10/10 · Barcelona en casa 8/10 | 87% | goles | SÍ |
| 2 | Espanyol marca | Valencia–Espanyol · 16:15 | @1,44 | Espanyol fuera 9/9 · Valencia en casa 6/8 | 84% | goles | SÍ |
| 3 | Ambos marcan en Barcelona–Real Sociedad | Barcelona–Real Sociedad · 21:00 | @1,62 | Barcelona en casa 8/10 · Real Sociedad fuera 9/10 | 81% | goles | no (cupo) |
| 4 | Ambos marcan en FSV Mainz 05–1. FC Köln | FSV Mainz 05–1. FC Köln · 15:30 | @1,50 | FSV Mainz 05 en casa 6/7 · 1. FC Köln fuera 6/8 | 78% | goles | no (cupo) |
| 5 | Sevilla saca más córners que el Racing Santander | Sevilla–Racing Santander · 14:00 | @1,40 | Sevilla en casa 6/8 · Racing Santander fuera 7/8 | 78% | corners · NUEVO | SÍ |

Escalera (@1,80-2,20): ninguna pasa el listón
Escalera con listón propio PROPUESTO (62 % y 8 puntos de ventaja, no activo): Más de 9,5 córners en RB Leipzig–Borussia Dortmund @1,85 (68%; RB Leipzig en casa 6/9 · Borussia Dortmund fuera 7/10); Osasuna gana una parte @1,91 (62%; Osasuna en casa 5/8 · Villarreal fuera 6/10); Borussia Dortmund saca 5 o más córners @1,83 (63%; Borussia Dortmund fuera 6/10 · RB Leipzig en casa 6/9)

Si quitaras alguna prohibición, pasarían el listón además: Goals Over/Under Under (4), Total Goals/Both Teams To Score o/yes (1), Home Corners Over/Under Under (1), Goals Over/Under First Half Under (1), Total - Home Under (1)

```

Domingo 20/12:
```
SELECTOR NUEVO (casa/fuera + rival + bet365) · 2026-12-20
Candidatos que pasan el listón: 6 (selector actual: 4)

| # | Pick | Partido · hora | Cuota bet365 | Datos | % | Tipo | ¿Sale? |
|---|---|---|---|---|---|---|---|
| 1 | Más de 1,5 goles en Genoa–Udinese | Genoa–Udinese · 18:00 | @1,40 | Genoa en casa 8/10 · Udinese fuera 6/7 | 79% | goles | SÍ |
| 2 | Cagliari marca | Torino–Cagliari · 15:00 | @1,40 | Cagliari fuera 6/8 · Torino en casa 8/9 | 78% | goles | SÍ |
| 3 | Atalanta o empate | Atalanta–Napoli · 20:45 | @1,67 | Atalanta en casa 8/10 · Napoli fuera 8/10 | 78% | resultado | SÍ |
| 4 | Ambos marcan en Deportivo La Coruna–Real Madrid | Deportivo La Coruna–Real Madrid · 21:00 | @1,67 | Deportivo La Coruna en casa 7/8 · Real Madrid fuera 7/10 | 77% | goles | no (cupo) |
| 5 | Deportivo La Coruna marca | Deportivo La Coruna–Real Madrid · 21:00 | @1,57 | Deportivo La Coruna en casa 7/8 · Real Madrid fuera 7/10 | 77% | goles | no (cupo) |
| 6 | Elche marca | Alaves–Elche · 18:30 | @1,50 | Elche fuera 8/10 · Alaves en casa 6/8 | 76% | goles | no (cupo) |

Escalera (@1,80-2,20): ninguna pasa el listón
Escalera con listón propio PROPUESTO (62 % y 8 puntos de ventaja, no activo): Ambos marcan en Genoa–Udinese @1,95 (65%; Genoa en casa 6/10 · Udinese fuera 5/7); Atalanta gana una parte @1,83 (65%; Atalanta en casa 7/10 · Napoli fuera 6/10); Ambos marcan en Alaves–Elche @1,80 (66%; Alaves en casa 5/8 · Elche fuera 7/10)

Si quitaras alguna prohibición, pasarían el listón además: Goals Over/Under Under (1)

```

El fin de semana el selector nuevo da **11 candidatos de equipo** frente a 5 del actual. A eso se suman los de jugador, que sigue sacando `picks_datos`: 8 de 10 de titular y alineación confirmada, como mucho 1 al día. Hoy, en cambio, da menos: quita la Copa de Portugal (Lourosa) y los equipos de Copa sin 6 partidos en su campo.

Tabla de la mañana que mandaría el bot el sábado 19/12:
```
☀️ TABLA DE LA MAÑANA · 2026-12-19 (la del bot: Claude no ha dejado la suya)

| # | Pick | Partido · Hora | Cuota bet365 | Datos clave | % estimado | Riesgo | Tipo |
|---|------|----------------|--------------|-------------|------------|--------|------|
| 1 | Real Sociedad marca | Barcelona–Real Sociedad · 21:00 | @1,57 | Real Sociedad fuera 10/10 · Barcelona en casa 8/10 | 87% | — | goles |
| 2 | Espanyol marca | Valencia–Espanyol · 16:15 | @1,44 | Espanyol fuera 9/9 · Valencia en casa 6/8 | 84% | — | goles |
| 3 | Ambos marcan en Barcelona–Real Sociedad | Barcelona–Real Sociedad · 21:00 | @1,62 | Barcelona en casa 8/10 · Real Sociedad fuera 9/10 | 81% | — | goles |
| 4 | Ambos marcan en FSV Mainz 05–1. FC Köln | FSV Mainz 05–1. FC Köln · 15:30 | @1,50 | FSV Mainz 05 en casa 6/7 · 1. FC Köln fuera 6/8 | 78% | — | goles |
| 5 | Sevilla saca más córners que el Racing Santander | Sevilla–Racing Santander · 14:00 | @1,40 | Sevilla en casa 6/8 · Racing Santander fuera 7/8 | 78% | — | córners |

🪜 Escalera (@1,80-2,20): ninguna pasa el listón hoy; Claude la propone a mano.
✅ Recomendados para el canal: #1, #2, #5

Dime cuáles subo y a qué hora. No subo nada hasta que me digas.

```

## 7. Mercados: los que mira el bot y la ampliación

Inventario sacado de las cuotas de bet365 de 133 partidos (16-20/12): cuántos partidos traen cada mercado, cuántas opciones caen en @1,40-1,90 y si el bot lo mide.

| Mercado (feed) | Partidos | Opciones @1,40-1,90 | ¿Lo mide el bot? |
|---|---|---|---|
| Goals Over/Under | 119 | 187 | Sí («menos de», prohibido) |
| Both Teams Score | 119 | 118 | Sí (solo «Sí») |
| Total - Home / Total - Away | 116 | 141 / 136 | Sí (solo «más de») |
| Goals Over/Under First Half | 118 | 136 | Sí (solo +0,5) |
| Corners Over Under | 97 | 171 | Sí |
| Home/Away Corners Over/Under | 90 | 113 / 108 | Sí (**una sola línea por equipo en el feed**) |
| Match Winner / Double Chance | 119 / 118 | 43 / 75 | Sí |
| To Win Either Half | 119 | 97 | Sí |
| Player Shots / On Target / Fouls | 84 / 65 / 3 | ~3.000 | Sí (8/10 de titular, 85 %, alineación) |
| Goals Over/Under - Second Half | 119 | 152 | No: prohibido (2.ª parte, 06/12) |
| Win Both Halves / To Score In Both Halves | 119 | 6 / 19 | No: prohibido (06/12) |
| Both Teams To Score - Second Half | 116 | 32 | No: prohibido |
| First Half Winner | 119 | 22 | No: prohibido (descanso) |
| **Corners 1x2** (más córners que el rival) | 90 | 46 | **Nuevo en selector_v2** |
| **Results/Both Teams Score** (gana y marcan los dos) | 119 | 6 | **Nuevo**, necesita tu OK (prohibido por «Both Teams») |
| **Total Goals/Both Teams To Score** (+X y marcan los dos) | 117 | 28 | **Nuevo**, necesita tu OK |
| Total Corners (1st Half) | 96 | 73 | No: prohibido (1.ª parte). El histórico tiene córners por parte (`corners_partes`): se podría medir |
| Anytime Goal Scorer / Score or Assist | 86 / 84 | 48 / 267 | No (a 85 % casi nunca pasa) |
| Cards (todos) | 3 | 13 | No: prohibido |
| Total Shots / Shots on goal / Saves / Offsides | 1-3 | pocas | No: casi nunca vienen |

Lo que **pasaría el listón si quitaras alguna prohibición** (selector_v2.desbloqueos):
- sábado 19/12: «menos de X goles» 4, «más de X y marcan los dos» 1, «local saca menos de X córners» 1, «menos de X goles en la 1.ª parte» 1, «local marca menos de X» 1;
- domingo 20/12: «menos de X goles» 1.

O sea, los «menos de» son lo que más volumen daría con calidad. Está prohibido desde el 11/12 y lo decides tú.

## 8. Tests añadidos o actualizados

- `tests/test_orden_16dic.py` (**20 tests**):
  - `Destinos` (4): clasificación, destino con y sin grupo, nunca al canal, etiqueta;
  - `OkAutomatico` (1): la escalera sale sola a las 10:30;
  - `TablaManana` (2): una sola tabla y en su hora, formato exacto;
  - `ProponerEscalera` (3): cola con OK y 10:30, cuota fuera de 1,80-2,20, no pisa la de ayer;
  - `RegistroPicks` (3): campos de la orden, no publicado/bot, resultado de un post;
  - `Calibracion` (2): propone subir si sobreestimamos, cada 40 o el domingo;
  - `SelectorV2` (5): casa/fuera, prob 55/45, más córners, cupos, que no está activo.
- `test_x_buffer` sigue pasando (el workflow mantiene `datos/x_buffer.json; do`).
- Suite completa: **OK (854 tests, 1 saltado)**, más `node tests/test_panel.cjs` OK.

## 9. Riesgos y puntos que debe revisar otra IA

1. **`ok_auto` publica sin OK a las 10:30.** Es lo que pide la orden, pero si Claude propone una escalera mala y Marcos no mira, sale. `proponer_escalera.py` solo acepta @1,80-2,20, y `comprobar_post.py` la revisa al publicar.
2. **Cambio de destino de los avisos.** Si `control.json` → `chats` tuviera un id equivocado, los avisos se irían allí. `destinos.enviar` impide el canal, pero no un grupo equivocado. Revisar tras el primer `/operaciones`.
3. **Los callbacks de los botones en un grupo:** el asistente solo atiende botones de Marcos (`from.id == duenio`), así que en un grupo funcionan igual. No se ha probado en vivo porque los grupos aún no existen.
4. **`registro_picks` reconstruye desde las colas.** Si un día se limpian `cola.json` o `auto.json`, lo ya registrado se conserva (se fusiona con lo anterior), pero lo que nunca llegó a registrarse se perdería. Corre cada hora.
5. **`datos/registro_picks.json` ya existía** (es de `valor.py`, otro formato). Por eso el registro nuevo es `datos/registro_telegram.json`. No mezclar.
6. **La tarea programada corre sin nadie delante.** Tiene prohibido publicar y meter picks (solo la escalera, con el script). Revisar su primera ejecución el 17/12.
7. **Feed y cuota real pueden diferir.** Hoy el feed daba el gol en la 1.ª parte del Palace a @1,40 y bet365 a @1,36. La tabla del bot usa el feed; la de Claude, la de bet365 real.
8. **`selector_v2` en días de Copa** descarta a los equipos pequeños sin 6 partidos en su campo en el histórico. Es correcto (sin datos no hay pick), pero hace que en Copa salga poco.
