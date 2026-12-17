# GROK.md · Cómo leer los datos del bot de @combilocas (solo lectura)

Guía para cualquier IA (Grok, ChatGPT…) que ayude a Marcos con el bot. **Solo se lee**: los cambios los hace Claude con
el OK de Marcos. Normas del proyecto: `REGLAS.md` (mandan sobre todo).

Raíz de los archivos (siempre lo último, se actualiza cada pocos minutos):
`https://raw.githubusercontent.com/marcooshz1234-sudo/bot-futbol/main/`

## Partidos y datos (API-Football, bet365 = bookmaker 8)
| Qué | Archivo |
|---|---|
| Partidos de hoy (id, equipos, hora, liga) | `datos/fixtures_dia.json` |
| Todo de un partido: `partido` (equipos, liga, fecha), `cuotas` (bet365, por mercado), `cuotas_otras` (otras casas), `cuotas_hist` (movimiento), `lesiones`, `h2h`, `prediccion` | `datos/proximos/<id>.json` |
| Lista de partidos con archivo | `https://api.github.com/repos/marcooshz1234-sudo/bot-futbol/contents/datos/proximos` |
| Picks que el bot ve por partido (mercado, cuota, % estimado, datos) | `datos/picks_partidos.json` |
| Cuotas refrescadas cada 5 min | `datos/cuotas_frescas.json` |
| Bajas de hoy | `datos/bajas_hoy.json` |
| Contexto extra (qué se juega cada equipo…) | `datos/contexto_extra.json` |

Para un partido: busca el `id` en `datos/fixtures_dia.json` (o en la lista de `datos/proximos`) y abre
`datos/proximos/<id>.json`.

## Lo que ha salido y cómo va
| Qué | Archivo |
|---|---|
| Posts manuales (Claude/Marcos) y su estado (`mensaje_id` = publicado) | `publicaciones/cola.json` |
| Posts del bot | `publicaciones/auto.json` (estado en `publicaciones/enviados.json`) |
| Registro de picks de Telegram (cuota, %, resultado) | `datos/registro_telegram.json` |
| Reto escalera | `datos/escalera.json` |
| Lo hecho cada día y lo pendiente | `informes/bitacora/AAAA-MM.md` (el final) |
| Qué es cada pieza | `MANUAL_PROYECTO.md` |

## Normas rápidas para proponer picks (detalle en REGLAS.md)
- Canal: picks sueltos @1,40-1,80 en bet365, 75 % estimado y 5 puntos sobre 1/cuota. Jugador: 85 % y solo con once.
- Escalera: 1 pick @1,80-2,20, 62 % y 8 puntos.
- Fuera: «menos de» goles, ambos marcan NO, tarjetas, paradas. Nada sale sin el ✅ de Marcos.
