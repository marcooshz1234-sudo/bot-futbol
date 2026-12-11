# EMPEZAR EN CUENTA NUEVA · @combilocas (11/12/2026)

## 1. Qué pegar al abrir el chat nuevo (Claude Code / Cowork)
> Proyecto @combilocas. Clona el repo `marcooshz1234-sudo/bot-futbol` (GitHub), lee `CLAUDE.md`, `REGLAS.md`,
> `MANUAL_PROYECTO.md`, `EMPEZAR_CUENTA_NUEVA.md` y el final de `informes/bitacora/2026-12.md`, y sigue desde ahí.
> Español, corto, con tablas.

## 2. Qué tiene que conectar Marcos en la cuenta nueva
| Qué | Para qué |
|---|---|
| GitHub (misma cuenta marcooshz1234-sudo) | el repo: ahí está TODO (bot, reglas, bitácora, colas) |
| StatsHub (conector) | estadísticas, alineaciones, cuotas para revisar picks |
| Metricool (conector) | redes (Instagram/Threads) |
| App de escritorio enlazada al Mac | Escritorio, Obsidian «Combilocas», panel de vídeos localhost:4848 |
| Proyecto claude.ai «Bot Apuestas futbol» | NO pasa solo: crea uno nuevo y sube `REGLAS.md` si quieres |

El bot corre solo en GitHub Actions: no depende de la cuenta de Claude. Los tokens están en los Secrets de GitHub (no tocar).

## 3. Estado a 11/12 noche
- **Sistema de picks nuevo** (`sistema_picks.py`, desde 12/12): listón 75 %, duros (jugador, +2.5) 82 %, cuota 1.35–1.80,
  máx 2 por partido sin repetir familia, mínimo 3 entre semana / 5 finde (relleno con 🟡 «menor confianza»),
  picks < 1.40 solo en **doble** de 2 buenos. Prohibidos: BTTS, Under, 1ª parte, tarjetas, paradas, «No».
- **Escalera todos los días** (no se salta día; aviso al privado si a las 10:30 no hay). Hoy: Auxerre 4+ córners @1.67 (msg 826).
- **Segunda española** entra siempre en días flojos (sin Europa y < 8 partidos top-5).
- Resumen diario **sin** la línea de «10 € a cada pick».
- Picks jugador solo con alineación confirmada.
- 11/12 en cola: Almería gana @1.67, Hamburgo–Schalke +2.5 @1.80, Masini 2+ faltas @1.67 y Monterisi 2+ @1.40 (si son titulares).
- 10/12: 3/4.

## 4. Pendiente
- **Domingo 13/12 9:30**: revisión manual ~10 min de los partidos grandes (Lazio–Roma, Hoffenheim–Bayern, Atlético–Valencia,
  Arsenal–Bournemouth, Lyon–Marsella) con StatsHub según la orden; proponer 2-3 picks en tabla y **esperar OK** antes de meterlos en `publicaciones/cola.json`.
  ⚠️ El recordatorio automático estaba en la cuenta vieja: en la nueva hay que pedirlo a mano.
- Mirar resultados del 11/12 y que `datos/calibracion_tg.json` los apunte (cruce con `datos/registro_aciertos.json`).
- Duda abierta: ¿las copias del tipster Pérez (pick-tip) se saltan la orden? Ahora pasan por el filtro y casi todas caen.
- Picks de la cola del sábado y domingo hechos con el sistema viejo: el 12/12 comprobar que el nuevo los rehace o los descarta.
- Quitar o revisar la línea «📊 Historial: 28 de 51 · −15 %» que sale en casi todos los picks (no está en la orden).
- Marmoush en el Hull–Tottenham: comprobar que juega en ese equipo (puede ser un fallo de nombres).
- Escritorio del Mac: carpeta «Para borrar» (vaciar solo si Marcos lo pide).

## 5. Normas clave (detalle en REGLAS.md, que manda)
Enseñar antes de subir · nunca tokens/contraseñas · nunca borrar posts ni editar uno de Telegram ya publicado · bet365 solo lectura ·
no nombrar a Marcos en posts · cada arreglo con test en `tests/` + línea en bitácora · tests antes de commit
(`timeout 300 python3 -m unittest discover -s tests` y `node tests/test_panel.cjs`).
