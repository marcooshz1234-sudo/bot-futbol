# Estado completo del sistema @combilocas · 2026-12-16

Generado el miércoles 16/12/2026 a las 11:35 (hora de Madrid) por Claude, leyendo el repo `marcooshz1234-sudo/bot-futbol` (último commit `0c15548c38`, 10:32:51 UTC = 11:32:51 Madrid). **Mientras se generaba este archivo no se ha subido ni cambiado nada en el bot ni en la cola.**

Convenciones: horas en hora de Madrid salvo que se diga UTC. «Cola» = `publicaciones/cola.json` (posts metidos a mano; manda sobre `auto.json` si el id coincide). «Auto» = `publicaciones/auto.json` (posts que genera el bot; su estado está en `publicaciones/enviados.json`). Telegram es el canal de pago futuro (lo serio); Threads/Instagram/X son para captar gente.

---

# 1. Resumen ejecutivo del estado actual

## Publicado hoy en el canal de Telegram (16/12, hasta las 11:35)

| msg | hora | qué | origen | foto | estado |
|---|---|---|---|---|---|
| 888 | 00:03 | Resumen del martes 15/12: «✅ 4 de 6 picks en verde» (fallos: +3,5 Zaragoza–Barça y Málaga marca 2+) | bot (`2026-12-15-balance-auto`) | sí | activo |
| 890 | 11:00 | Escalera día 1: «Lusitânia Lourosa o empate @1,80» (Marítimo–Lourosa, Copa de Portugal) | bot automático (`2026-12-16-escalera`) | sí (foto de marca) | **borrado por Marcos** a los segundos; en `borrados.json` y cancelado |
| 892 | 11:14 | Escalera día 1: «Gol en la 1ª parte del Crystal Palace–Sunderland @1,36» | Claude a mano (`2026-12-16-escalera-r`) | **no** (fallo, ya corregido) | **borrado por Marcos**; el bot lo detectó solo a las 11:20 (`lector_canales.vigilar_borrados`) y está en `borrados.json` y cancelado |
| 893 | 11:19 | Escalera día 1: «La Fiorentina saca más de 2 córners @1,40» (Nápoles–Fiorentina 21:00, Copa de Italia) | Claude a mano, por orden de Marcos («sube esa, venga») (`2026-12-16-escalera-r2`) | **sí** (foto de marca; comprobado en Telegram Web) | **activo**: es la escalera de hoy |

El buenos días de las 9:30, si salió, no deja `mensaje_id` en la cola ni en enviados (no se ha podido comprobar con los datos del repo). Los números 889 y 891 no aparecen en ningún JSON del repo.

## En cola ahora mismo (pendiente de salir)

| id | qué | hora | estado |
|---|---|---|---|
| `2026-12-16-pick-claude-mctominay` | McTominay (Nápoles) 3+ remates @1,40 | 19:55 | **requiere_ok** (espera el OK de Marcos); además solo sale si es titular |
| `2026-12-16-pick-tip-1` | Copia de tipster «Gana el Napoli @1,70» | 02:23 | **requiere_ok**: no pasa el filtro (sin datos para estimar la probabilidad); solo sale si Marcos pulsa Publicar |

## Pendiente del OK de Marcos
1. McTominay 3+ remates @1,40 (19:55, solo si es titular).
2. Copia del tipster «Gana el Napoli @1,70».
3. Los picks propuestos esta mañana y no subidos (sección 6): Reus–Real Sociedad +2,5 goles @1,45, gana el Castellón @1,53, Wirtz 1+ a puerta @1,44 (solo 1 pick de jugador al día: McTominay o Wirtz).

## Problemas abiertos de hoy
1. **El bot no elige como Claude.** La escalera automática salió de la Copa de Portugal (Lourosa) con una «o empate» de un equipo pequeño. Ya está filtrado por competición y rango (sección 8), pero la forma de elegir de Claude (casa/fuera de cada equipo, lo que concede el rival, cuota real de bet365) todavía no está en el bot.
2. **Anoche la propuesta de escalera de Claude (Fiorentina córners) no se dejó en la cola**: Claude preguntó «¿la meto así?», no hubo respuesta y no la guardó, así que a las 11:00 salió la del bot.
3. **La escalera de hoy está a @1,40**, fuera de la norma nueva (de @1,80 a @2,20). Marcos: «ya hoy lo dejamos así».
4. **Hoy no hay picks del bot**: los 5 automáticos (`pick-seguro…`) caducaron por el filtro (sección 5). Los únicos picks del día son los que apruebe Marcos.
5. **Las cuotas de bet365 del bot no tienen todas las líneas**: la línea «Fiorentina más de 2 córners» existe en bet365 (Marcos la vio a @1,40), pero ni el feed del bot ni la pestaña «Córners del equipo» que miró Claude la mostraban (solo «Más de 3.5» @1,90). Está en otro apartado de bet365.
6. **Hubo 3 escaleras en el canal en 19 minutos** (890, 892, 893). Dos las borró Marcos.

---

# 2. Reglas vigentes (REGLAS.md)

Última modificación de `REGLAS.md`: **16/12/2026 11:21:01 (Madrid)**, commit `8df474d30f` «Escalera de 1,80 a 2,20 (Marcos 16/12)». La copia en el proyecto de claude.ai (`claude/REGLAS_NOVIEMBRE.md`) se actualizó justo después.

Regla general del archivo: «Si dos reglas chocan, vale la más nueva (la vieja se tacha aquí con «~~»)». Las filas del cuadro «REAJUSTE 11/12 21:42» y las añadidas el 13-16/12 mandan sobre las normas de volumen de más abajo.

## 2.1 Escalera: lo vigente (lo más nuevo manda)
- **Cuota: de @1,80 a @2,20** (16/12 11:20, Marcos: «lo gracioso del reto escalera es coger cuotas entre 1,80 y 2,20… la gracia es doblar y doblar y doblar. No sacar cuotas 1,40, que esas son para el canal»). En código: `escalera.ESCALERA_CUOTA = (1.80, 2.20)`.
- **Competiciones** (16/12, código): solo 5 grandes ligas (LaLiga 140, Premier 39, Serie A 135, Bundesliga 78, Ligue 1 61), Europa (Champions 2, Europa League 3, Conference 848) y las copas de esos países (Copa del Rey 143, FA Cup 45, EFL Cup 48, Coppa Italia 137, DFB Pokal 81, Coupe de France 66). En código: `escalera.ESCALERA_LIGAS`.
- **% mínimo**: el mismo filtro que los picks (`sistema_picks.evaluar`): 75 % y 5 puntos de ventaja sobre 1/cuota; mercados prohibidos fuera; sin jugadores (la escalera no espera alineación).
- **Todos los días hay escalera** (11/12). Si el bot no encuentra una que valga, no sale y avisa al privado a las 10:30 para ponerla a mano. Claude nunca cancela una escalera sin poner otra.
- Empieza con 20 € y juega lo ganado durante 7 días; verde → sube un escalón; rojo → día 1.

Copia literal de todas las líneas de REGLAS.md que hablan de la escalera (en orden; las más nuevas mandan sobre las viejas, por ejemplo «1,60-2,10» y «1,40-1,80» ya no valen para la escalera):

```
| **Escalera y enseñar antes (16/12)** | **la escalera, de @1,80 a @2,20** (16/12 11:20, Marcos: «la gracia es doblar y doblar; las de 1,40 son para el canal»); **los picks del canal, de @1,40 a @1,80** (hasta @2 si vienen bajas, sin acostumbrarse). Lo que mete Claude en Telegram **se enseña SIEMPRE antes** de subir, aunque Marcos diga «sube lo que tengas que subir». La del bot, solo de competiciones grandes y con el filtro de los picks (escalera.escalera_valida) |
- 🎯 **Lo que manda es el % de acierto, no el volumen.** Mejor 1 pick que acierte que 4-5 que fallen. Nunca se rellena; si no hay valor, se dice y sale solo la escalera.
- 🤖 **Mínimo de picks sueltos al día** (11/12 13:20, Marcos: «mínimo 2-3 cada día y más los fines de semana»): **3 entre semana y 5 sábado y domingo** (los de Claude cuentan; la escalera no). Primero los que pasan el listón; si no llegan, se completa con los siguientes mejores (nunca prohibidos, cuota 1,35-1,80, sin chocar por partido), con «🟡 Pick de menor confianza» arriba. (sistema_picks.plan_dia; test_sistema_picks_11dic)
- 🪜 **Escalera:** una cosa de 1,60-2,10, la más sólida en ese rango; no se fuerza.
- **X = @combilocass (18/11, Marcos: «deberíamos empezar el canal de X»)**: lo mismo que Threads, cortado a 280 (emojis cuentan 2; si no cabe, sin la frase final / «(fem.)», y si aún no, hilo de 2). **Sin «@» delante de las cuotas** (en X «@1,80» es una mención). En la bio X no deja «✅». Cuenta nueva: empezar con 3-5 posts al día (pick, escalera, verdes, resumen) para que no la tome por spam. Automático y gratis por Buffer (x_buffer.py, 19/11): en cuanto Marcos pone el secreto BUFFER_TOKEN, cada vuelta sube a X lo que ya salió en Threads (solo «lo fuerte», máx. 5 al día; control.json: "x_modo": "todo", "x_max_dia", "x_pausa"). Hasta entonces, Claude desde su Chrome con su OK.
- **Telegram = lo serio (lo que luego se podrá vender).** La escalera: 1 pick (2 solo si hay uno muy fijo), explicada.
  - **Escalera** (07/12, Marcos): mejor UNA sola cosa a @1,6-2,1 que dos de partidos distintos que juntas no llegan ni a 1,7 (es jugársela más). Si van dos, que juntas pasen de 1,85.
  - El buenos días ya **no lista lo que sale hoy** (salía solo la escalera).
- 🚫 **En Telegram, NADA de combis salvo que Marcos la pida o la suba él** (20/11 19:22: «no quiero combis en Telegram a no ser que te la pida o la suba yo… si hay alguna combi la subo yo a partir de ahora»). Ni estrella, ni combi del día, ni combi de partido, ni copias de combis de tipsters. Pasan: sus boletos (asistente), lo marcado `pedida`, verdes, balances, listas y la escalera. (publicar_telegram.combi_no_pedida; plantillas ya no manda combis a Telegram desde el 21/11; test_telegram_sin_combis)
- 🎯 **Telegram: entre 7 y 11 picks sueltos al día** (20/11, Marcos). Pick del día (10:30), escalera (11:00), 2º pick (18:00) y hasta 8 más (`pick-seguro-3…10`: 12:30, 13:30, 15:00, 16:30, 17:15, 19:00, 20:00, 21:00). Si con el filtro de siempre no se llega a 7, se rellena con uno algo más flojo (nivel 1: sin «fijísimo», −5 pts de prob.; nivel 2: −10 pts, @1,40–@1,80, prob × cuota ≥ 0,95). Nunca por encima de 1,80.
  escalera); no en las copias de canales, ganadores ni marcadores exactos. **La de 1 € a 500 € tampoco: patas grandes, sin
- 🤖 **Nada de partidos raros en Telegram** (20/11, Marcos: «no pongas partidos tan raros», por Botosani–Voluntari y Farul–U Cluj). Picks, combis y escalera nuestros solo de Champions/EL/Conference, selecciones, 5 grandes, Segunda, Championship, Eredivisie, Portugal, copas grandes o con un grande; las copias de canales y Threads, libres. (combis_dia.liga_conocida, comprobar_post.partido_raro)
- ⚙️ Solo: pick del día (1,50–1,70), escalera, una combi buena y las copias de canales (09/11 y 12/11).
- ⚙️ Fotos de la marca en escalera, pick del día y rojos; animación ¡VERDE! en verdes de cuota ≥ 3,00 (12/11). Sin muñeco.
- ⚙️ Instagram: nunca dinero ni boletos en las imágenes (salvo la escalera).
- 🤖 **Los verdes, siempre con las banderas o escudos de cada partido** (17/11: la escalera Dinamarca–Noruega salió sin ellas; fotos.insignias) 18/11 (Marcos: «siempre revisa eso»): un verde sin foto ya no sale en ninguna red (comprobar_post.verde_sin_escudos; test_verde_con_escudos).
## 9. Escalera
- ⚙️ Todos los días hay escalera, sin excepción (29/10). Opción A (≈ x2), sin descanso ni 1ª/2ª parte.
- 20/11 X: formatos de x_extra.py ACTIVOS (control `x_extra: true`): «🗓️ PARA MAÑANA» en las combis de la noche, escalera presumida, enlace de Telegram siempre en el 2.º post (nunca en el principal) y un directo de la escalera al día (min. 60–80).
- 🪜 **Escalera TODOS los días, sin excepción** (11/12, Marcos: «ayer no subimos la escalera… no puede volver a pasar, es un buen gancho»; el 9 y el 10 la cancelé con los picks del bot y el 11 el bot se saltó el día). 👤 Claude nunca cancela una escalera sin poner otra en su lugar. ⚙️ Si el bot no encuentra pick para hoy, no salta a mañana y a las 10:30 avisa al privado para ponerla a mano. (escalera.py, avisos.sin_escalera_hoy; test_escalera_diaria_11dic)
- 🚫 **«Marca en las dos partes» fuera de Telegram** (24/11, Marcos: «no me gusta nada… como mucho si hay un equipazo»): solo para Madrid, Barça, City, Arsenal, Liverpool, Bayern, PSG o Inter; también en la escalera. Ambos marcan, solo donde es claro (los dos ≥70 %). (combis_dia.suelto_no)
- 📊 **El bot elige como nosotros** (08/12): los sueltos de Telegram y la escalera salen primero de los DATOS de los últimos 10 de los dos equipos en todos los mercados (picks_datos.py: los dos lados 7/10 o más; jugador 8/10 de titular y con alineación); el modelo solo si no hay. Escalera: una cosa @1,60–2,10.
```

Sección 9 literal:

```
## 9. Escalera
- ⚙️ Empieza con 20 € y cada día juega lo ganado (7 días). Verde → sube un escalón; rojo → vuelve al día 1.
- ⚙️ Todos los días hay escalera, sin excepción (29/10). Opción A (≈ x2), sin descanso ni 1ª/2ª parte.
- ⚙️ Si a las 30 h falta el resultado de una pata, esperar y avisar (no darla por anulada) (11/11).
```

## 2.2 Reglas de picks del canal (Telegram): bloque literal «SISTEMA DE PICKS DE TELEGRAM»

```
## ⭐ SISTEMA DE PICKS DE TELEGRAM (11/12, Marcos: «ORDEN_CLAUDE_SISTEMA_PICKS») — manda sobre cualquier norma de volumen de abajo

### 🔄 REAJUSTE 11/12 21:42 (Marcos: «sí») — manda sobre lo de debajo
| Regla | Ahora |
|---|---|
| Picks al día | **4-5** (mínimo 4, máximo 5; los manuales cuentan) |
| Variedad | **como mucho 2 del mismo tipo** al día: resultado · goles · córners · faltas · tiros |
| Listón equipo | 75 % y ventaja ≥ 5 puntos sobre 1/cuota |
| Listón jugador (y +2,5 goles) | **78 %** (antes 82) y ventaja ≥ 8; castigo de muestra solo con < 6 partidos (−5) |
| Cuota | **1,40-1,90, sueltos. Sin dobles** (15/12, Marcos: «está haciendo ya muchas dobles… centrarnos en cuotas entre 1,40 y 1,80 o 90») |
| Vuelven | **Ambos marcan SÍ** y **gol en la 1.ª parte (+0,5)** |
| Siguen fuera | «menos de» (Under), ambos marcan NO, resto de mercados de 1.ª parte/descanso, tarjetas, paradas |
| Jugador | solo con el once confirmado (~70 min antes); si no es titular, entra el siguiente de otro tipo |
| Por partido | máx 2 picks y nunca dos de la misma familia; el mismo jugador, una sola cosa |
| **Escalera y enseñar antes (16/12)** | **la escalera, de @1,80 a @2,20** (16/12 11:20, Marcos: «la gracia es doblar y doblar; las de 1,40 son para el canal»); **los picks del canal, de @1,40 a @1,80** (hasta @2 si vienen bajas, sin acostumbrarse). Lo que mete Claude en Telegram **se enseña SIEMPRE antes** de subir, aunque Marcos diga «sube lo que tengas que subir». La del bot, solo de competiciones grandes y con el filtro de los picks (escalera.escalera_valida) |
| **Copias de tipsters (15/12)** | también pasan por el filtro: si no pasan (cuota fuera de 1,40-1,80, sin datos, % bajo), NO salen solas: esperan su «✅ Publicar» con el motivo. Claude las revisa con Marcos y saca las buenas, como el Betis y los córners del Cartagena del 15/12 (Marcos: «la del Málaga malísima»). (copiar_tipsters.filtro_copia; `hoy_telegram.py` las lista) |
| **«¿Cómo vamos?» (15/12)** | Claude contesta SIEMPRE con `python3 hoy_telegram.py`: lista todo lo que salió en Telegram (también copias de tipsters), con su estado. Nunca a mano (Marcos: «siempre se te pasa una») |
| **Resumen (14/12)** | no sale hasta que TODOS los picks de Telegram del día estén resueltos y su «x de y» cuadre (Marcos: «avísame si va a haber un error»; salió «3 de 3» con la doble en comprobando). Claude no lo monta a mano con algo en «comprobando» |
| **Sin etiquetas (14/12)** | nunca «pick de menor confianza» ni nada que diga que es poco probable (Marcos: «tenemos que ser un canal de confianza»): el pick de relleno va con **stake 2/10** y ya |
| **Jugador (13/12)** | **85 %** y **como mucho 1 al día** (Marcos: «arréglalo todo»; el finde: equipos 10/10, jugadores 1/4) |
| **Tiro dudoso (13/12)** | un pick de tiros que la fuente deja a 1 de la línea con tiros bloqueados sin dueño NO es rojo: queda pendiente y avisa al privado para mirarlo (Quansah: tiro bloqueado que API-Football no apuntó) |
| Texto | sin la línea del historial («28 de 51…») en ningún pick (13/12: también en los del bot) |

Texto completo: `docs_internos/ORDEN_SISTEMA_PICKS_11dic.md`. Resumen:
- 🎯 **Lo que manda es el % de acierto, no el volumen.** Mejor 1 pick que acierte que 4-5 que fallen. Nunca se rellena; si no hay valor, se dice y sale solo la escalera.
- 🤖 **Listón:** probabilidad estimada ≥ 75 % (11/12 13:24, Marcos: «más de un 75 % yo creo que está bien»; la orden decía 78) y ventaja ≥ 5 puntos sobre 1/cuota de bet365; cuota 1,35-1,80. Faltas y remates de jugador y «más de 2,5 goles»: ≥ 82 % y ventaja ≥ 8. Fuera: ambos marcan, «menos de», descanso, tarjetas del partido, paradas. (sistema_picks.py, al publicar los picks del bot desde el 12/12; test_sistema_picks_11dic)
- 🤖 **Correlación:** máximo 2 picks por partido y nunca dos de la misma familia (dos faltas, dos de goles, dos de resultado).
- 👤 **Método de Claude para cada pick:** forma del mismo campo (8+ partidos) de las dos caras, bajas, once, qué se juega, nivel del rival, cuota exacta de bet365, árbitro si toca; probabilidad = 55-60 % lo propio + 40-45 % lo que concede el rival, con penalizaciones (muestra < 10: −5 a −10; baja clave: −8 a −12; duda: −4 a −6; rival superior: −5 a −10; contexto ±5); lista de riesgos. Formato: tabla (partido · hora · pick · cuota · % cuota · estimación · ventaja · datos · riesgo), descartes y cuántos pasan el listón.
- 🤖 **Mínimo de picks sueltos al día** (11/12 13:20, Marcos: «mínimo 2-3 cada día y más los fines de semana»): **3 entre semana y 5 sábado y domingo** (los de Claude cuentan; la escalera no). Primero los que pasan el listón; si no llegan, se completa con los siguientes mejores (nunca prohibidos, cuota 1,35-1,80, sin chocar por partido), con «🟡 Pick de menor confianza» arriba. (sistema_picks.plan_dia; test_sistema_picks_11dic)
- 🤖 **Cuota de menos de 1,40 → siempre en doble** (11/12 13:24, Marcos: «si los picks son de cuota menos de 1,40, siempre junta 2. Pero también solo si los ves buenos»): un pick bueno de menos de 1,40 se junta con otro bueno de menos de 1,40 de otro partido en una doble (cuenta como un pick); sin pareja buena, no sale. (sistema_picks.parejas/texto_doble)
- 🪜 **Escalera:** una cosa de 1,60-2,10, la más sólida en ese rango; no se fuerza.
- 📊 **Calibración:** cada pick de Telegram se apunta con su % (datos/calibracion_tg.json); cada 40-50 picks, `python3 calibracion_tg.py` por tramos y se corrige el listón.
- ~~Mínimo diario / 7-11 picks / plan B de relleno~~ (anulado el 11/12; ajuste «minimo_diario» apagado).
```

Notas para leerlo bien:
- La fila «Cuota» del cuadro dice **1,40-1,90, sueltos, sin dobles** (15/12). El 16/12 11:20 Marcos lo precisó: los picks del canal, **de @1,40 a @1,80, hasta @2 si vienen bajas, sin acostumbrarse**.
- La línea «🤖 **Cuota de menos de 1,40 → siempre en doble**» (11/12) quedó anulada el 15/12: ya no hay dobles.
- La línea «Mínimo de picks sueltos al día… con «🟡 Pick de menor confianza» arriba» quedó anulada el 14/12 («Sin etiquetas»: el pick de relleno va con Stake 2/10 y nada más).

## 2.3 Regla de «enseñar antes de subir»
Literal de REGLAS.md (fila del 16/12 del cuadro y §0/§10):
- «**Escalera y enseñar antes (16/12)**: … Lo que mete Claude en Telegram **se enseña SIEMPRE antes** de subir, aunque Marcos diga «sube lo que tengas que subir». La del bot, solo de competiciones grandes y con el filtro de los picks (escalera.escalera_valida)».
- «👤 **Telegram, serio y profesional** (16/11, Marcos: «tenemos que ir con más cuidado de lo que subimos»; «me lo enseñas primero»): todo lo que Claude meta a mano en Telegram se le enseña ANTES y sale solo con su OK (en la cola con `requiere_ok` hasta que diga).»
- «👤 **Nunca cambiar nada (bot, app, posts) sin enseñárselo antes** o sin que lo pida.»
- CLAUDE.md: «**Enseñar antes de subir**: nada nuevo se publica ni se cambia en el estilo sin que lo vea. Arreglos pequeños sí, con test.»
- Palabras que valen como OK de Marcos (memoria de trabajo): súbelo/sube/dale/sí/hazlo/mételo/ponlo/vale/así.

## 2.4 Otras normas operativas vigentes (literal)

§1 Cuotas:
```
## 1. Cuotas
- 🤖 Un pick solo: **mínimo 1,35** (12/11: «nadie coge un 1,11»).
- 🤖 Cada pata de una combi: **mínimo 1,20** (12/11). Excepción: UNA pata de 1,15–1,20 si es gana/no pierde de un
  favorito de élite (España, Francia, Real Madrid…) en una combi de 1,50 o más; nunca para rellenar (12/11).
- 🤖 Combi total: mínimo 1,35.
- 🤖 **Cada pata, máximo 1,80** (13/11: «vamos a hacer los picks más seguros»). En lo nuestro (combis, picks,
  escalera); no en las copias de canales, ganadores ni marcadores exactos. **La de 1 € a 500 € tampoco: patas grandes, sin
  límite, dentro de la lógica** (14/11, Marcos). Las listas de picks sí llevan el límite. Los boletos de Marcos (su combinada de bet365) tampoco (14/11).
- ⚙️ **Cuotazas: hasta 2,20 y solo de 9:00 a 23:00** (13/11: la de Andorra–Gibraltar @3,25 a las 3 de la mañana).
- ⚙️ Las combis del bot: patas de 1,25 o más (`combis_dia.CUOTA_MIN_PATA`).
- 👤 **Nunca combis largas de patas regalo** (@1,05, @1,12…): el objetivo es estar al nivel de Pérez y TipsAnalistas (12/11).
- 👤 Todas las cuotas, de bet365. Si no se sabe la cuota, la selección no va.
- 👤 **Calculadora del «Crear apuesta»** (13/11): `python3 crear_apuesta.py <id>`. Nunca estimaciones a ojo. Cada cuota
  real que da Marcos se guarda sola (datos/crear_medidas.json) y el bot aprende de ella.
- 🤖 **Combi de un partido: la cuota NO se multiplica.** Sale con la cuota de la calculadora (`crear_apuesta.py`) y «aprox.»; si Marcos da la real antes de salir, manda la suya (15/11: las 3 de escudos del domingo no salieron esperando su cuota). (plantillas.cuota_crear + test_crear_calculadora_post)
- ⚙️ **Nunca el mismo post dos veces en la misma red** (15/11: Madrid CFF y Finlandia ×2 en Telegram, Bélgica–Italia ×3 en Threads). Para volver a subir uno, el original va a `borrados.json` o el nuevo lleva «repuesto_de». (comprobar_post.duplicado)
- ⚙️ Cuotazas (errores de bet365 frente a Pinnacle): mínimo 1,40 (11/11).
```

§2 Mercados:
```
## 2. Mercados
- 🤖 **Prohibidos en lo nuestro** (bot y Claude): más de 2,5 goles del partido (05/11), goles de la 1ª parte y «ambos marcan
  en la 1ª parte» (04/11), ganador al descanso / empate al descanso (07/11), **tarjetas totales del partido** (12/11:
  mejor por equipo), tiros totales del partido (05/11), fueras de juego (03/11), «menos de X», «no», «12 / sin empate»,
  paradas del portero (se miran a mano).
- 🤖 **Excepción:** las copias de canales de Telegram SÍ pueden llevar esos mercados («y más si lo dicen ellos», 12/11). Y el pick suelto de Telegram, más de 2,5 goles y tarjetas del partido si son muy probables (16/11, ver §0).
- 🤖 **Combis con escudos (de un partido): sin córners ni tarjetas** (01/11: córners 43 % y tarjetas 36 % de acierto en octubre).
- 👤 Se prefieren: «gana X» (con la promo «2 goles de ventaja»), doble oportunidad, «X marca 2 o más», ambos marcan,
  jugadores titulares fijos con cosas que suman (tiros, faltas), córners en combis de varios partidos.
- 👤 Mejor «ambos ven tarjeta» que «más de 4 tarjetas» (03/11).
- 🤖 Todo se cierra a los 90 minutos: la prórroga no cuenta (27/10, `picks.a_90()`).
- ⚙️ Jugador cambiado: cuenta lo que haga el que entra («Sustituto+» de bet365, 01/11).
- ⚙️ Variedad en cada combi: tipos de mercado distintos; en las de varios partidos, una pata por partido.
```

§6 Telegram:
```
## 6. Telegram (canal gratis)
- 🤖 **Nada de partidos raros en Telegram** (20/11, Marcos: «no pongas partidos tan raros», por Botosani–Voluntari y Farul–U Cluj). Picks, combis y escalera nuestros solo de Champions/EL/Conference, selecciones, 5 grandes, Segunda, Championship, Eredivisie, Portugal, copas grandes o con un grande; las copias de canales y Threads, libres. (combis_dia.liga_conocida, comprobar_post.partido_raro)
- 🤖 **Toda combi de Telegram, con su foto de escudos/banderas** (18/11, Marcos: «algún pick de hoy también ha salido sin escudo»: la combi del miércoles y la de las favoritas salieron solo en texto). La racha de «3 fotos → texto» ya no vale para combis; sin foto, no sale (tarjeta_tg + publicar_telegram; test_combis_tg_con_escudos).
- ⚙️ Solo: pick del día (1,50–1,70), escalera, una combi buena y las copias de canales (09/11 y 12/11).
- ⚙️ 9:30 buenos días con foto (3 que rotan) y lo que sale hoy; noche europea los días de Champions/EL/Conference;
  «en directo» al empezar un partido nuestro, de vez en cuando (uno cada 3 días como mucho, 12/11); ¡PLENO! si sale todo (12/11). No el balance de la noche.
- ⚙️ Fotos de la marca en escalera, pick del día y rojos; animación ¡VERDE! en verdes de cuota ≥ 3,00 (12/11). Sin muñeco.
- 👤 Nunca editar un post ya publicado (04/11): si falta algo, respuesta o post nuevo.
- 🤖 **El resumen del día sin dinero** (10/12, Marcos: «queda feísimo»): nada de «10 € a cada pick → +X €» ni la caja «10 € A CADA PICK» en la foto. Solo el «x de y» en verde. (resumen_dia; test_resumen_sin_euros_10dic)
- ⚙️ Los posts de «solo Threads» no salen en Telegram (12/11).
- 🤖 **Más fotos, menos texto (13/11):** copias de tipsters, picks, cuotazas y combis de varios partidos salen con tarjeta (banderas/escudos, apuesta corta, cuota y hora) y debajo solo la entrada, las patas y la cuota. Sin argumento ni «Sin argumento: solo el pick». El pick va escrito en la foto (Crear apuesta: una fila por condición), con el logo de la competición (logos grandes de football-logos.cc/paladarnegro, letras en blanco) y el escudo del club o la bandera de la selección (13/11). Pero no siempre: tras 3 posts seguidos con foto, el siguiente va en texto («que el canal no esté solo con fotos»). (tarjeta_tg.py + test_tarjeta_tg)
- 👤 Nada de GIF de relleno, encuestas, concursos ni rankings (11/11).
```

§10 Trabajo con Marcos (incluye resumen de la noche, avisos, borrados, escalones de competición, «el bot elige como nosotros», etc.):
```
## 10. Trabajo con Marcos
- 👤 Hablar siempre en español, corto y con tablas.
- 👤 **Nunca decir que algo está hecho y funcionando sin comprobarlo de verdad.** Revisar los datos al 100 % antes de decirlos.
- 👤 **Nunca cambiar nada (bot, app, posts) sin enseñárselo antes** o sin que lo pida.
- 👤 Ninguna IA pide, ve, copia ni pega tokens o contraseñas: las pone Marcos.
- 👤 Nunca borrar publicaciones de forma permanente. bet365: solo mirar.
- 👤 «Arreglado» = que no vuelva a pasar: con test.
- 👤 Con muchas cosas que decidir: preguntar con opciones.
- 👤 Todo cambio, a la bitácora (`informes/bitacora/AAAA-MM.md`).
- 🤖 **App «Mis combis» y widget de la pantalla de bloqueo: solo las combis que pasa Marcos** (16/11, Marcos: «quiero que ahí solo se vean las que yo te paso»): las de sus capturas/notas de bet365 (origen «Marcos…»); las que propone Claude o el bot no salen (mis_datos.es_suya).
- ⚙️ **Resumen de la noche: los fallados salen en «😤 Se nos escaparon», con un dato del partido** (16/11, Marcos): el marcador, y si el pick era de tiros/córners/tarjetas, cuánto hubo; en las combis, la pata que la tumbó. Sin ❌ (13/11).
- ⚙️ **Resumen de la noche con FOTO** (18/11, Marcos): lista de los verdes con banderas, «x/y», ~~lo que se gana con 10 € a cada pick~~ (fuera desde el 10/12), ¡PLENO! si es todo; debajo texto corto y los fallos con su dato.
- 👀 **El bot mira nuestro canal cada 10 min** (25/11, Marcos: «que lea el canal… si se ha borrado algo, lo sepa y no lo cuente»): con la cuenta de Marcos comprueba si los mensajes que publicó siguen ahí; los borrados van solos a borrados.json y no cuentan en el resumen, la app ni los aciertos. (lector_canales.vigilar_borrados; test_vigilar_borrados_25nov)
- ⚙️ **El resumen de la noche sale SOLO** (25/11, Marcos: «el resumen de Telegram tampoco se sube solo»; antes, desde el 17/11, pedía «✅ Publicar»). A cambio: espera a que todos los picks de Telegram tengan resultado (hasta las 03:00) y no cuenta lo que Marcos borró.
- 🤖 **El resumen de la noche (Telegram) cuenta SOLO lo que salió en Telegram** (16/11, Marcos: «5 de 33… has mezclado todas las redes»): nada de locas ni boletos de Threads; y el resumen no sale en Threads (§0). (resumen_dia.en_telegram + test)
- ⚙️ **Combi muy gorda que se cae por UNA → se sube a Threads** (16/11, Marcos: «si alguna muy gorda falla por uno, se sube»): cuota ≥ 30, todas las demás en verde y los partidos acabados; «😱 SE NOS ESCAPÓ POR UNA» con la que falló. Pasa por su «✅ Publicar» (verdes_auto.casi_por_una). No listas, ni ganadores, ni boletos.
- 🤖 **Telegram: como mucho 2 picks de tarjetas al día** (17/11, Marcos: «ya hay dos picks de tarjetas hoy, ya no subas ninguno así»). El tercero no sale (comprobar_post.tarjetas_tg).
- 🤖 **Lo que mete Claude en Telegram, siempre con su «sel»** (17/11: «Gana Corea» salió sin ella, el bot no lo siguió y su verde no salía; Marcos: «mira tú bien lo que se ha subido al canal»). Sin sel no sale (comprobar_post.sin_sel_claude). Y cada noche, repasar post a post lo enviado a Telegram contra lo que sigue el bot.
- ⚙️ **Avisos al privado: SOLO de Telegram** (18/11, Marcos: «nunca los leo… en Telegram sí todo perfecto»). Nada de Threads/Instagram, spam, noticias, lecciones ni la revisión de las 9:00 (privado.py, ajuste «avisos_solo_telegram»). Los verdes de Threads con dudas ya no piden «✅ Publicar»: no salen.
- 👤 **Varios picks del mismo partido en Telegram, sin tope** (16/11, Marcos: «si las cosas son buenas no pasa nada»; le gustaron los 3 de Alemania–Países Bajos). No proponer límite por partido.
- 👤 **Navegador (su Chrome, Threads, Telegram web): solo lo de hoy** (16/11, Marcos: «estás mirando 4 días atrás… me quedo sin crédito»). Nada de scripts que bajen solos ni bucles de scroll: una lectura de la pantalla, como mucho 2-3 desplazamientos, y parar en cuanto aparezca un post de ayer. Si Marcos dice «para», no queda nada en marcha: cerrar la pestaña.

- 🎯 **Combinada personal de Marcos, una cada día** (14/11, anunciado en el canal). A las 10:00 el bot le propone «Crear apuesta» por Telegram; él la monta en bet365 y manda la captura: sale como «MI COMBINADA PERSONAL DE HOY», sin dinero en la foto ni su nombre. Fuera de las reglas de nuestras combis (1,80, mercados, repetidos).

- 📊 **Resumen de la noche: el «Quién gana» no cuenta** (15/11, Marcos). Solo los picks y combis que subimos; las filas de ganadores ni se suman.

- 🇪🇸 **Todo en español y sin «el» delante de un país** (15/11, Marcos: «El Belarus o el Albania no puede ser»). nombres.espanol() corrige todo texto antes de salir (Telegram, Threads, imágenes, tarjetas) y comprobar_post bloquea lo que se cuele (regla «idioma»).

- 🧠 **Cada argumento tiene que apoyar el pick** (15/11, Marcos: «cómo va a poner que Bielorrusia marca y abajo que los dos llegan cansados»). Cansancio/rotaciones solo del rival; nada neutro ni en contra.

- 15/11 (Marcos): las copias de canales salen SIEMPRE con bandera o escudo en Telegram y Threads (foto VS de los dos escudos) y con el porqué entero.
- 15/11 (Marcos): si en una pasada llegan 2-3 picks nuevos de canales (partidos distintos, sin chocar, @1,35 o más), salen JUNTOS en una combi en vez de sueltos. Un pick que ya salió suelto NUNCA se mete en una combi.
- 15/11 (Marcos): pedir compartir el canal solo muy de vez en cuando: en el post de varios verdes, como mucho 1 vez cada 4 días.
- 15/11 (Marcos): «INFORMACIÓN TOP» (info_top.py): solo con una crisis real (virus, plaga de bajas, impagos, once alternativo) contada por 2+ medios con el equipo en el titular; pick a favor del rival; con escudos; NUNCA sale sola: se manda a Marcos con las fuentes y sale con «✅ Publicar». Máx. 1 cada 3 días.
- 15/11 (Marcos): Threads con foto en casi todo (escudos si es de un partido, si no la de Instagram); solo texto cuando el post tiene más de 4 cosas (patas/picks/filas). Más emojis en el texto de Threads: ninguna línea sin emoji.
- 15/11 (Marcos): dos combis largas del canal al día, NO como «mi combinada» (combis_personales.py), solo Threads e Instagram (NUNCA Telegram): A a las 11:30 y B a las 12:30, con los partidos desde las 13:00 repartidos entre las dos (no comparten partido), 6-12 patas de quién gana / ambos marcan / ambos reciben tarjeta, hasta @120 aprox.
- 15/11 (Marcos): en Threads cada pick lleva un emoji que tenga que ver con él (⚽ ambos marcan/marca, 🏆 gana, 🟨 tarjetas, 🎯 tiros, 🚩 córners, 🛡️ o empate, 🔥 más de X goles, 🅰️ asistencia; la bandera si es una selección). Nunca solo ✅.
- 15/11 (Marcos, foto «TIPS PREMIUM»): las combis largas diarias van en lista «➡️ 🇫🇷 Francia — Over 2.5»: bandera + país/equipo en español y el mercado a la derecha tal cual (Win, BTTS, Over 1.5, Over 2.5, X1, X2). En «gana», solo «Win».
- 15/11 (Marcos): los picks que los canales suben solo en FOTO (boletos) también se leen: OCR gratis (tesseract) y el mismo filtro que el texto. Mercados raros del boleto (remates, córners, tarjetas, hándicap…) no se copian solos: los mira Claude.
- 15/11 (Marcos): la primera frase de un post nunca se repite con los últimos posts del día («Este nos encanta para hoy» salió 3 veces seguidas).
- 15/11 (Marcos): un pick suelto (una sola cosa) SIEMPRE con los escudos/banderas, también en Threads (fallo: la foto se buscaba por el id del post y no la encontraba; ahora por su ruta).
- 15/11 (Marcos: «el escudo arriba»): en Threads la foto sale debajo del texto, así que los picks sueltos van con texto corto (solo el pick) y el porqué en el primer comentario («porque_threads»).

- 20/11 X: formatos de x_extra.py ACTIVOS (control `x_extra: true`): «🗓️ PARA MAÑANA» en las combis de la noche, escalera presumida, enlace de Telegram siempre en el 2.º post (nunca en el principal) y un directo de la escalera al día (min. 60–80).
- 20/11 (Marcos): combis de un partido por pata (~@1,50 cada pata) con el dato del jugador siendo titular, preparadas con días de antelación (viernes el finde, martes entre semana) porque las cuotas bajan. Marcos las monta y manda la captura; se suben a Threads, X y Telegram (Telegram, 1 al día como mucho). Sin «recibirá falta» (sin cuota en la API).
- 21/11 Telegram: los días que juegan las 5 grandes ligas, SOLO contenido de ellas (nada de Eredivisie, Championship, Segunda, Portugal…), y mayormente LaLiga.
- ~~27/11: «día de las 5 grandes» = 8 o más partidos de ellas (fin de semana). Viernes y lunes con 3-5 partidos se rellena con otras ligas buenas para llegar a 7-10 picks.~~ (sustituido el 09/12)
- 🏆 **Escalones de competición en Telegram** (09/12, Marcos): día con **Champions, Europa League o Conference → solo picks de esas** (10/12: «competiciones europeas»). Día con algún partido de las **5 grandes (o Conference) → solo de esas**. Solo si no hay nada de eso, Championship, Segunda… (grandes_ligas.permitidas)
- 🥈 **Segunda española los días flojos** (11/12, Marcos: «los días que no haya competición europea o muchos partidos de primera, por ejemplo los viernes, algún lunes, los partidos de segunda hay que cogerlos siempre»): día sin Champions/EL/Conference y con menos de 8 partidos de las 5 grandes → en Telegram también Segunda española. (grandes_ligas.permitidas; test_segunda_dia_flojo_11dic)
- 🪜 **Escalera TODOS los días, sin excepción** (11/12, Marcos: «ayer no subimos la escalera… no puede volver a pasar, es un buen gancho»; el 9 y el 10 la cancelé con los picks del bot y el 11 el bot se saltó el día). 👤 Claude nunca cancela una escalera sin poner otra en su lugar. ⚙️ Si el bot no encuentra pick para hoy, no salta a mañana y a las 10:30 avisa al privado para ponerla a mano. (escalera.py, avisos.sin_escalera_hoy; test_escalera_diaria_11dic)
- 22/11 App, combis: cada día «Todo el día» (todos los partidos) y dos más (A y B) de @30-40 con patas de @1,40-1,60.
- 22/11 API-Football: avisar a Marcos ANTES de que caduque la suscripción (3 días antes, al móvil) y en cuanto pase al plan gratis.
- 22/11 Combi de @10 o más acertada (Threads o Telegram) → post de «combi acertada» en Telegram y FIJADO en el canal.
- 23/11 Telegram: los picks de mañana, nunca antes de las 21:00 (detrás de los de hoy). El primer pick del día abre con «Empezamos el día…»; «otro pick…» solo si ya ha salido alguno. En el «Por qué», nada de noticias que no sean de fútbol de verdad (homenajes, fallecimientos…).
- 23/11 Tiros de jugador: nunca solo por la cuota; tiene que cumplirlo en 6 de sus últimos 10 partidos, y sin datos del jugador no se pone.
- 23/11 Threads: cada pata, aunque la combi sea de cuota grande, respaldada por los datos (equipos: su % en los últimos 10 llega a lo que dice la cuota; jugadores: 6 de 10; sin datos, no entra).
- 23/11 Telegram: un partido, un pick al día (nada de «Marsella marca 2+» y luego «Gana el Marsella»). Días normales: 7-10 picks en Telegram.
- 🧮 **Combis de la app** (24/11, Marcos): solo largas y de UN día. Cada día: 3 «Todo el día» (una pata por partido, cada una distinta), A y B de @30-40, y las de tema de @10-15 (gana y ambos marcan, ambos marcan, tarjetas). Nada de combis cortas ni que mezclen días.
- 🧩 **Mismo partido en Telegram** (24/11, Marcos: «ajústalo»): dos picks del mismo partido solo si son de tipos distintos (p. ej. remates + ambos marcan); nunca dos de goles/resultado («marca 2» + «gana»), y como mucho 2 por partido. (publicar_telegram.choque_partido; test_partido_ajustado_24nov)
- 🚫 **«Marca en las dos partes» fuera de Telegram** (24/11, Marcos: «no me gusta nada… como mucho si hay un equipazo»): solo para Madrid, Barça, City, Arsenal, Liverpool, Bayern, PSG o Inter; también en la escalera. Ambos marcan, solo donde es claro (los dos ≥70 %). (combis_dia.suelto_no)
- 🧤 **Paradas del portero** (07/12, Marcos: «esa norma hay que cambiarla, con matices»): en combis hechas a mano, sí: solo 2+ o 3+, una pata de paradas por combi, el portero lo cumple en 8 de sus 10 últimos y el rival le tira a puerta lo suficiente (7 de 10), portero titular confirmado y líneas de la API coherentes (si no, puede estar desplazada → fuera). El generador automático sigue sin paradas.
- 📋 **Copias sin datos del bot** (07/12 23:19, tras el «5 de 5» que no contaba Hibernian ✅ ni Wisla ❌): una copia de un partido que el bot no tiene en sus datos (fuera de las 5 grandes / sin partido) **nunca sale sola**: espera el botón de Marcos. Las que sí tienen partido en los datos salen como siempre. Claude, al hablar con Marcos, le dice qué copias quiere subir el bot y por qué («el bot quiere subir estas»).
- 📊 **El bot elige como nosotros** (08/12): los sueltos de Telegram y la escalera salen primero de los DATOS de los últimos 10 de los dos equipos en todos los mercados (picks_datos.py: los dos lados 7/10 o más; jugador 8/10 de titular y con alineación); el modelo solo si no hay. Escalera: una cosa @1,60–2,10.
- 🔎 **Antes de proponer o subir un pick a mano** (09/12, Marcos: «tienes que mirar todo lo que puedas»): forma en casa/fuera (StatsHub getTeamPerformance con venue), bajas y dudas (getTeamNews), sancionados y apercibidos (UEFA/prensa), once probable, qué se juega cada uno (clasificación), árbitro si hay tarjetas/faltas, movimiento de cuotas y lo que suben los canales. Nunca solo los últimos 10 mezclando casa y fuera.
- 🌍 **Partidos europeos: no todos los números valen igual** (10/12, Marcos: «los números no son los mismos en la liga española que en la turca… si le domina el otro equipo, a esos córners no va a llegar»). picks_datos: (1) se mira también cómo le va al equipo **en Europa** (con 3+ partidos europeos, la fuerza no pasa de la europea); (2) **quién domina lo dice la cuota del ganador**: al que la casa ve muy por debajo (@3,00 o más) se le bajan sus picks de ataque (marca, córners, tiros, no perder); (3) al favoritazo (@1,35 o menos) se le bajan un poco sus picks de jugador (rotaciones). Claude, igual a mano: nivel de liga, datos en Europa y quién domina antes de cualquier pick europeo.
```

Normas de trabajo de CLAUDE.md (resumen literal de lo importante):
- Español, corto, con tablas; Marcos escribe a menudo desde el móvil.
- «Arreglado» = no vuelve a pasar: cada arreglo lleva su test en `tests/` y una línea en la bitácora.
- Nunca decir que algo está hecho sin comprobarlo. Nunca pedir, ver ni pegar tokens o contraseñas.
- Nunca borrar publicaciones ni editar un post de Telegram ya publicado. bet365 solo lectura.
- «¿Cómo vamos hoy en Telegram?»: siempre `python3 hoy_telegram.py`, nunca a mano.
- Antes de commit: `timeout 300 python3 -m unittest discover -s tests` y `node tests/test_panel.cjs`.

---

# 3. Cómo elige el bot actualmente

## 3.1 Escalera (`escalera.py`)
Flujo (`escalera.main`, lo lanza GitHub Actions):
1. Corrige el escalón en juego con los resultados (`resultado(pick)`): verde → sube escalón con lo ganado; rojo → día 1 con 20 €; todo anulado → repite.
2. Si no hay escalón preparado, recorre los días con partidos desde hoy y llama a `elegir(dia, fecha=dia)`:
   - **Paso 1 (por datos, desde el 09/12)**: `picks_datos.candidatos(fecha, 1.80, 2.20)` → se queda solo con candidatos de `ESCALERA_LIGAS` que pasan `sistema_picks.evaluar` (evaluado con la cuota limitada a 1,90, que es más estricto) → los ordena por `fuerza` (+0,05 si es europeo en un día europeo) y coge **el primero que no sea de jugador y tenga fuerza ≥ 0,70**.
   - Paso 2: `elegir_pool(fecha)` (el «pool» antiguo).
   - Paso 3: `elegir_` por `NIVELES` (rango antiguo `CUOTA_MIN, CUOTA_MAX = 1.85, 2.40`, combinando picks del día).
   - Paso 4: afloja la ventaja y, en último caso, `elegir_pool_relajado`.
   - **Filtro final (16/12)**: lo que salga de cualquiera de los pasos pasa por `escalera_valida(sel, cuota)` (cuota total 1,80-2,20 y todas las patas de `ESCALERA_LIGAS`; si un pick no trae `liga_id`, se busca con `grandes_ligas.liga_de`). Si no pasa, **no hay escalera automática**: hoy no se salta a mañana y `avisos.sin_escalera_hoy` avisa al privado para ponerla a mano.
3. La escalera se publica a la hora del ajuste `hora_escalera` (11:00); si se prepara más tarde ese mismo día, 15 minutos después. El post lo escribe `plantillas.py` con id `AAAA-MM-DD-escalera` en `auto.json`.
4. Si a mano se mete un post en la cola con el mismo id, manda el de la cola. Las repuestas a mano usan `-escalera-r`, `-escalera-r2`…, con `repuesto_de` (para no chocar con el borrado).

Código literal actual:
```python
# --- escalera.py:23 ---
CUOTA_MIN, CUOTA_MAX = 1.85, 2.40

# --- escalera.py:148 ---
# 16/12: competiciones de las que puede salir la escalera: 5 grandes, Europa y las copas de esos países
# 16/12 11:20 (Marcos: «la gracia de la escalera es doblar y doblar: cuotas entre 1,80 y 2,20; las de 1,40 son para el canal»)
ESCALERA_CUOTA = (1.80, 2.20)

# --- escalera.py:149 ---
ESCALERA_LIGAS = {140, 39, 135, 78, 61, 2, 3, 848, 143, 45, 48, 137, 81, 66}

# --- escalera.py:152 ---
def escalera_valida(sel, cuota):
    """16/12: la escalera del bot, de una competición grande y con cuota de 1,80 a 2,20 (Marcos 16/12 11:20)."""
    import sistema_picks as SP
    if not (ESCALERA_CUOTA[0] <= float(cuota or 0) <= ESCALERA_CUOTA[1]):
        return False
    for p in sel or []:
        liga = p.get("liga_id")
        if liga is None:
            try:
                import grandes_ligas
                liga = grandes_ligas.liga_de(p.get("partido_id"))
            except Exception:
                liga = None
        if liga not in ESCALERA_LIGAS:
            return False
    return True

# --- escalera.py:170 ---
def elegir(dia, compartir=False, fecha=None):
    """Dos picks de partidos distintos con cuota total en rango, los más fiables primero.
    No comparte selección con la combi segura del mismo día; si así no sale ninguna pareja, se permite
    (26/10: ese día la escalera se quedó sin escalón por esa regla)."""
    if fecha and fecha >= "2026-12-09":
        # 08/12 (Marcos: «enseña al bot a hacerlo como nosotros»; 07/12: «mejor UNA cosa de @1,6 a @2,1»): primero,
        # por datos de los últimos 10 de los dos equipos (picks_datos), sin jugadores (la escalera no espera alineación)
        try:
            import picks_datos as PD
            # 16/12 (Marcos: «el bot tiene que llegar a los mismos picks que tú»; salió «Lusitânia Lourosa o empate»
            # @1,80 de la Copa de Portugal): mismo filtro que los picks de Telegram (sistema_picks: 75 %, @1,40-1,90,
            # mercados permitidos) y solo competiciones grandes (ESCALERA_LIGAS)
            import sistema_picks as SP
            cs = [p for p in PD.candidatos(fecha, *ESCALERA_CUOTA)
                  if p.get("liga_id") in ESCALERA_LIGAS
                  and SP.evaluar(f"{p.get('partido_id')}|{p.get('mercado')}|{p.get('opcion')}", min(p["cuota"], SP.CUOTA[1]), p["fuerza"]).get("ok")]   # la cuota de escalera pasa de 1,90: se evalúa con el tope (más estricto)
            eu = any(p.get("liga_id") in PD.EUROPA for p in cs)
            cs = sorted(cs, key=lambda p: (p["fuerza"] + (0.05 if eu and p.get("liga_id") in PD.EUROPA else 0),
                                           p["cuota"]), reverse=True)
            for p in cs:
                if p["tipo"] != "jugador" and p["fuerza"] >= 0.70:
                    return None, [dict(p)], round(p["cuota"], 2)
        except Exception as e:
            print("escalera (datos):", str(e)[:150])
    if fecha:
        try:
            r = elegir_pool(fecha)
            if r:
                return r
        except Exception as e:
            print("escalera (pool):", str(e)[:150])
    for nivel in NIVELES:
        r = elegir_(dia, compartir, nivel, fecha) or (None if compartir else elegir_(dia, True, nivel, fecha))
        if r:
            return r
    # «todos los días tiene que haber escalera» (29/10): se afloja la ventaja poco a poco, y en último caso sin filtro
    siguiente = {-0.10: -9.0}.get(MIN_VENTAJA[0])
    if siguiente is not None:
        antes, MIN_VENTAJA[0] = MIN_VENTAJA[0], siguiente
        try:
            return elegir(dia, compartir, fecha)
        finally:
            MIN_VENTAJA[0] = antes
    if fecha:
        try:
            return elegir_pool_relajado(fecha)
        except Exception as e:
            print("escalera (relajada):", str(e)[:150])
    return None
```

`picks_datos` (de donde salen los candidatos):
```python
# --- picks_datos.py:35 ---
EUROPA = {2, 3, 848}

# --- picks_datos.py:306 ---
def candidatos(dia, lo=1.35, hi=1.80):
    """Todos los picks del día que pasan el listón de los datos, del mejor al peor."""
    clave = (dia, lo, hi)
    if clave in _CACHE:
        return _CACHE[clave]
    try:
        from combis_dia import liga_conocida
    except Exception:
        liga_conocida = lambda *a: True
    hist = _hist()
    out = []
    for f in EXTRA.glob("*.json"):
        ex = leer(f, {}) or {}
        pa = ex.get("partido") or {}
        try:
            ini = datetime.fromisoformat(pa["fixture"]["date"].replace("Z", "+00:00")).astimezone(MADRID)
        except Exception:
            continue
        if ini.strftime("%Y-%m-%d") != dia:
            continue
        if not liga_conocida((pa.get("league") or {}).get("id"), str(pa["fixture"]["id"])):
            continue
        try:   # 09/12 (Marcos): día de Champions/Europa → solo ellas; día de grandes → solo grandes
            import grandes_ligas
            if not grandes_ligas.liga_permitida((pa.get("league") or {}).get("id"), dia):
                continue
        except Exception as e:
            print("liga_permitida:", e)
        try:
            out += de_partido(ex, hist, lo, hi)
        except Exception as e:
            print("picks_datos:", f.stem, str(e)[:120])
    out.sort(key=nota, reverse=True)
    _CACHE[clave] = out
    return out
```

`grandes_ligas` (escalones de competición para los picks):
```python
# --- grandes_ligas.py:13 ---
GRANDES5 = (140, 39, 135, 78, 61)

# --- grandes_ligas.py:14 ---
EUROPA = (2, 3, 848)

# --- grandes_ligas.py:19 ---
# 09/12 (Marcos): «los días que haya Champions o Europa League, solo picks de esa competición. Días sin nada de las 5
# grandes ni de esas competiciones, sí Championship, Segunda… Pero si hay primera, Champions, Europa… ningún pick de
# otra competición». Escalones: 1) Champions/Europa League → solo ellas; 2) un partido de las 5 grandes o de la
# Conference → solo esas; 3) si no, cualquier liga
TOPE = (2, 3, 848)   # 10/12 (Marcos): «competiciones europeas» = Champions, Europa League y Conference

# --- grandes_ligas.py:20 ---
SEGUNDO = GRANDES5 + (848,)

# --- grandes_ligas.py:21 ---
SEGUNDA_ESP = 141          # 11/12 (Marcos): «los días que no haya competición europea o muchos partidos de primera

# --- grandes_ligas.py:59 ---
def permitidas(dia, datos=None):
    """Ligas permitidas en Telegram ese día, o None si vale cualquiera."""
    cal = _calendario(datos)
    if cal[2].get(dia, 0):
        return set(TOPE)
    if cal[1].get(dia, 0) >= MIN_PARTIDOS:
        if cal[1].get(dia, 0) < DIA_FLOJO:
            return set(SEGUNDO) | {SEGUNDA_ESP}
        return set(SEGUNDO)
    return None

# --- grandes_ligas.py:99 ---
def liga_permitida(liga_id, dia, datos=None):
    """Para los generadores: en un día de grandes, solo las 5 grandes y Europa."""
    ok = permitidas(dia, datos)
    return ok is None or liga_id in ok
```

## 3.2 Picks (`sistema_picks.py`)
- Los genera el bot (en `auto.json`, ids `-pick-seguro`, `-pick-seguro-2…`, `-pick-tip-N` para copias, `-pick-extra`), y al publicarlos los pasa por `sistema_picks.plan_dia` → `evaluar`.
- `evaluar(sel, cuota, prob)`: cuota dentro de `CUOTA = (1.40, 1.90)`; mercado no prohibido (`clase`); probabilidad ≥ `LISTON` (0,75) y ventaja ≥ 0,05 sobre 1/cuota; listón duro (0,78 y ventaja 0,08) para jugador y +2,5 goles; jugador **0,85** (`LISTON_JUGADOR`); castigo −0,05 si la muestra es de menos de 6 partidos.
- `plan_dia`: como mucho 5 al día (`MAX_DIA`), 2 por tipo (`MAX_POR_TIPO`: resultado, goles, córners, faltas, tiros), 1 de jugador (`MAX_JUGADOR_DIA`), máximo 2 por partido y nunca dos de la misma familia (`correlacion`); mínimo 4 (`MINIMO`) rellenando con los siguientes mejores, con Stake 2/10 y sin etiqueta. Desde el 15/12 lo de menos de 1,40 no sale (no hay dobles).
- Copias de tipsters: `copiar_tipsters.filtro_copia` → si no pasan `evaluar`, quedan con `requiere_ok` y el aviso «🧐 Copia que NO pasa nuestro filtro…».
- Jugadores: el post espera desde 70 minutos antes del partido, sale si es titular y, si no lo es o no hay alineación a 10 minutos del partido, no sale.
- `bot.mercado_prohibido`: una escalera o pick suelto de una sola selección (ids `-pick-`, `-escalera`, `-escalera-r…`) puede llevar los mercados «solo para pick» (gol en la 1ª parte +0,5, +2,5 goles si pasa el listón); el resto de prohibidos no sale.

Código literal actual:
```python
# --- sistema_picks.py:22 ---
LISTON = 0.75   # 11/12 13:24 (Marcos: «más de un 75 % yo creo que está bien»); la orden decía 78

# --- sistema_picks.py:23 ---
VENTAJA = 0.05

# --- sistema_picks.py:24 ---
LISTON_DURO = 0.78   # 11/12 21:42 (Marcos): antes 82

# --- sistema_picks.py:25 ---
VENTAJA_DURA = 0.08

# --- sistema_picks.py:26 ---
CUOTA = (1.40, 1.90)   # 15/12 (Marcos: «muchas dobles… centrarnos en cuotas entre 1,40 y 1,80 o 90»): sueltos, sin dobles

# --- sistema_picks.py:27 ---
MAX_DIA = 5             # 11/12 21:42 (Marcos: «con 4 o 5 me vale»)

# --- sistema_picks.py:28 ---
MAX_POR_TIPO = 2        # variedad: como mucho 2 del mismo tipo al día

# --- sistema_picks.py:29 ---
LISTON_JUGADOR = 0.85   # 13/12 (Marcos: «arréglalo todo»): el finde, equipos 10/10 y jugadores 1/4

# --- sistema_picks.py:30 ---
MAX_JUGADOR_DIA = 1     # 13/12: como mucho un pick de jugador al día

# --- sistema_picks.py:35 ---
def clase(mercado, opcion):
    """'prohibido' | 'duro' (listón 82 % y ventaja 8) | 'normal'."""
    m, o = str(mercado), str(opcion)
    if m == "Both Teams Score" and o == "Yes":
        return "normal"        # 11/12 21:42: ambos marcan sí, vuelve
    if "First Half" in m and o == "Over 0.5":
        return "normal"        # 11/12 21:42: gol en la 1.ª parte, vuelve
    if (m == "Both Teams Score" or "Both Teams" in m or o.startswith("Under") or "First Half" in m
            or "1st Half" in m or "Half Time" in m or "HT" == m or "Card" in m or "Saves" in m or o in ("No",)):
        return "prohibido"
    if "Player" in m:          # faltas 4/10 y remates 4/12 en el histórico del canal
        return "duro"
    if m == "Goals Over/Under" and o.startswith("Over"):
        try:
            if float(o.split()[1]) >= 2.5:
                return "duro"
        except (IndexError, ValueError):
            pass
    return "normal"

# --- sistema_picks.py:56 ---
def familia(mercado, opcion=""):
    """Para la correlación: dos picks del mismo partido no pueden ser de la misma familia."""
    m = str(mercado)
    if "Player" in m:
        return "jugador:faltas" if "Foul" in m else "jugador:tiros"
    if m in ("Goals Over/Under", "Total - Home", "Total - Away", "Both Teams Score") or m.startswith("Goals"):
        return "goles"
    if m in ("Match Winner", "Double Chance", "To Win Either Half", "Asian Handicap", "Win Both Halves"):
        return "resultado"
    if "Corner" in m:
        return "corners"
    if "Shot" in m:
        return "tiros"
    return m

# --- sistema_picks.py:93 ---
def prob_bot(p):
    """La fuerza de picks_datos con la penalización de muestra de la orden (§5): con menos de 10 partidos −5 puntos,
    con menos de 8 −10. Así un 7/7 de un jugador (85 %) baja a 75 % y no pasa solo por tener pocos partidos."""
    f = float(p.get("fuerza") or p.get("prob_aprendida") or 0)
    n = muestra(p.get("detalle"))
    if n is not None and n < 6:   # 11/12 21:42: solo castiga con menos de 6 partidos
        f -= 0.05
    return round(f, 3)

# --- sistema_picks.py:103 ---
def evaluar(sel, cuota, prob=None):
    """{'ok', 'motivo', 'prob', 'ventaja', 'clase'} de una selección con su cuota de bet365."""
    try:
        _, m, o = str(sel).split("|", 2)
    except ValueError:
        return {"ok": False, "motivo": "selección mal escrita", "prob": None, "ventaja": None, "clase": None}
    cl = clase(m, o)
    res = {"ok": False, "motivo": "", "prob": prob, "ventaja": None, "clase": cl}
    if cl == "prohibido":
        res["motivo"] = f"mercado fuera por la orden del 11/12 ({m} {o})"
        return res
    try:
        c = float(cuota)
    except (TypeError, ValueError):
        res["motivo"] = "sin cuota"
        return res
    if not (CUOTA[0] <= c <= CUOTA[1]):
        res["motivo"] = f"cuota {c} fuera de {CUOTA[0]}-{CUOTA[1]}"
        return res
    if prob is None:
        prob = prob_de_sel(sel)
        res["prob"] = prob
    if prob is None:
        res["motivo"] = "sin datos para estimar la probabilidad"
        return res
    ventaja = round(prob - 1 / c, 3)
    res["ventaja"] = ventaja
    lis, ven = (LISTON_DURO, VENTAJA_DURA) if cl == "duro" else (LISTON, VENTAJA)
    if "Player" in m:
        lis = max(lis, LISTON_JUGADOR)
    if prob < lis:
        res["motivo"] = f"probabilidad {prob:.0%} < {lis:.0%}"
    elif ventaja < ven:
        res["motivo"] = f"ventaja {ventaja:+.0%} < {ven:.0%}"
    else:
        res["ok"] = True
    return res

# --- sistema_picks.py:208 ---
# 11/12 13:20 (Marcos: «cambia lo de la orden para que mínimo sean 2-3 cada día y más los fines de semana»).
# Mínimo de picks sueltos en Telegram (los del bot + los puestos a mano; la escalera no cuenta): entre semana 3, sábado
# y domingo 5. Primero salen los que pasan el listón; si no llegan, se completa con los siguientes mejores (nunca
# prohibidos, con cuota 1,35-1,80 y sin chocar por partido), marcados como «menor confianza».
MINIMO = {"semana": 4, "finde": 4}   # 11/12 21:42: 4-5 al día

# --- sistema_picks.py:212 ---
def minimo_dia(dia):
    return MINIMO["finde"] if datetime.fromisoformat(dia).weekday() >= 5 else MINIMO["semana"]

# --- sistema_picks.py:216 ---
def plan_dia(dia, posts, ya_sels=(), n_manuales=0):
    """posts: los picks del bot de ese día (sin publicar). → {id: ("sale"|"menor", None) o ("no", motivo)}.
    ya_sels: selecciones ya publicadas hoy en Telegram; n_manuales: picks sueltos de ese día puestos a mano."""
    evs = []
    for p in posts:
        ev = evaluar_post(p)
        evs.append((p, ev))
    plan, usadas = {}, list(ya_sels)
    tipos = {}
    def tipo(post):
        s = str((post.get("sel") or ["||"])[0]).split("|")
        return familia(s[1] if len(s) > 1 else "", s[2] if len(s) > 2 else "")
    porid = {p["id"]: p for p in posts}
    es_j = lambda post: any("Player" in str(s) for s in post.get("sel") or [])
    ya_jug = sum(1 for s in ya_sels if "Player" in str(s))
    def lleno(post):   # 11/12 21:42: máximo 5 al día y como mucho 2 del mismo tipo; 13/12: 1 de jugador al día
        hay = n_manuales + sum(1 for v in plan.values() if v[0] in ("sale", "menor")) - sum(1 for v in plan.values() if v[0] == "doble") / 2
        jugs = ya_jug + sum(1 for k, v in plan.items() if v[0] in ("sale", "menor") and k in porid and es_j(porid[k]))
        return hay >= MAX_DIA or tipos.get(tipo(post), 0) >= MAX_POR_TIPO or (es_j(post) and jugs >= MAX_JUGADOR_DIA)
    buenos = sorted([(p, e) for p, e in evs if e.get("ok")], key=lambda x: -(x[1].get("prob") or 0))
    for p, e in buenos:
        mot = correlacion(p, usadas) or ("ya hay 5 en el día, 2 de ese tipo o 1 de jugador" if lleno(p) else None)
        if mot:
            plan[p["id"]] = ("no", mot)
            continue
        plan[p["id"]] = ("sale", None)
        if _cuota(p) >= CUOTA_DOBLE:   # los de la doble no gastan tipo
            tipos[tipo(p)] = tipos.get(tipo(p), 0) + 1
        usadas += list(p.get("sel") or [])
    # 11/12 13:24: los buenos de menos de 1,40 van de dos en dos (doble); el que no tiene pareja no sale
    ok_posts = [p for p, _ in evs if plan.get(p["id"], ("",))[0] == "sale"]
    pares, solos = parejas(ok_posts)
    for a, b in pares:
        plan[a["id"]] = ("doble", b["id"])
        plan[b["id"]] = ("no", f"va en la doble con {a['id']}")
    for a in solos:
        plan[a["id"]] = ("no", "cuota de menos de 1,40 sin pareja buena para la doble")
    falta = minimo_dia(dia) - n_manuales - sum(1 for v in plan.values() if v[0] in ("sale", "doble"))
    resto = sorted([(p, e) for p, e in evs if not e.get("ok")], key=lambda x: -(x[1].get("prob") or 0))
    for p, e in resto:
        rellenable = (e.get("clase") != "prohibido" and e.get("prob") is not None and "cuota" not in (e.get("motivo") or "")
                      and _cuota(p) >= CUOTA_DOBLE)
        mot = correlacion(p, usadas) or ("ya hay 5 en el día, 2 de ese tipo o 1 de jugador" if lleno(p) else None)
        if falta > 0 and rellenable and not mot:
            plan[p["id"]] = ("menor", None)
            tipos[tipo(p)] = tipos.get(tipo(p), 0) + 1
            usadas += list(p.get("sel") or [])
            falta -= 1
        else:
            plan[p["id"]] = ("no", mot or e.get("motivo"))
    return plan

# --- sistema_picks.py:269 ---
def con_etiqueta(texto):
    """14/12 (Marcos: «¿cómo vas a poner "pick de menor confianza"? Tenemos que ser un canal de confianza; pon como
    mucho el stake»): ya no se escribe ninguna etiqueta. El pick de relleno sale con stake 2/10 y nada más."""
    texto = texto.replace(f"{ETIQUETA}\n\n", "").replace(ETIQUETA, "")
    if re.search(r"Stake \d+/10", texto):
        return re.sub(r"Stake \d+/10", "Stake 2/10", texto)
    return texto

# --- sistema_picks.py:281 ---
# 11/12 13:24 (Marcos: «si los picks son de cuota menos de 1,40, siempre junta 2. Pero también solo si los ves
# buenos»). Un pick bueno de menos de 1,40 nunca sale solo: se junta con otro bueno de menos de 1,40 de otro partido
# en una doble (que cuenta como un pick para el mínimo del día). Si no tiene pareja, no sale.
CUOTA_DOBLE = 1.40
```

```python
# --- bot.py:217 ---
def mercado_prohibido(post):
    """12/11 (Marcos: «no pueden haber estos errores, llevamos mucho ya»): un post NUESTRO (no copiado de un canal)
    con un mercado prohibido (más de 2,5 goles, 1ª parte, tarjetas totales, tiros del partido…) no sale nunca,
    lo haya hecho el bot o Claude a mano. Las copias de canales sí pueden («y más si lo dicen ellos»)."""
    pid = post.get("id", "")
    # 16/11 (Marcos: «más de 2,5 goles si lo ves muy probable»): el pick suelto de Telegram puede llevar los
    # mercados que solo valen para él (picks.solo_para_pick); el resto de prohibidos, no
    es_copia = post.get("origen") == "tipster" or "-tip-" in pid   # las copias de canales pueden con todo (12/11)
    # 13/12: la «doble» de Telegram (dos picks buenos de < 1,40, sistema del 11/12) cuenta como pick, no como combi
    # 14/12: la escalera es un pick suelto de Telegram más (sistema del 11/12): «más de 2,5» vale si pasa el listón
    # (la de Juventus–Monza se quedó sin salir a las 11:00 por esta regla vieja de combis)
    if ("-pick-" in pid and (len(post.get("sel") or []) == 1 or "-doble-" in pid)
            or (pid.endswith("-escalera") or "-escalera-r" in pid) and len(post.get("sel") or []) == 1) and not es_copia:   # 16/12: también la escalera repuesta (-escalera-r)
        from picks import excluido, solo_para_pick
        for s in post.get("sel") or []:
            partes = str(s).split("|")
            if len(partes) == 3 and excluido(partes[1], partes[2]) and not solo_para_pick(partes[1], partes[2]):
                return f"mercado prohibido en nuestros picks: {partes[1]} {partes[2]}"
        return None
    if post.get("origen") == "tipster" or "-tip-" in pid or "-boleto-" in pid or post.get("verde_de") or post.get("resultado") \
            or any(k in pid for k in ("verde", "rojo", "balance", "ganadores", "marcadores")):
        return None
    from picks import excluido
    porteros = [s for s in post.get("sel") or [] if es_paradas(str(s).split("|")[1] if "|" in str(s) else "")]
    for s in post.get("sel") or []:
        partes = str(s).split("|")
        if len(partes) == 3 and excluido(partes[1], partes[2]):
            if es_paradas(partes[1]):
                m = paradas_no(partes, len(porteros))
                if not m:
                    continue
                return f"paradas: {m}"
            return f"mercado prohibido en nuestras combis: {partes[1]} {partes[2]}"
    return None
```

## 3.3 Diferencias conocidas entre cómo elige Claude y cómo elige el bot

| Aspecto | Claude (a mano) | Bot |
|---|---|---|
| Datos de forma | StatsHub: últimos 10 **en casa del local y fuera del visitante** por separado, más lo que **concede el rival** en esa línea (p. ej. Fiorentina 3+ córners fuera 8/10 y Nápoles concede 3+ en casa 8/10) | `picks_datos`: últimos 10 de API-Football con los dos lados 7/10 o más (`fuerza`); mira Europa aparte y quién domina por la cuota del ganador, pero no separa bien casa/fuera en todos los mercados |
| Cuota | La mira en bet365 (Chrome de Marcos) o en StatsHub con el bookmaker bet365 | El feed de bet365 que trae API-Football (`datos/proximos/<fid>.json`), que **no tiene todas las líneas** (hoy faltaba «Fiorentina más de 2 córners») |
| Contexto | Bajas (getTeamNews), rotaciones de Copa, rival «matagigantes» (Arosa ganó 1-0 al Celta), nivel de liga | No lo mira en la escalera |
| Competición | Solo grandes salvo días flojos | Hasta hoy podía coger la Copa de Portugal; desde hoy, `ESCALERA_LIGAS` |
| Rango de la escalera | 1,80-2,20 (norma de hoy) | 1,80-2,20 desde las 11:21 de hoy |
| Hoy | Habría propuesto la Fiorentina 3+ córners | Eligió «Lourosa o empate» @1,80 (`fuerza` 0,858, «9/10 los dos») |

## 3.4 Archivos y funciones principales
- `escalera.py`: `main`, `elegir`, `elegir_pool`, `elegir_`, `elegir_pool_relajado`, `escalera_valida`, `ESCALERA_CUOTA`, `ESCALERA_LIGAS`, `resultado`.
- `picks_datos.py`: `candidatos(dia, lo, hi)`.
- `sistema_picks.py`: `evaluar`, `plan_dia`, `clase`, `familia`, `correlacion`, `con_etiqueta`, `parejas`/`texto_doble` (dobles, ya sin uso).
- `grandes_ligas.py`: `permitidas`, `liga_permitida`, `liga_de`.
- `bot.py`: `mercado_prohibido`.
- `publicar_telegram.py`: publicación en Telegram, `foto_de_marca`, `combi_no_pedida`, puerta `despues_de`, `resumen_incompleto`.
- `comprobar_post.py`: comprueba cada post contra las reglas antes de salir (`python3 comprobar_post.py <id>`).
- `copiar_tipsters.py`: `post_suelto`, `filtro_copia`.
- `avisos.py`: `sin_escalera_hoy`, `tiros_dudosos`.
- `hoy_telegram.py`: lista de lo publicado hoy en Telegram.
- `lector_canales.py`: `vigilar_borrados` (detecta lo que Marcos borra del canal).

---

# 4. Estado de la cola y control

## 4.1 Cola (`publicaciones/cola.json`): todos los items con fecha de hoy

| id | fecha/hora | redes (solo_en) | sel | cuota(s) | mensaje_id | enviado | requiere_ok | cancelado | borrado |
|---|---|---|---|---|---|---|---|---|---|
| `2026-12-15-balance-auto` | 2026-12-16T00:02 | ['telegram', 'threads'] | — | — | 888 | 2026-12-16T00:03 | — | no | no |
| `2026-12-16-pick-tip-1` | 2026-12-16T02:23 | todas | 1639883|Match Winner|Home | [1.7] | — | — | True | no | no |
| `2026-12-16-escalera-r` | 2026-12-16T11:12 | ['telegram'] | 1647901|Goals Over/Under First Half|Over 0.5 | [1.36] | 892 | 2026-12-16T11:14 | — | sí | sí |
| `2026-12-16-pick-claude-mctominay` | 2026-12-16T19:55 | ['telegram'] | 1639883|Home Player Shots|Scott McTominay - 3 | [1.4] | — | — | True | no | no |
| `2026-12-16-escalera-r2` | 2026-12-16T11:19 | ['telegram'] | 1639883|Away Corners Over/Under|Over 2.5 | [1.4] | 893 | 2026-12-16T11:19 | — | no | no |
| `2026-12-16-combi-larga-a` | 2026-12-16T11:30 | ['threads', 'instagram'] | — | — | — | — | — | no | no |

Textos completos y campos de cada uno:

### `2026-12-15-balance-auto`
```
📊 RESUMEN DEL MARTES 🍀

✅ 4 de 6 picks en verde

😤 Se nos escaparon:
🔸 Más de 3,5 goles en Zaragoza–Barcelona @1,57
Acabó Zaragoza 0-3 Barcelona.
🔸 Málaga marca 2 o más @1,91
Acabó Europa Fc 1-0 Málaga.

🔔 Mañana más. Activad las notificaciones 👀
```
Campos: {"id": "2026-12-15-balance-auto", "fecha": "2026-12-16T00:02", "foto": "publicaciones/media/2026-12-15-balance-auto.jpg", "origen": "bot", "directo": true, "facebook": "texto", "sin_instagram": true, "solo_en": ["telegram", "threads"], "enviado": "2026-12-16T00:03", "mensaje_id": 888, "redes": {"instagram": null, "instagram_reel": null, "instagram_story": null, "facebook": null, "threads": "17909542737355867"}}

### `2026-12-16-pick-tip-1`
```
Vamos con otro pick, familia 👇
📈 De las que hemos estudiado bien

🍀 Gana el Napoli @1,70

⚽ Napoli – Fiorentina · hoy 21:00
```
Campos: {"id": "2026-12-16-pick-tip-1", "fecha": "2026-12-16T02:23", "foto": null, "origen": "tipster", "directo": true, "forzar": true, "tipster_bueno": false, "sel": ["1639883|Match Winner|Home"], "cuotas": [1.7], "nota": "copiado de un tipster (Marcos 11/11: sí o sí, sin su nombre)", "requiere_ok": true, "aviso": "🧐 Copia que NO pasa nuestro filtro (sin datos para estimar la probabilidad). Solo sale si le das a Publicar."}

### `2026-12-16-escalera-r`
```
🪜 Reto escalera · Día 1/7

Ayer se nos escapó en el día 5 por un gol 🥲. Volvemos desde 20€ y con más ganas que nunca 💪

🏴󠁧󠁢󠁥󠁮󠁧󠁿 Crystal Palace – Sunderland · 20:30 (Copa de la Liga)
⚽ Gol en la 1ª parte

🔎 Por qué: el Palace ha tenido gol antes del descanso en 6 de sus últimos 8 en casa, y el Sunderland en 7 de sus últimos 8 fuera.

📈 Cuota @1,36
💶 20,00€ → 27,20€

🔔 Activad las notificaciones 👀
```
Campos: {"id": "2026-12-16-escalera-r", "fecha": "2026-12-16T11:12", "sel": ["1647901|Goals Over/Under First Half|Over 0.5"], "cuotas": [1.36], "foto": null, "origen": "analista", "directo": true, "solo_en": ["telegram"], "sin_instagram": true, "prob_estimada": 0.77, "repuesto_de": "2026-12-16-escalera", "nota": "16/12 11:12 Marcos: «sube lo que tengas que subir, pero ya»; la del bot (Lourosa) la borró él", "enviado": "2026-12-16T11:14", "mensaje_id": 892}

### `2026-12-16-pick-claude-mctominay`
```
Pick para la noche de Copa ⚽

🇮🇹 Nápoles – Fiorentina · 21:00 (Copa de Italia)

🍀 Scott McTominay (Nápoles): 3 o más remates @1,40

🔎 Por qué:
• McTominay ha hecho 3 o más remates en sus 10 últimos partidos de titular (14 de los últimos 15).
• El Nápoles tira 16 veces por partido en casa y la Fiorentina concede casi 16 fuera.

🧠 Stake 4/10
🔞 Juega con cabeza
```
Campos: {"origen": "claude", "directo": true, "solo_en": ["telegram"], "sin_instagram": true, "foto": null, "prob_estimada": 0.88, "id": "2026-12-16-pick-claude-mctominay", "fecha": "2026-12-16T19:55", "sel": ["1639883|Home Player Shots|Scott McTominay - 3"], "cuotas": [1.4], "nota": "16/12 11:14 Marcos: «sube lo que tengas que subir, pero ya»; cuota vista en bet365 (Chrome). Sale solo si es titular.", "requiere_ok": true, "aviso": "Esperando el OK de Marcos (16/12 11:22)"}

### `2026-12-16-escalera-r2`
```
🪜 Reto escalera · Día 1/7

Ayer se nos escapó en el día 5. Volvemos desde 20€ y con más ganas que nunca 💪

🇮🇹 Nápoles – Fiorentina · 21:00 (Copa de Italia)
🚩 La Fiorentina saca más de 2 córners

🔎 Por qué: la Fiorentina ha sacado 3 o más córners en 8 de sus últimos 10 partidos fuera, y al Nápoles le sacan 3 o más en 8 de sus últimos 10 en casa.

📈 Cuota @1,40
💶 20,00€ → 28,00€

🔔 Activad las notificaciones 👀
```
Campos: {"id": "2026-12-16-escalera-r2", "fecha": "2026-12-16T11:19", "sel": ["1639883|Away Corners Over/Under|Over 2.5"], "cuotas": [1.4], "foto": null, "origen": "analista", "directo": true, "solo_en": ["telegram"], "sin_instagram": true, "prob_estimada": 0.8, "repuesto_de": "2026-12-16-escalera-r", "nota": "16/12 11:18 Marcos: «sube esa, venga» (Fiorentina más de 2 córners @1,40)", "enviado": "2026-12-16T11:19", "mensaje_id": 893, "redes": {"threads": null, "instagram": null, "instagram_reel": null, "instagram_story": null, "facebook": null}}

### `2026-12-16-combi-larga-a`
```
🔥 COMBI LARGA DEL DÍA · 9 PARTIDOS 🔥

➡️ 🇪🇸 Girona — BTTS
➡️ 🇪🇸 Real Sociedad — Win
➡️ 🇪🇸 Granad. Tenerife — BTTS
➡️ ⚽ Paris Saint Germain — Over 2.5
➡️ ⚽ Roma — BTTS
➡️ ⚽ Køge — Over 2.5
➡️ 🇪🇸 Deportivo La Coruna — X2
➡️ 🇪🇸 Sant Andreu — Over 1.5
➡️ 🇮🇹 Napoli — X1

📈 Cuota @27,24
💶 10€ → 272€

🍀 ¿La pintamos de verde? 👀💚
```
Campos: {"id": "2026-12-16-combi-larga-a", "fecha": "2026-12-16T11:30", "foto": null, "origen": "bot", "directo": true, "solo_en": ["threads", "instagram"], "sel": [], "cuotas": [], "excepcion_cuota": "combi larga diaria (Marcos 15/11)", "nota": "patas: 1654367|Both Teams Score|Yes · 1654368|Match Winner|Away · 1573635|Both Teams Score|Yes · 1638329|Goals Over/Under|Over 2.5 · 1638290|Both Teams Score|Yes · 1638314|Goals Over/Under|Over 2.5 · 1654371|Double Chance|Draw/Away · 1654373|Goals Over/Under|Over 1.5 · 1639883|Double Chance|Home/Draw", "redes": {"instagram_reel": null, "instagram_story": null, "facebook": null, "threads": "17992298027881309", "instagram": "18120378341011116"}}

`2026-12-16-combi-larga-a` es de Threads e Instagram (no Telegram) y ya salió en las dos redes (ids de red en el campo `redes`).

## 4.2 Posts automáticos de hoy (`publicaciones/auto.json`) y su estado

| id | fecha | sel (1ª) | cuotas | estado en enviados.json |
|---|---|---|---|---|
| `2026-12-16-loca-th-noche-2100-x100` | 2026-12-15T21:00 | 1638298|Home Corners Over/Under|Over 2.5 | [1.62, 1.67, 1.73, 1.53, 1.67, 1.67, 1.57] | sin registro en enviados (Threads/IG o pendiente) |
| `2026-12-16-loca-th-noche-2130-picks` | 2026-12-15T21:30 | 1648194|To Score In Both Halves By Teams|Away | [1.44, 1.62, 1.53, 1.62, 1.5, 1.53, 1.5, 1.4, 1.57, 1.53] | sin registro en enviados (Threads/IG o pendiente) |
| `2026-12-16-loca-th-noche-2200-duelo` | 2026-12-15T22:00 | 1647902|Home Player Shots|Florian Wirtz - 2 | [1.4, 1.53] | sin registro en enviados (Threads/IG o pendiente) |
| `2026-12-16-loca-th-noche-2230-x50` | 2026-12-15T22:30 | 1638290|Goals Over/Under - Second Half|Over 1.5 | [1.62, 1.53, 1.83, 1.67, 1.62, 1.57, 1.53] | sin registro en enviados (Threads/IG o pendiente) |
| `2026-12-16-loca-th-noche-2330-tapados` | 2026-12-15T23:30 | 1638307|Double Chance|Home/Draw | [3.0, 2.5, 2.1, 1.91] | sin registro en enviados (Threads/IG o pendiente) |
| `2026-12-16-loca-th-0040-picks` | 2026-12-16T00:40 | 1648194|To Score In Both Halves By Teams|Away | [1.44, 1.62, 1.53, 1.62, 1.53, 1.62, 1.5, 1.4, 1.53] | sin registro en enviados (Threads/IG o pendiente) |
| `2026-12-16-loca-th-0100-x50` | 2026-12-16T01:00 | 1638290|Goals Over/Under - Second Half|Over 1.5 | [1.62, 1.73, 1.67, 1.67, 1.5, 1.82, 1.91, 1.83] | sin registro en enviados (Threads/IG o pendiente) |
| `2026-12-16-loca-th-0300-tapados` | 2026-12-16T03:00 | 1638307|Double Chance|Home/Draw | [3.0, 2.38, 2.1, 1.91] | sin registro en enviados (Threads/IG o pendiente) |
| `2026-12-16-loca-th-0400-x500` | 2026-12-16T04:00 | 1638307|To Score In Both Halves By Teams|Away | [1.83, 2.4, 2.5, 2.2, 2.25, 1.83, 2.4] | sin registro en enviados (Threads/IG o pendiente) |
| `2026-12-16-loca-th-0500-lista-corners` | 2026-12-16T05:00 | 1648194|Away Corners Over/Under|Over 6.5 | [1.73, 1.73, 1.85, 1.62, 1.82, 1.9] | sin registro en enviados (Threads/IG o pendiente) |
| `2026-12-16-loca-th-0600-reto` | 2026-12-16T06:00 | 1638314|Match Winner|Home | [2.35, 2.62, 2.2, 2.5, 2.25, 2.62, 2.4] | sin registro en enviados (Threads/IG o pendiente) |
| `2026-12-16-ganadores-champions-fem` | 2026-12-16T09:00 | 1638307|Match Winner|Away | [1.36, 1.45, 1.04, 1.02, 1.08, 1.36, 1.48, 1.36] | sin registro en enviados (Threads/IG o pendiente) |
| `2026-12-16-loca-th-0920-x50` | 2026-12-16T09:20 | 1638307|Corners Over Under|Over 9.5 | [1.85, 3.5, 1.62, 2.5, 1.53, 2.25] | sin registro en enviados (Threads/IG o pendiente) |
| `2026-12-16-loca-th-0940-tapados` | 2026-12-16T09:40 | 1638290|Double Chance|Home/Draw | [3.0, 3.0, 2.1] | sin registro en enviados (Threads/IG o pendiente) |
| `2026-12-16-loca-th-1000-lista-corners` | 2026-12-16T10:00 | 1648194|Away Corners Over/Under|Over 6.5 | [1.73, 1.73, 1.85, 1.83, 1.82, 1.9] | sin registro en enviados (Threads/IG o pendiente) |
| `2026-12-16-pick-seguro` | 2026-12-16T10:30 | 1638316|Goals Over/Under First Half|Under 2.5 | [1.4] | caducada: no pasa el listón: mercado fuera por la orden del 11/12 (Goals Over/Under First Half Under 2.5) |
| `2026-12-16-ganadores-resto` | 2026-12-16T10:30 | 1648194|Match Winner|Away | [1.14, 1.11, 1.7, 1.07, 1.09] | sin registro en enviados (Threads/IG o pendiente) |
| `2026-12-16-escalera` | 2026-12-16T11:00 | 1651283|Double Chance|Draw/Away | [1.8] | enviado 2026-12-16T11:00 msg 890 |
| `2026-12-16-loca-th-1100-x1000` | 2026-12-16T11:00 | 1638320|Both Teams Score|Yes | [2.2, 2.0, 3.25, 2.0, 2.75, 2.5, 2.62, 2.88] | sin registro en enviados (Threads/IG o pendiente) |
| `2026-12-16-loca-th-1140-lista-corners` | 2026-12-16T11:40 | 1638307|Away Corners Over/Under|Over 5.5 | [1.73, 1.85, 1.83, 1.82, 1.9] | sin registro en enviados (Threads/IG o pendiente) |
| `2026-12-16-pick-seguro-3` | 2026-12-16T12:30 | 1638329|Total - Away|Over 0.5 | [1.53] | caducada: no pasa el listón: ya hay 5 en el día, 2 de ese tipo o 1 de jugador |
| `2026-12-16-loca-th-1240-x100` | 2026-12-16T12:40 | 1638307|Corners Over Under|Over 9.5 | [1.85, 3.5, 2.25, 2.75, 1.53, 2.4] | sin registro en enviados (Threads/IG o pendiente) |
| `2026-12-16-pick-seguro-4` | 2026-12-16T13:30 | 1654366|Home Corners Over/Under|Under 6.5 | [1.67] | caducada: no pasa el listón: mercado fuera por la orden del 11/12 (Home Corners Over/Under Under 6.5) |
| `2026-12-16-combi-tres` | 2026-12-16T13:30 | 1638336|Total - Home|Over 0.5 | [1.53, 1.5, 1.62, 1.7] | sin registro en enviados (Threads/IG o pendiente) |
| `2026-12-16-pick-seguro-5` | 2026-12-16T15:00 | 1654373|To Win Either Half|Away | [1.44] | caducada: no pasa el listón: sin datos para estimar la probabilidad |
| `2026-12-16-pick-seguro-2` | 2026-12-16T18:00 | 1638316|Goals Over/Under First Half|Under 2.5 | [1.4] | caducada: no pasa el listón: mercado fuera por la orden del 11/12 (Goals Over/Under First Half Under 2.5) |
| `2026-12-16-combi-partido-1638314` | 2026-12-16T20:00 | 1638314|Goals Over/Under - Second Half|Over 1.5 | [1.67, 1.37, 1.5, 1.4] | sin registro en enviados (Threads/IG o pendiente) |
| `2026-12-16-loca-th-1120-x100` | 2026-12-16T11:20 | 1638290|Goals Over/Under - Second Half|Over 1.5 | [1.62, 1.85, 1.67, 1.62, 2.2, 1.62, 1.8, 1.91] | sin registro en enviados (Threads/IG o pendiente) |
| `2026-12-16-loca-th-1200-picks` | 2026-12-16T12:00 | 1648194|To Score In Both Halves By Teams|Away | [1.44, 1.62, 1.57, 1.4, 1.62, 1.53, 1.62, 1.5, 1.36, 1.4, 1.5, 1.5] | sin registro en enviados (Threads/IG o pendiente) |
| `2026-12-16-loca-th-1220-x50` | 2026-12-16T12:20 | 1638290|Goals Over/Under - Second Half|Over 1.5 | [1.62, 1.4, 1.83, 1.73, 1.62, 1.53, 1.5] | sin registro en enviados (Threads/IG o pendiente) |
| `2026-12-16-loca-th-1400-tapados` | 2026-12-16T14:00 | 1638307|Double Chance|Home/Draw | [3.0, 2.62, 2.1, 1.91] | sin registro en enviados (Threads/IG o pendiente) |
| `2026-12-16-loca-th-1420-x500` | 2026-12-16T14:20 | 1638314|Corners Over Under|Over 9.5 | [1.85, 2.35, 2.2, 1.83, 2.62, 2.1, 1.83, 1.83, 2.25] | sin registro en enviados (Threads/IG o pendiente) |
| `2026-12-16-loca-th-1440-lista-corners` | 2026-12-16T14:40 | 1648194|Away Corners Over/Under|Over 6.5 | [1.73, 1.73, 1.85, 1.62, 1.82, 1.83] | sin registro en enviados (Threads/IG o pendiente) |
| `2026-12-16-loca-th-1500-reto` | 2026-12-16T15:00 | 1638314|Match Winner|Home | [2.35, 2.2, 2.0, 2.2, 2.5, 2.62, 2.38, 2.25] | sin registro en enviados (Threads/IG o pendiente) |
| `2026-12-16-loca-th-1520-picks` | 2026-12-16T15:20 | 1648194|To Score In Both Halves By Teams|Away | [1.4, 1.5, 1.53, 1.4, 1.5] | sin registro en enviados (Threads/IG o pendiente) |
| `2026-12-16-loca-th-1540-x100` | 2026-12-16T15:40 | 1638307|Corners Over Under|Over 9.5 | [1.83, 2.2, 1.73, 1.82, 1.67, 1.83, 2.38] | sin registro en enviados (Threads/IG o pendiente) |
| `2026-12-16-loca-th-1620-x50` | 2026-12-16T16:20 | 1638307|Away Corners Over/Under|Over 5.5 | [1.73, 2.35, 1.82, 2.5, 2.25] | sin registro en enviados (Threads/IG o pendiente) |
| `2026-12-16-loca-th-1640-lista-corners` | 2026-12-16T16:40 | 1648194|Away Corners Over/Under|Over 6.5 | [1.73, 1.73, 1.83, 1.82, 1.83] | sin registro en enviados (Threads/IG o pendiente) |
| `2026-12-16-loca-th-1700-x500` | 2026-12-16T17:00 | 1638290|Double Chance|Home/Draw | [3.0, 2.0, 3.25, 1.82, 2.5, 2.62, 2.38] | sin registro en enviados (Threads/IG o pendiente) |
| `2026-12-16-loca-th-1720-x1000` | 2026-12-16T17:20 | 1638307|To Win Either Half|Home | [3.5, 2.0, 3.4, 2.2, 3.2, 2.62, 2.88] | sin registro en enviados (Threads/IG o pendiente) |
| `2026-12-16-loca-th-1740-x100` | 2026-12-16T17:40 | 1638307|Home Corners Over/Under|Over 3.5 | [1.91, 3.25, 3.0, 1.91, 2.62] | sin registro en enviados (Threads/IG o pendiente) |
| `2026-12-16-loca-th-1800-x50` | 2026-12-16T18:00 | 1648194|Away Corners Over/Under|Over 6.5 | [1.73, 3.5, 1.82, 3.0, 2.62] | sin registro en enviados (Threads/IG o pendiente) |
| `2026-12-16-loca-th-1840-x500` | 2026-12-16T18:40 | 1638290|Double Chance|Home/Draw | [3.0, 2.1, 3.25, 1.91, 3.2, 2.62] | sin registro en enviados (Threads/IG o pendiente) |
| `2026-12-16-loca-th-1900-reto` | 2026-12-16T19:00 | 1638290|Double Chance|Home/Draw | [3.0, 2.1, 3.0, 3.5, 2.0, 2.88, 3.75] | sin registro en enviados (Threads/IG o pendiente) |
| `2026-12-16-loca-th-1920-x100` | 2026-12-16T19:20 | 1638290|To Win Either Half|Home | [3.5, 3.5, 1.83, 3.4, 1.91] | sin registro en enviados (Threads/IG o pendiente) |
| `2026-12-16-loca-th-2020-x50` | 2026-12-16T20:20 | 1638307|Corners Over Under|Over 9.5 | [1.83, 2.0, 3.25, 3.25] | sin registro en enviados (Threads/IG o pendiente) |
| `2026-12-16-loca-th-2040-x500` | 2026-12-16T20:40 | 1638290|To Win Either Half|Home | [3.5, 3.5, 1.83, 3.25, 1.91, 3.0] | sin registro en enviados (Threads/IG o pendiente) |
| `2026-12-16-loca-th-1300-x100` | 2026-12-16T13:00 | 1638290|Goals Over/Under - Second Half|Over 1.5 | [1.62, 1.73, 1.67, 1.73, 1.83, 1.62, 1.82, 1.8] | sin registro en enviados (Threads/IG o pendiente) |
| `2026-12-16-loca-th-1600-picks` | 2026-12-16T16:00 | 1648194|To Score In Both Halves By Teams|Away | [1.4, 1.62, 1.53, 1.5, 1.62, 1.53, 1.62, 1.5, 1.4, 1.4, 1.5, 1.5] | sin registro en enviados (Threads/IG o pendiente) |
| `2026-12-16-loca-th-1820-x50` | 2026-12-16T18:20 | 1648194|Away Corners Over/Under|Over 6.5 | [1.73, 1.62, 1.5, 2.2, 1.62, 1.67, 1.5] | sin registro en enviados (Threads/IG o pendiente) |
| `2026-12-16-loca-th-1940-x100` | 2026-12-16T19:40 | 1638290|Goals Over/Under - Second Half|Over 1.5 | [1.62, 1.73, 1.67, 1.73, 1.67, 1.83, 1.91] | sin registro en enviados (Threads/IG o pendiente) |

## 4.3 `publicaciones/enviados.json` (entradas de hoy)
```json
{
  "2026-12-16-pick-seguro-2": {
    "caducada": "no pasa el listón: mercado fuera por la orden del 11/12 (Goals Over/Under First Half Under 2.5)"
  },
  "2026-12-16-pick-seguro": {
    "caducada": "no pasa el listón: mercado fuera por la orden del 11/12 (Goals Over/Under First Half Under 2.5)"
  },
  "2026-12-16-pick-seguro-4": {
    "caducada": "no pasa el listón: mercado fuera por la orden del 11/12 (Home Corners Over/Under Under 6.5)"
  },
  "2026-12-16-pick-seguro-3": {
    "caducada": "no pasa el listón: ya hay 5 en el día, 2 de ese tipo o 1 de jugador"
  },
  "2026-12-16-pick-seguro-5": {
    "caducada": "no pasa el listón: sin datos para estimar la probabilidad"
  },
  "2026-12-16-escalera": {
    "enviado": "2026-12-16T11:00",
    "mensaje_id": 890
  }
}
```

## 4.4 `publicaciones/control.json` (lo relevante de hoy)
```json
{
  "pausa": false,
  "cancelados": [
    "2026-12-16-escalera",
    "2026-12-16-escalera-r"
  ],
  "textos": {},
  "avisados": [
    "2026-12-16-loca-th-noche-2100-x100",
    "2026-12-16-pick-tip-1",
    "2026-12-16-loca-th-0940-tapados",
    "2026-12-16-loca-th-1000-lista-corners",
    "2026-12-16-ganadores-resto",
    "2026-12-16-escalera",
    "2026-12-16-loca-th-1100-x1000",
    "2026-12-16-loca-th-1120-x100",
    "2026-12-16-loca-th-1140-lista-corners",
    "2026-12-16-loca-th-1200-picks",
    "2026-12-16-pick-claude-mctominay",
    "2026-12-16-loca-th-1220-x50"
  ],
  "partidos_fuera": [],
  "por_aprobar": {},
  "aprobados": {},
  "cuota_dada": {},
  "x_extra": true,
  "nota_resumen": {}
}
```
- `cancelados` de hoy: `2026-12-16-escalera` (Lourosa) y `2026-12-16-escalera-r` (Palace).
- `avisados`: posts de los que ya se avisó al privado de Marcos.
- `pausa`: false (el bot publica).

## 4.5 `publicaciones/borrados.json` (de hoy)
```json
[
  "2026-12-16-escalera",
  "2026-12-16-escalera-r"
]
```

## 4.6 `datos/escalera.json`: escalón actual
```json
{
  "dia": "2026-12-16",
  "escalon": 1,
  "stake": 20.0,
  "cuota": 1.4,
  "picks": [
    {
      "partido_id": 1639883,
      "fecha": "2026-12-16T21:00",
      "competicion": "Copa de Italia",
      "local": "Napoli",
      "visitante": "Fiorentina",
      "mercado": "Away Corners Over/Under",
      "opcion": "Over 2.5",
      "cuota": 1.4,
      "texto": "La Fiorentina saca 3 o más córners",
      "tipo": "córners",
      "manual": true,
      "detalle": "Fiorentina 3+ córners fuera 8/10; el Nápoles concede 3+ en 8/10"
    }
  ],
  "hora": null,
  "nota": "16/12 11:18 Marcos: «sube esa» (Fiorentina más de 2 córners @1,40 en bet365)"
}
```
Escalón anterior (resumido):
```json
{
  "dia": "2026-12-15",
  "escalon": 5,
  "stake": 192.99,
  "cuota": 1.57,
  "resultado": "roja",
  "pick": [
    "Más de 3,5 goles en Zaragoza–Barcelona"
  ]
}
```
Últimos 3 del historial (resumidos):
```json
[
  {
    "dia": "2026-12-13",
    "escalon": 3,
    "stake": 66.8,
    "cuota": 1.73,
    "resultado": "verde",
    "pick": [
      "Torino saca 3 o más córners"
    ]
  },
  {
    "dia": "2026-12-14",
    "escalon": 4,
    "stake": 115.56,
    "cuota": 1.67,
    "resultado": "verde",
    "pick": [
      "Más de 2,5 goles en Juventus–Monza"
    ]
  },
  {
    "dia": "2026-12-15",
    "escalon": 5,
    "stake": 192.99,
    "cuota": 1.57,
    "resultado": "roja",
    "pick": [
      "Más de 3,5 goles en Zaragoza–Barcelona"
    ]
  }
]
```

## 4.7 Items con `requiere_ok`
- `2026-12-16-pick-claude-mctominay` (aviso: «Esperando el OK de Marcos (16/12 11:22)»).
- `2026-12-16-pick-tip-1` (aviso: «🧐 Copia que NO pasa nuestro filtro (sin datos para estimar la probabilidad). Solo sale si le das a Publicar.»).

---

# 5. Publicaciones de hoy en el canal (escalera y picks)

| msg | hora | contenido | foto | estado | origen |
|---|---|---|---|---|---|
| 888 | 00:03 | Resumen del martes: 4 de 6 en verde | sí | activo | bot |
| 890 | 11:00 | 🪜 Escalera día 1/7: «Lusitânia Lourosa o empate» @1,80 (Copa de Portugal), 20 € → 36 € | sí (marca) | **borrado** por Marcos; cancelado y en borrados | bot automático |
| 892 | 11:14 | 🪜 Escalera día 1/7: «Gol en la 1ª parte» Crystal Palace–Sunderland 20:30 @1,36, 20 € → 27,20 € | **no** | **borrado** por Marcos (detectado 11:20); cancelado y en borrados | Claude (repost a mano) |
| 893 | 11:19 | 🪜 Escalera día 1/7: «La Fiorentina saca más de 2 córners» Nápoles–Fiorentina 21:00 @1,40, 20 € → 28 € | **sí** (marca) | **activo** | Claude (repost a mano, por orden de Marcos) |

Picks del canal publicados hoy: **ninguno** (a las 11:35). Los 5 del bot caducaron por el filtro (`enviados.json`):
- `pick-seguro` y `pick-seguro-2`: «mercado fuera por la orden del 11/12 (Goals Over/Under First Half Under 2.5)».
- `pick-seguro-3`: «ya hay 5 en el día, 2 de ese tipo o 1 de jugador».
- `pick-seguro-4`: «mercado fuera por la orden del 11/12 (Home Corners Over/Under Under 6.5)».
- `pick-seguro-5`: «sin datos para estimar la probabilidad».

`python3 hoy_telegram.py` a las 11:35 cuenta solo los posts de picks/escalera con `mensaje_id` y sin borrar: la escalera 893.

---

# 6. Picks propuestos hoy (no subidos)

Todas las cuotas son de **bet365**, comprobadas por Claude esta mañana (en el Chrome de Marcos o en StatsHub con bookmaker bet365).

| # | Pick | Partido · hora | Cuota bet365 | Datos | Riesgo | Estado |
|---|---|---|---|---|---|---|
| 1 | Más de 2,5 goles | Reus FC Reddis–Real Sociedad · 19:00 (Copa del Rey) | @1,45 | Real Sociedad: 3+ goles en el partido en 9 de sus 10 últimos fuera; ha marcado en los 10 (media de 4,5 goles) | Rotaciones de Copa; el Reus es de categoría inferior | Propuesto, sin OK |
| 2 | Gana el Castellón | Castellón–Albacete · 19:00 (Copa del Rey) | @1,53 | 10 sin perder en casa (7 ganados, 3 empates), encaja 0,3 por partido; ganó 2-0 al Albacete en casa el 06/09 | Rotaciones de Copa | Propuesto, sin OK |
| 3 | Scott McTominay 3+ remates | Nápoles–Fiorentina · 21:00 (Copa de Italia) | @1,40 | 10 de 10 de titular; 14 de 15 | Solo si es titular | **En cola con requiere_ok** (19:55) |
| 4 | Florian Wirtz 1+ remate a puerta | Liverpool–Bournemouth · 21:00 (Copa de la Liga) | @1,44 | 10 de 10 de titular (11 de 15) | Solo si es titular; solo 1 de jugador al día (3 o 4) | Propuesto, sin OK |
| — | La Fiorentina saca más de 2 córners | Nápoles–Fiorentina · 21:00 | @1,40 (línea que vio Marcos) | Fiorentina fuera 3+ en 8 de 10; Nápoles concede 3+ en casa 8 de 10 | — | **Publicado como escalera** (893) |

Descartados y por qué:

| Pick | Cuota bet365 | Motivo |
|---|---|---|
| Gol en la 1ª parte Palace–Sunderland | @1,36 | Por debajo de 1,40 (se publicó por error como escalera, 892, borrado) |
| Fiorentina 4+ córners | @1,90 | Fuera 5 de 10 |
| Liverpool 6+ córners | @1,72 | Liverpool en casa 7/10, pero el Bournemouth concede 6+ en 2/10 |
| Bournemouth 5+ córners | @1,90 | Flojo (5+ concede el Liverpool 3/10) |
| Más de 3,5 goles Arosa–Atlético | @1,80 | El Arosa ganó 1-0 al Celta en la ronda anterior; dato corto |
| Atlético marca 3+ en Arosa | @1,53 | Mismo motivo |
| PSG–Mamelodi (más de 3,5 / PSG 3+) | @1,80 / @1,50 | El Mamelodi encaja 0,6 por partido y lleva 10 sin perder; PSG 3+ solo 3 de 10 |
| Gana el Osasuna en Majadahonda | @1,70 | Osasuna fuera 3G-1E-6P en los últimos 10 |
| Faltas de jugador (Canvot, Hume, Khoza…) | @1,13-1,36 | Todas por debajo de 1,40 |
| Marca el Palace | @1,25 | Por debajo de 1,40 |
| Copia «Gana el Napoli @1,70» | @1,70 | El Nápoles gana en casa 5 de 10; no pasa el filtro |

---

# 7. Fuentes de datos y cuotas

- **Estadísticas**:
  - API-Football (lo usa el bot: `datos/proximos/<fid>.json`, `datos/calendario_<liga>.json`, resultados y alineaciones). Fallo conocido: no apunta los tiros bloqueados a los jugadores → `datos/correcciones.json` + `picks.tiro_dudoso`.
  - StatsHub (MCP, lo usa Claude): getTeamPerformance con venue y half, getTeamPropScreener, getPropScreener, getPlayerStats, getTeamNews, getMatchOdds con bookmaker Bet365, getFixturesByDate.
- **Cuotas de bet365**:
  - Bot: el feed de bet365 que trae API-Football dentro de `datos/proximos/<fid>.json` (`cuotas`, `cuotas_hora`).
  - Claude: StatsHub `getMatchOdds` con `bookmakers: ["Bet365"]`, o mirando bet365.es en el Chrome de Marcos (extensión de Claude), solo lectura.
- **Limitaciones conocidas**:
  - bet365.es en el navegador interno de Claude solo carga la portada: el buscador y las páginas de partidos salen vacías (también en vista de móvil). En el Chrome de Marcos sí funciona, pero solo cuando Chrome está abierto con la extensión conectada (esta mañana no lo estaba hasta las 11:10).
  - El feed de bet365 del bot trae una sola línea por mercado de córners del equipo (hoy Fiorentina «Over 3.5»), no las alternativas («más de 2 córners» @1,40).
  - bet365 bloquea las conexiones automáticas: ni desde GitHub ni desde Oracle se puede leer bet365.es directamente.
  - StatsHub da BetMGM/Paddy Power para líneas que bet365 no tiene; esa cuota no vale para publicar.
  - GitHub Actions lanza los cron con retraso (publicación cada ~5-30 min; `.github/workflows`: «5,20,35,50 * * * *» y «*/30»).
  - X por Buffer: límite (429) desde el 24/11; no publica.
- **Última actualización de bet365 en el bot**: **16/12 06:55 (Madrid)** (`actualizado` 2026-12-16T05:55 UTC en `datos/proximos/1639883.json`, `1647901.json` y `1647902.json`).

---

# 8. Cambios realizados hoy en el código y las reglas

Desde anoche (15/12 23:40) hasta las 11:22 de hoy:

| Hora | Commit | Cambio | Test |
|---|---|---|---|
| 15/12 23:40 | `eb049b2a1f` | `sistema_picks.CUOTA = (1.40, 1.90)`: picks sueltos, sin dobles (lo de menos de 1,40 ya no sale). REGLAS: fila «Cuota» | `tests/test_cuotas_140_190_15dic.py`; actualizado `test_sistema_picks_11dic.py` |
| 16/12 11:03 | `4482c368be` | Cancelada la escalera del bot (Lourosa) en `control.json` (ya había salido: msg 890) | — |
| 11:04 | `ca4c10a783` | `borrados.json` += `2026-12-16-escalera` | — |
| 11:12 | `a7e59c851e` | Escalera repuesta a mano (Palace 1ª parte @1,36) en cola y `escalera.json`. `bot.mercado_prohibido` trata `-escalera-r` como la escalera | `tests/test_escalera_repuesta_16dic.py` |
| 11:13 | `4204f6a08c` | Pick McTominay 3+ remates @1,40 en cola (19:55) | — |
| 11:15 | `240669f1c1` | Cancelada la escalera `-escalera-r`. `escalera.py`: `ESCALERA_LIGAS`, `escalera_valida`, candidatos con el filtro de `sistema_picks.evaluar`; si la elegida no vale, no sale y avisa. REGLAS: fila «Escalera y enseñar antes (16/12)» | `tests/test_escalera_filtro_16dic.py` |
| 11:18 | `8ecf525a2b` | Escalera Fiorentina más de 2 córners @1,40 en cola y `escalera.json`. `publicar_telegram.foto_de_marca`: la escalera repuesta (`-escalera-r`, `-r2`…) lleva su foto | `FotoEscaleraRepuesta` en `test_escalera_repuesta_16dic.py` |
| 11:21 | `8df474d30f` | `escalera.ESCALERA_CUOTA = (1.80, 2.20)`; candidatos y `escalera_valida` con ese rango. REGLAS: escalera de 1,80 a 2,20, picks del canal de 1,40 a 1,80 | `test_escalera_filtro_16dic.py` actualizado |
| 11:21 | `2c77fb7ca3` | McTominay con `requiere_ok` | — |
| 11:20 (bot) | `899cd22643` | El bot apuntó solo `2026-12-16-escalera-r` en `borrados.json` (Marcos borró el 892) | — |

**Tests**: `timeout 300 python3 -m unittest discover -s tests` → **OK** (833+ tests, 1 saltado) y `node tests/test_panel.cjs` → OK («Títulos: sin mayúsculas.»), pasados a las 11:33.

Bitácora de estos días (`informes/bitacora/2026-12.md`), líneas literales:
```
- 15/12 20:00: Threads: formato nuevo «PICKS DE COMBILOCAS | DÍA» a lo Max (threads_locas.picks_max) en 3 de los 5 huecos de la «lista» (la peor: 272 vistas); los posts sin ticks llevan ➡️ en vez de ✅ (Marcos: «que no ponga ticks verdes en todas»). Test test_threads_picks_max_15dic.
- 15/12 23:30: hoy_telegram.py: lista todo lo publicado hoy en Telegram con su estado (mismas fuentes que el resumen, copias de tipsters incluidas). Claude lo usa siempre para «cómo vamos» (CLAUDE.md y REGLAS) tras olvidarse el Málaga (copia) en el resumen hablado.
- 15/12 23:40: copias de tipsters pasan por la orden (copiar_tipsters.filtro_copia): si no pasan, esperan «✅ Publicar» con el motivo; hoy_telegram.py lista las que esperan. Marcos: «sí… la del Málaga malísima».
- 15/12 23:45: sistema_picks.CUOTA 1,40-1,90 y fuera las dobles (lo de menos de 1,40 ya no sale). Marcos: «muchas dobles… cuotas entre 1,40 y 1,80 o 90». Test test_cuotas_140_190_15dic.
- 16/12 11:15: la escalera del bot (Lusitânia Lourosa o empate @1,80, Copa de Portugal) salió y Marcos la borró. Anoche se quedó sin meter en la cola la propuesta de Claude, porque esperaba su «sí». Repuesta a mano: gol en la 1.ª parte del Palace–Sunderland @1,36, cuota vista en bet365 por Chrome (la Fiorentina 3+ córners no existe en bet365: solo 4+ @1,90). bot.mercado_prohibido trata -escalera-r como la escalera. Test test_escalera_repuesta_16dic. PENDIENTE HOY: la escalera del bot, con el mismo filtro que los picks (competición, 1,40-1,90, casa/fuera); y lo que proponga Claude, a la cola en el momento.
- 16/12 11:20: la escalera repuesta (Palace 1.ª parte @1,36) salió a las 11:14 SIN foto y por debajo de @1,40; Marcos: «es una mierda… ¿por qué lo subes antes de preguntarme?». Cancelada en control.json para que no salga nada más de ella. escalera.py: la del bot solo de competiciones grandes (ESCALERA_LIGAS) y con el filtro de sistema_picks (@1,40-1,90, 75 %); si la elegida no pasa, no sale y avisa al privado. Test test_escalera_filtro_16dic. NORMA: Claude no sube nada a Telegram sin enseñárselo antes a Marcos (aunque diga «sube lo que tengas que subir»), y la escalera entre @1,40 y @1,80 (hasta @2 si las cuotas vienen bajas, no por costumbre).
- 16/12 11:19: escalera repuesta (Marcos: «sube esa, venga»): la Fiorentina saca más de 2 córners @1,40 en bet365 (Claude no había visto esa línea). publicar_telegram.foto_de_marca: la escalera repuesta (-escalera-r, -r2…) lleva también su foto (la del Palace salió sin ella). Test en test_escalera_repuesta_16dic.
- 16/12 11:22: escalera del bot de @1,80 a @2,20 (escalera.ESCALERA_CUOTA); los picks del canal, de 1,40 a 1,80. Marcos: «la gracia de la escalera es doblar y doblar». Test actualizado.
```

---

# 9. Estructura relevante del proyecto

| Función | Archivos |
|---|---|
| Cola | `publicaciones/cola.json` (a mano), `publicaciones/auto.json` (del bot), `publicaciones/enviados.json` (estado de los del bot), `publicaciones/control.json` (cancelados, aprobados, textos, avisados, pausa, por_aprobar), `publicaciones/borrados.json` |
| Escalera | `escalera.py` (elige y corrige), `datos/escalera.json` (escalón actual e historial), `plantillas.py` (texto del post), `publicaciones/media/marca/escalera.jpg` (foto), `avisos.py` (`sin_escalera_hoy`) |
| Publicación en Telegram | `publicar_telegram.py` (envía, fotos, puertas `despues_de`, `resumen_incompleto`, `combi_no_pedida`), `tarjeta_tg.py` (tarjeta del pick), `fotos.py`, `verdes_auto.py` (verdes cada 4 min), `resumen_dia.py`, `lector_canales.py` (borrados), `hoy_telegram.py` |
| Filtros de selección | `sistema_picks.py`, `picks_datos.py`, `picks.py` (`excluido`, `solo_para_pick`, `corregir_partido`, `tiro_dudoso`), `grandes_ligas.py`, `bot.py` (`mercado_prohibido`), `comprobar_post.py`, `copiar_tipsters.py` (`filtro_copia`), `combis_dia.py` |
| Datos | `datos/proximos/<fid>.json` (cuotas bet365 y partido), `datos/calendario_<liga>.json`, `datos/picks.json`, `datos/correcciones.json` |
| Reglas | `REGLAS.md` (manda), `CLAUDE.md`, `MANUAL_PROYECTO.md`, `docs_internos/ORDEN_SISTEMA_PICKS_11dic.md`; copia en el proyecto claude.ai `claude/REGLAS_NOVIEMBRE.md` |
| Tests | `tests/` (unittest, 833+), `tests/test_panel.cjs`; de hoy: `test_cuotas_140_190_15dic.py`, `test_escalera_repuesta_16dic.py`, `test_escalera_filtro_16dic.py` |
| Bitácora | `informes/bitacora/2026-12.md` |
| Automatización | `.github/workflows/*.yml` (GitHub Actions) |

---

# 10. Pendientes y próximos pasos previstos

1. **Hoy, en cuanto Marcos diga**: subir los picks que apruebe de la sección 6 (Reus–Real Sociedad +2,5, Castellón, McTominay o Wirtz) con su hora, explicación y `sel`, pasando `comprobar_post.py`.
2. **Meter en el bot la forma de elegir de Claude** (lo más importante): casa/fuera separados, lo que concede el rival en la misma línea, el mismo % para picks y escalera, cuota real de bet365. Antes de activarlo, enseñar a Marcos qué picks habría sacado hoy.
3. **Escalera automática de 1,80 a 2,20 con candidatos reales**: comprobar que `picks_datos.candidatos` encuentra cosas en ese rango (hoy no había nada sólido) y, si no hay, que el aviso de las 10:30 llegue con propuestas.
4. **Que la propuesta de escalera de Claude no se quede en una pregunta**: dejarla en la cola con `requiere_ok` en el momento, para que no salga la del bot por falta de respuesta.
5. **Líneas de bet365 que faltan en el feed** (p. ej. «más de 2 córners» del equipo): buscar si API-Football las trae en otro mercado; si no, que Claude las mire en bet365.
6. Pendientes anteriores sin cerrar:
   - Lees-Melou «ya salió hoy» (12/12), sin investigar.
   - X/Buffer con 429 desde el 24/11.
   - `sin_escalera_hoy` no detecta una escalera caducada que esté en `actual`.
   - La regla «no pick del mismo partido que la escalera» (Marcos no contestó si se quita).
   - Hoy McTominay es del mismo partido que la escalera (Nápoles–Fiorentina), de tipo distinto: hay que comprobar que esa regla no lo bloquee si Marcos lo aprueba.
7. Copiar REGLAS, la bitácora y los pendientes a Obsidian cuando el Mac esté enlazado.

---

# 11. Notas adicionales importantes (por qué hoy se lió)

- **La causa de raíz**: anoche Claude propuso la escalera (Fiorentina córners) y preguntó «¿la meto así?». No hubo respuesta y Claude no dejó nada en la cola. A las 11:00 el bot publicó la suya. La escalera automática no tenía filtro de competición, y la Copa de Portugal pasaba porque el 16/12 no es «día de grandes» (no juegan las 5 ligas). Por eso salió «Lourosa o empate».
- **Segundo error**: con prisa por reponerla, Claude publicó una escalera por debajo de 1,40 (Palace @1,36) **sin enseñarla** y **sin foto**. La foto de marca solo se ponía a los ids que acaban en `-escalera` (ya arreglado). Marcos la borró.
- **Tercer error**: Claude no vio en bet365 la línea «Fiorentina más de 2 córners» @1,40 porque miró la pestaña «Córners del equipo», que solo tenía «Más de 3.5». La vio Marcos y se publicó (893).
- **Escalera de hoy (893) a @1,40**: fuera de la norma nueva (1,80-2,20). Marcos: «ya hoy lo dejamos así».
- **No queda ninguna escalera más en cola**: `-escalera` y `-escalera-r` están cancelados y borrados; `-escalera-r2` está publicado y es el que sigue `datos/escalera.json`. Si acierta, el verde de la escalera sale con la cuota 1,40 (20 € → 28 €) y mañana es el día 2 con 28 €.
- **El bot no publica picks hoy por sí solo**: todos los automáticos caducaron. Lo que salga hoy depende del OK de Marcos.
- **Los posts de Threads/Instagram del bot (locas, listas, combi larga) siguen saliendo con normalidad**; no forman parte del problema de hoy.
- **Lo que Marcos ha dicho hoy y es norma**:
  - escalera de 1,80 a 2,20;
  - picks del canal de 1,40 a 1,80 (hasta 2 si vienen bajas, sin acostumbrarse);
  - el bot tiene que llegar a los mismos picks que Claude sin que Claude hable con él;
  - Claude no le hace trabajar: comprueba él las cuotas en bet365;
  - pero si Marcos le dice una cuota, no hay que volver a comprobarla;
  - todo se le enseña antes de subirlo.
