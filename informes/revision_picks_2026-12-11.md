# Cómo se eligieron los picks de Telegram del viernes 11/12/2026 (para revisión externa)

Este documento explica **todo el proceso**, los **datos** y las **reglas** que se usaron para llegar a los 5 posts de
Telegram de hoy (1 escalera y 4 picks). Lo ha escrito Claude, el asistente que analiza los partidos y mete los picks
en el canal. El objetivo es que otra IA lo revise y proponga una forma mejor de elegir los picks.

---

## 1. Contexto

- **Proyecto:** @combilocas, canal **gratis** de Telegram con pronósticos de fútbol, más Threads, Instagram y X.
  Telegram es «lo serio»: pocos picks, bien elegidos, con explicación. Threads e Instagram son volumen, para captar gente.
- **Casa de apuestas de referencia:** bet365. Todas las cuotas que se publican son las de bet365.
- **Lo que pide el dueño del canal:** picks muy seguros, revisados a fondo, con datos detrás. **No le vale** acertar
  3 o 4 de 5: quiere ir a pleno.
- **Rendimiento reciente de los picks de Telegram:**

| Día | Resultado |
|---|---|
| Lun 08/12 (Champions) | 0 de 5 |
| Mar 09/12 (Champions, revisado a mano) | 5 de 7 |
| Jue 10/12 (Europa League y Conference, revisado a mano) | 3 de 4 |
| Histórico de los picks del bot («pick seguro») | 28 de 51 en verde, rentabilidad −15 % (dato que imprime el propio bot) |

- Del análisis del 06/12 (71 picks sueltos del 20/11 al 05/12):

| Tipo de pick | Aciertos |
|---|---|
| «Equipo marca» | 10 de 11 |
| «Gana» | 8 de 12 |
| «X o empate» y goles | 5 de 5 |
| Líneas de equipo (córners, tiros) | 3 de 4 |
| **Remates de jugador** | **4 de 12** |
| **Faltas de jugador** | **4 de 10** |
| Goles en la 2.ª parte | 2 de 6 |
| Ambos marcan | 1 de 4 |

> ⚠️ Hoy hay **2 picks de faltas de jugador**, el tipo que peor ha ido históricamente en el canal. Es uno de los puntos
> que más conviene revisar.

---

## 2. Fuentes de datos

| Fuente | Qué da | Limitaciones |
|---|---|---|
| **StatsHub** (conector MCP) | Partidos del día; forma de cada equipo en los 10 últimos **separando casa y fuera** (goles, córners, tiros, xG, posesión); bajas y sanciones; estadísticas de jugadores partido a partido; buscadores de mercados de equipo y de jugador (% de veces que se cumple una línea en los 5/10/15 últimos); onces probables; árbitro; cuotas de varias casas | Las cuotas de **bet365 en StatsHub tenían 2 días** (se refrescaron el 09/12): no se usaron como cuota final. Las bajas de equipos de Segunda casi no las sigue. |
| **API-Football** (los datos del bot, `datos/proximos/<id>.json`) | Las **cuotas de bet365 actuales** de cada mercado (son las que se publican) y el calendario | No trae todos los mercados de bet365: **no hay «jugador recibe falta»**, y en el Udinese–Frosinone solo había la línea de 5.5 córners del Frosinone (no la de 4.5) |
| **Selector del bot** (`picks_datos.py`) | Propuestas automáticas a partir de los 10 últimos de cada equipo | Hoy propuso «Auxerre marca @1,40» y «Stassin 1+ falta @1,40»; los dos se descartaron al revisarlos |
| **Canales de otros tipsters** (copiados en `datos/tipsters_raw.json`) | Lo que suben otros canales, para contrastar | Hoy no se usó ninguno |

---

## 3. Reglas que se aplicaron (resumen de `REGLAS.md` que afecta a hoy)

1. **Escalones de competición en Telegram** (09/12 y 10/12): si hay Champions, Europa League o Conference, solo picks de
   esas. Si no, y hay partidos de las 5 grandes, solo picks de las 5 grandes. **Nuevo hoy (11/12):** los días sin Europa
   y con **menos de 8 partidos** de las 5 grandes (viernes, algún lunes) también entra la **Segunda española**.
2. **Cuota mínima de un pick suelto: 1,35.** Máximo por pick: 1,80. La **escalera** va a una sola cosa entre **1,60 y 2,10**.
3. **Mercados prohibidos en lo nuestro:** más de 2,5 goles (salvo pick suelto de Telegram muy probable), goles de la
   1.ª parte, ganador al descanso, tarjetas del partido, tiros totales del partido, «menos de X», «no», paradas…
   Al dueño **no le gustan los «menos de»**.
4. **Picks de jugador solo con la alineación confirmada:** el post espera y solo sale si el jugador es titular
   (`alineacion_tg.py`).
5. **Telegram: nada de combinadas** salvo que las pida el dueño.
6. **Como mucho 2 picks del mismo partido**, de tipos distintos, y nunca dos de goles o resultado.
7. **Escalera todos los días** (reto de 7 días: 20 € que se reinvierten si se acierta; al fallar, vuelve al día 1).
8. **Antes de un pick a mano** (09/12): forma en casa y fuera por separado, bajas, sancionados, once probable, qué se
   juega cada equipo, árbitro si hay tarjetas o faltas, cuotas y lo que suben otros canales.
9. **Partidos europeos** (10/12): ajustar por el nivel de la liga y por quién domina (hoy no se aplicó: no había Europa).
10. **El dueño revisa y da el OK** a todo lo que se mete a mano antes de que salga.

---

## 4. Proceso paso a paso de hoy

1. **Pausa:** el dueño pidió que no saliera nada hasta revisar. Se puso `pausa: true` (nada había salido aún en Telegram).
2. **Revisión de lo que tenía el bot:** «Auxerre marca @1,40» (10:30) y «Stassin 1+ falta @1,40» (18:00). El «Auxerre
   marca» no había salido por un fallo (un bloqueo heredado de otro pick); ya está arreglado.
3. **Partidos del día** (StatsHub): 4 de las 5 grandes (Hamburgo–Schalke, Udinese–Frosinone, Auxerre–Toulouse,
   Elche–Sevilla) y 1 de Segunda (Almería–Albacete).
4. **Buscador de mercados de equipo** (StatsHub) en los 4 partidos: líneas con un 70 % o más de aciertos en los 10
   últimos y cuota entre 1,30 y 2,20, mirando también lo que concede el rival.
5. **Forma en casa del local y fuera del visitante** (10 últimos) de los 4 partidos.
6. **Bajas** de los 4 partidos.
7. **Cuotas** de cada partido (StatsHub, varias casas) y después **las de bet365 en los datos del bot**, que son las que valen.
8. **Buscador de mercados de jugador** (StatsHub): jugadores con un 80 % o más en sus 10 últimos y cuota entre 1,40 y 2,30.
9. **Estadísticas partido a partido** de cada jugador candidato (15 últimos).
10. **Onces probables** y **árbitro** del Udinese–Frosinone.
11. **Almería–Albacete** (Segunda): forma casa y fuera, bajas, buscador y cuotas de bet365.
12. **Estimación de la probabilidad** de cada candidato (ver §7) frente a la que da la cuota, y descarte de lo que no tiene ventaja.
13. **Propuesta al dueño.** Su respuesta: «sí a todo menos los 2 tiros de Archer; los de jugador, solo con alineación».

---

## 5. Datos de cada partido

### 5.1 Auxerre – Toulouse (Ligue 1, 20:45)
- **1X2:** Auxerre ~3,00 · empate ~3,6 · Toulouse 1,85 (favorito el Toulouse). Doble oportunidad X2 @1,22 (bet365).
- **Auxerre en casa (10 últimos, todos de Ligue 1):** 5 victorias, 2 empates y 3 derrotas · 13 goles a favor y 10 en
  contra · **no marcó en 3** (incluidos sus **2 últimos en casa**: 0-2 con el Marsella y 0-1 con el Paris FC) · xG 1,23 ·
  47 % de posesión · **córners a favor 5,6 por partido** (por partido: 7, 1, 7, 8, 3, 7, 10, 4, 3, 6 → **4 o más en 7 de 10**).
- **Toulouse fuera (10 últimos):** 2 victorias, 4 empates y 4 derrotas · 16 goles a favor y 20 en contra · **marcó en 9 de
  10** · encajó en 9 de 10 · ambos marcan en 8 de 10 · **más de 2,5 goles en 9 de 10** · 42,7 % de posesión · **córners
  concedidos 6,3 por partido** (9, 4, 2, 4, 4, 7, 8, 6, 14, 5 → **4 o más en 9 de 10**) · **deja tirar 18,2 veces por partido**.
- **Bajas del Auxerre (7):** Dioussé, Okoh, **Danois** (centrocampista), Lamine Sy, **Faivre** (creador, lesionado),
  Sekou Fofana y Tuanzebe (sancionado). **Toulouse:** solo Nicolaisen.
- **Cuotas bet365 (bot):** Auxerre 4 o más córners **1,67** · Auxerre marca 1,40 · Toulouse marca 1,17 · más de 2,5 goles
  1,73 · ambos marcan 1,67 · Archer 2 o más tiros 1,36.
- **Candidatos:**
  - **Auxerre 4 o más córners @1,67 → ESCALERA.** Estimación ~75 % frente al 60 % que da la cuota. Es de equipo (no
    depende de alineación) y está en el rango de la escalera.
  - Archer 2 o más tiros @1,36: 9 de sus 11 partidos con el Auxerre, en casa 4 de 5. Estimado ~80 %. **El dueño lo quitó.**
  - Auxerre marca @1,40: **descartado** (no marcó en sus 2 últimos en casa y le faltan Faivre y Danois).
  - Más de 2,5 @1,73: Toulouse fuera 9 de 10, pero el Auxerre en casa 5 de 10 → ~62 %. Descartado (ya había 2 del partido).
  - Diomandé (Auxerre) 1+ falta: 14 de 15, pero bet365 no lo ofrece en los datos del bot.
  - McKenzie (Toulouse) recibe falta: 13 de 15, pero **«recibe falta» no tiene cuota en la API**, así que fuera.

### 5.2 Udinese – Frosinone (Serie A, 20:45)
- **1X2:** Udinese 3,05 · empate 3,66 · **Frosinone 2,25 (favorito)**. Frosinone o empate @1,36 (bet365).
- **Udinese en casa (10 últimos):** 3 victorias, 1 empate y 6 derrotas · 8 goles a favor (0,8 por partido) y 16 en contra
  · no marcó en 4 · córners concedidos 4,8 por partido (4 o más en 8 de 10; **5 o más solo en 4 de 10**).
- **Frosinone fuera (10 últimos):** 4 victorias, 3 empates y 3 derrotas · marcó en 8 de 10 · **córners a favor 7,2 por
  partido** (4 o más en 10 de 10; 5 o más en 8 de 10).
- **Bajas del Udinese:** Zanoli, **Gueye y Keinan Davis (sus dos delanteros)**, Piotrowski, Bertola; Ebosse es duda.
  **Frosinone:** Bîrligea y Kvernadze (delanteros).
- **Once probable (StatsHub):** Masini y Monterisi titulares; en el Udinese juegan Ekkelenkamp y Zaniolo arriba.
- **Árbitro:** Andrea Calzavara, 4,4 tarjetas por partido en general, pero **1,5 en sus 2 partidos de la Serie A** de esta
  temporada (deja jugar). StatsHub no da sus faltas por partido.
- **Cuotas bet365 (bot):** Masini 2 o más faltas **1,67** · Monterisi 2 o más faltas **1,40** · córners del Frosinone:
  solo la línea de 5.5 (@2,10) · Frosinone o empate 1,36 · más de 2,5 goles 1,50 · ambos marcan 1,44.
- **Masini (centrocampista del Frosinone), faltas en sus 15 últimos:** 3, 2, 2, 4, 2, 2, 1 (45 minutos), 3, 0, 3, 2 |
  con el Genoa: 2, 2, 3, 2 → **2 o más en 13 de 15; con el Frosinone esta temporada, 10 de 11**. 2,2 faltas por partido.
  → Estimado ~80 % frente al 60 % de la cuota.
- **Monterisi (central del Frosinone), faltas en sus 15 últimos:** 5, 1 (45'), 4, 5, 3, 2, 3, 2 (54'), 3, 1, 4 | Serie B:
  1, 2, 0, 1 → **2 o más en 8 de sus 10 últimos de la Serie A; fuera 3 de 3** (4, 5, 3). 2,5 por partido.
  → Estimado ~75 % frente al 71 % de la cuota.
- **Descartados:** Frosinone más de 4.5 córners (bet365 no ofrece esa línea; además el Udinese solo concede 5 o más en
  4 de 10) · Ghedjemis 3 o más tiros @1,44 (8 de 11, fuera 3 de 5: sin ventaja) · Bobček (sus datos son de la liga polaca).

### 5.3 Hamburgo – Schalke (Bundesliga, 20:30)
- **1X2:** Hamburgo 2,28 · empate 3,6 · Schalke 3,2. Hamburgo o empate 1,36.
- **Hamburgo en casa (10 últimos):** 4 victorias, 3 empates y 3 derrotas · 13 goles a favor y 16 en contra · marcó en 8 de
  10 · ambos marcan en 7 de 10 · **más de 2,5 en 5 de 10** · córners a favor 4,2.
- **Schalke fuera (10 últimos):** 2 victorias, 2 empates y 6 derrotas · 11 goles a favor y **25 en contra (2,5 por
  partido)** · marcó en 6 de 10 · encajó en 9 de 10 · **más de 2,5 en 8 de 10** (por partido: 9, 3, 2, 0, 3, 4, 3, 4, 3, 5
  goles). Perdió 8-1 en Paderborn.
- **Bajas del Hamburgo:** Nadir, Muheim, Remberg, Omari, **Poulsen (delantero)**. **Schalke:** Lasme, Ebimbe, Wöber.
- **Cuotas bet365 (bot):** más de 2,5 goles **1,80** · Hamburgo marca 1,22 · ambos marcan 1,62.
- **Candidato:** **más de 2,5 goles @1,80.** Estimado ~60 % frente al 56 % de la cuota. **Es el pick más flojo del día.**
  Se metió para llegar a los 4 que pidió el dueño.
- **Descartados:** Hamburgo marca (@1,20, por debajo del mínimo) · Adeline 2 o más faltas @1,50 (8 de 11: sin ventaja) ·
  Hamburgo 5 o más córners (4 de 10).

### 5.4 Elche – Sevilla (LaLiga, 21:00)
- **1X2:** Elche 4,00 · empate 3,50 · **Sevilla 1,92 (favorito)**. Sevilla o empate 1,25.
- **Elche en casa (10 últimos):** 2 victorias, 2 empates y 6 derrotas (lleva 7 sin ganar) · 11 goles a favor y 20 en contra
  · no marcó en 4 · córners a favor 6.
- **Sevilla fuera (10 últimos):** 5 victorias, 2 empates y 3 derrotas · 25 goles a favor y 16 en contra · marcó en 9 de 10
  · ambos marcan en 7 de 10 · córners a favor 3,8 (4 o más solo en 4 de 10).
- **Bajas del Elche:** Rubén Sánchez y **Buonanotte (sancionado, su creador)**; Boayar y Dituro (portero) son duda.
  **Sevilla:** Alfon González y Carmona.
- **Cuotas bet365 (bot):** Sevilla marca 1,18 · Elche marca 1,44 · ambos marcan 1,75 · Sevilla 4 o más córners 1,67.
- **Ningún pick.** Lo del Sevilla paga muy poco y el resto no tiene respaldo (Elche marca ~60 %, ambos marcan ~50 %,
  córners del Sevilla 4 de 10).
- **Stassin (Sevilla) 1+ falta @1,40, el pick del bot: descartado.** Solo cumplió en **5 de sus 10 últimos**.

### 5.5 Almería – Albacete (LaLiga 2, 20:30)
- **Almería en casa (10 últimos):** 7 victorias, 1 empate y 2 derrotas (**en liga, 7 victorias y 1 empate en 8: invicto**;
  las dos derrotas fueron en Copa y en el playoff de junio) · 19 goles a favor y 10 en contra · marcó en 9 de 10 · 4
  porterías a cero · xG 1,64 · 55 % de posesión.
- **Albacete fuera (10 últimos):** 2 victorias, 2 empates y 6 derrotas · 9 goles a favor y 16 en contra · **no marcó en 5 de 10**.
- **Bajas:** Albacete sin Antonio Puertas (delantero) y con San Bartolomé en duda. Del Almería, StatsHub no tiene registros.
- **Cuotas bet365 (bot):** **gana el Almería 1,67** · Almería gana una parte 1,40 · Albacete marca 1,40 · Almería 2 o más
  goles 1,67.
- **Candidato:** **gana el Almería @1,67.** Estimado ~65 % frente al 60 % de la cuota.
- **Descartados:** Albacete marca (el del bot; ~50 %) · Almería 2 o más goles (~55 %).

---

## 6. Los 5 posts de hoy

| # | Post | Cuota bet365 | La cuota da | Estimado | Ventaja | Por qué |
|---|---|---|---|---|---|---|
| 🪜 | **Escalera Día 1/7:** Auxerre 4 o más córners | 1,67 | 60 % | ~75 % | +15 | 7 de 10 en casa; el Toulouse concede 4 o más en 9 de 10 fuera y juega replegado (43 % de posesión) |
| 1 | **Gana el Almería** | 1,67 | 60 % | ~65 % | +5 | Invicto en liga en casa (7-1-0); el Albacete pierde 6 de 10 fuera y no marca en la mitad |
| 2 | **Más de 2,5 goles Hamburgo–Schalke** | 1,80 | 56 % | ~60 % | +4 | El Schalke fuera: más de 2,5 en 8 de 10 y 2,5 goles encajados por partido |
| 3 | **Masini 2 o más faltas** (si es titular) | 1,67 | 60 % | ~80 % | +20 | 10 de 11 con el Frosinone esta temporada |
| 4 | **Monterisi 2 o más faltas** (si es titular) | 1,40 | 71 % | ~75 % | +4 | 8 de 10 en la Serie A; fuera 3 de 3 |

- Probabilidad de pleno de los 5 (si fueran independientes): **~18–20 %**. Lo esperado son unos 3,5 aciertos.
- Masini y Monterisi van en el **mismo partido y con el mismo tipo de apuesta**: si el partido sale tranquilo o el árbitro
  deja jugar, pueden fallar los dos a la vez.

---

## 7. Cómo se estima la probabilidad (el punto débil)

No hay un modelo matemático. La estimación es **a criterio**, partiendo de:
1. El % con el que el equipo o el jugador cumple la línea en sus 10 últimos **en el mismo campo** (casa o fuera).
2. El % con el que el rival **concede** esa línea en su campo.
3. Se combinan «a ojo» (si los dos dan 70–90 %, se estima ~75–80 %).
4. Se ajusta a mano por las bajas importantes, el nivel de la liga, quién es favorito y la forma reciente.
5. Se compara con la probabilidad que da la cuota (1 / cuota) y se pide algo de ventaja.

**Limitaciones que conviene revisar:**
- **Muestras pequeñas** (10 partidos, a veces 5 de un campo). Un «8 de 10» tiene un margen de error grande.
- **Sin modelo ni calibración:** no se comprueba si los «~75 %» aciertan de verdad un 75 % de las veces.
- **Las faltas y los remates de jugador** fallan mucho en el histórico del canal (4 de 10 y 4 de 12), y aun así hoy van 2
  de faltas.
- **Correlación** entre picks del mismo partido.
- **Presión por el número:** se pidieron «por lo menos 4 picks» en un día con solo 4 partidos grandes y 1 de Segunda, y
  eso obligó a meter uno flojo (el más de 2,5).
- **Mercados limitados por la API:** algunos picks buenos no se pueden publicar porque la API no trae esa cuota de bet365
  (recibe falta, ciertas líneas de córners).
- **Cuotas de bet365 de StatsHub con 2 días** de antigüedad: no sirven como cuota final.
- **Bajas de Segunda** sin cubrir por StatsHub.

---

## 8. Preguntas para quien revise

1. ¿Conviene **fijar un listón de probabilidad estimada** (por ejemplo, ≥80 %) y publicar **solo lo que lo pase**,
   aunque un día salgan 1 o 2 picks en vez de 4 o 5?
2. ¿Cómo **calibrar las estimaciones**? Por ejemplo, guardar cada pick con su % estimado y medir el acierto real por tramos.
3. ¿Qué **mercados** quitar o priorizar según el histórico (equipo marca 10/11, X o empate 5/5 frente a faltas 4/10 y
   remates 4/12)?
4. ¿Cómo tratar la **correlación** (máximo 1 pick por partido, o no repetir el mismo tipo de apuesta en un partido)?
5. ¿Qué peso dar al **nivel del rival** (los % salen de partidos contra rivales de todo tipo)?
6. ¿La **escalera** debe usar solo el pick más seguro del día aunque su cuota quede por debajo de 1,60?
7. ¿Qué datos faltan que habría que mirar siempre (enfrentamientos directos, movimiento de cuotas, faltas por partido del
   árbitro, contexto del partido)?

---

## 9. Dónde está cada cosa en el repositorio (`bot-futbol`)

| Qué | Dónde |
|---|---|
| Normas | `REGLAS.md` |
| Selector automático de picks | `picks_datos.py` |
| Filtro de competiciones (escalones, Segunda) | `grandes_ligas.py` |
| Comprobaciones antes de publicar | `comprobar_post.py` |
| Espera de alineaciones | `alineacion_tg.py` |
| Escalera | `escalera.py` y `datos/escalera.json` |
| Cola de posts a mano (los 5 de hoy) | `publicaciones/cola.json` |
| Diario de cambios | `informes/bitacora/2026-12.md` |
