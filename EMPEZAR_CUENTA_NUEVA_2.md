# PARA LA OTRA CUENTA · Cómo salen los picks desde el 11/12 noche

Lee primero `EMPEZAR_CUENTA_NUEVA.md` y `REGLAS.md` (sección ⭐ SISTEMA DE PICKS → «REAJUSTE 11/12 21:42»). Esto resume cómo
los hago yo, para que los hagas **exactamente igual**.

## 1. De dónde salen los candidatos
```bash
cd bot-futbol && python3 -c "
import picks_datos as PD, sistema_picks as SP
for x in sorted(PD.candidatos('AAAA-MM-DD',1.25,1.80), key=lambda x:-x['fuerza'])[:40]:
    print(round(x['fuerza'],2), x['local'],'-',x['visitante'], x['fecha'][11:], '|', x['texto'], '@',x['cuota'], '|', SP.clase(x['mercado'],x['opcion']), x.get('detalle',''))"
```
- `fuerza` = probabilidad del bot (el lado más flojo de los dos equipos, encogido con pocos partidos). Cuotas = bet365 real (`datos/proximos/<fid>.json`).
- Ligas: las 5 grandes; Segunda española también los días flojos (`grandes_ligas.permitidas`).

## 2. Cómo elijo (igual que `sistema_picks.plan_dia`)
1. Quito los prohibidos (`SP.clase` = «prohibido»): Under, ambos marcan NO, 1.ª parte salvo +0,5, tarjetas, paradas.
2. Pasa si: equipo ≥ 75 %, jugador o +2,5 ≥ 78 %, y ventaja sobre 1/cuota (5 equipo, 8 jugador).
3. Ordeno de mayor a menor % y cojo **el mejor de cada tipo** (resultado, goles, córners, faltas, tiros), **máx 2 por tipo**, hasta **4-5** al día.
4. Máx 2 por partido sin repetir familia; un jugador, una sola cosa.
5. Cuota 1,25-1,40 → solo en **doble** con otro bueno de otro partido (stake 3/10). Suelto 1,40-1,80 (stake 4/10).
6. Jugador: compruebo con StatsHub (`getTeamNews`, `getPlayerStats`) que **juega en ese equipo** y no está lesionado; se publica solo con once confirmado.
7. Antes de meter en `publicaciones/cola.json`: **tabla corta a Marcos y esperar su OK**.

## 3. Formato del post (cola.json)
`origen: "claude"`, `solo_en: ["telegram"]`, `sin_instagram: true`, `prob_estimada`, `nota` con lo que dijo Marcos.
Texto: gancho · bandera + partido · hora · 🍀 pick @cuota · 🧠 Stake · 🔞 Juega con cabeza. **Sin** «📊 Historial».
Si un pick del bot (auto) se sustituye por uno manual, su id va a `control.json → cancelados`.

## 4. Lo que ya está metido (11/12 21:42)
| Sábado 12 | Domingo 13 |
|---|---|
| Ambos marcan Dortmund–Augsburg @1.50 | Bournemouth marca @1.57 |
| Doble: Alavés marca + Chelsea marca @1.74 | Doble: gol 1.ª parte Mainz–Friburgo + Rennes–Mónaco @1.70 |
| Paris FC 3+ córners @1.73 | Tárrega 1+ falta @1.40 (con once) |
| Lees-Melou 1+ tiro @1.44 (con once) | Quansah 1+ tiro @1.67 (con once) |
| Frankfurt o empate @1.40 | |
Los `pick-seguro` automáticos del 12 y 13 están cancelados. Las combis/estrella/ganadores/Threads NO pasan por este filtro (pendiente decidir).

## 5. Pendiente
- Domingo 9:30: revisar los partidazos (Lazio–Roma, Hoffenheim–Bayern, Atlético–Valencia, Lyon–Marsella) y proponer si falta alguno (máx 5).
- Gordon (sale en Málaga–Barça) y Marmoush (Hull–Tottenham): posibles fallos de nombres de jugador → revisar el cruce.
- Quitar la línea «📊 Historial» también de los picks automáticos (plantillas).

## 6. Revisar las fuentes de datos (13/12, Marcos: «hay que revisar dónde busca el bot y tú los datos»)
- Resultados de jugador (tiros/faltas): el bot usa API-Football y dio Quansah 0 tiros cuando tuvo 1 bloqueado (bet365 lo paga). Antes de dar un rojo de jugador, cruzar con una 2.ª fuente (StatsHub getMatchDetails/getPlayerStats o SofaScore); si no coinciden, no publicar rojo y avisar. Arreglo a mano de hoy: datos/correcciones.json.
- Selección: picks_datos usa los últimos 10 de API-Football mezclando casa/fuera; comparar con StatsHub (venue home/away) y con los nombres de jugador (Gordon en el Barça, Marmoush en el Hull: cruce de nombres mal).
- Balance del finde: equipos 10/10, jugadores 1/4 → propuesta pendiente: jugador ≥85 % y máx 1 al día.

## 7. Hecho el 13/12 noche (ya no está pendiente)
- Rojos de tiros dudosos: picks.tiro_dudoso + avisos.tiros_dudosos (si avisa, mirar bet365/SofaScore y poner datos/correcciones.json).
- Jugador ≥85 % y máx 1 al día (sistema_picks). Línea del historial fuera (plantillas). Verdes cada 4 min.
- La doble caducaba sin foto: tarjeta_tg.patas cogía «Cuota total» como pata → arreglado.
- Gordon (Barcelona) y Marmoush (Tottenham) están bien: StatsHub confirma esos equipos. No era fallo de nombres.
- Verde de un post caducado sin publicar: ya no sale (verdes_auto).
- Campo «despues_de» en la cola: un post espera a que otros hayan salido (resumen semanal tras el diario).
