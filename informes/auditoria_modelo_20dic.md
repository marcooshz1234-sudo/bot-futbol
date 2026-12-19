# Auditoría del modelo del bot · Fase 1 · 20/12/2026

Encargo de Marcos (prompt «Evolución cuantitativa del bot Combilocas»). En esta fase solo se mira y se mide: no se ha
cambiado nada del bot. Todas las cifras salen de los ficheros del repo a fecha 19-20/12.

## 1. Cómo funciona hoy

### Datos que tenemos (API-Football + bet365)
| Fuente | Qué trae | Volumen |
|---|---|---|
| Historial de partidos (`picks.historial`) | goles, descanso, **xG**, tiros, a puerta, córners (y por partes), faltas, amarillas, rojas, paradas, fueras de juego, posesión, eventos, estadísticas por jugador | ~3.480 partidos (07/07 → 19/12), 759 equipos |
| Cuotas bet365 (`cuotas_frescas`, bookmaker 8) | todos los mercados del feed, **solo del momento** | se borran a las 6 h |
| Otras casas (`datos/proximos`) | consenso para quitar margen | partidos próximos |
| Pinnacle (OddsPapi gratis) | probabilidad «justa» | ~5 partidos/día |
| `registro_aciertos.json` | candidatos del bot **con cuota y resultado** | 857 resueltos (23/10 → 19/12) |
| `registro_telegram.json` | lo publicado en Telegram | 47 resueltos (11/12 → 19/12) |

**No se guardan las cuotas de los partidos pasados** (salvo las de los candidatos). Es el mayor límite para el backtesting de EV.

### Capas de predicción que existen (y cuál manda)
| Capa | Qué hace | ¿Decide Telegram? |
|---|---|---|
| `picks_datos` + `sistema_picks` | % de veces en los últimos 10 de los dos equipos; se queda con el **peor lado**, encogido al 65 % (k = 2 equipo, 5 jugador); vale si ≥ 75 % y ventaja ≥ 5 puntos sobre 1/cuota | **SÍ** (picks automáticos de Telegram) |
| `picks.py` | lo mismo, mezclando los partidos de los dos equipos | combis / redes |
| `aprender.py` + `modelo_patas.py` | regresión: aprende cuánto acierta de verdad una pata según cuota, frecuencia, tipo, lado, otras casas | ordena candidatos, no decide Telegram |
| `calibrar_historico.py` | calibra la frecuencia con miles de partidos jugados | alimenta `aprender` |
| `valor.py` | Poisson con xG (goles) y binomial negativa (córners) | informe VALOR.md |
| `modelo_goles.py` | Poisson desde las cuotas para «Crear apuesta» | cuota de combis |
| `familias.py` | quita familias con ventaja negativa en el registro | filtro |
| `selector_v2.py` | casa/fuera separados, 55-60 % propio + 40-45 % rival | **apagado** |
| `cazador.py` | busca cuotas de bet365 por encima de la justa (+8 %) | avisos al móvil |

**Problema de arquitectura:** las capas mejor calibradas (`modelo_patas`, xG, calibración histórica) existen, pero el
selector de Telegram usa la frecuencia bruta de los últimos 10, que es la peor de todas (ver punto 2).

### Staking y escalera
Stake fijo (4/10; 2/10 en «menor confianza»). Escalera aparte (1,80–2,20, listón 62 %, ventaja 8 puntos). Registro
separado de base y escalera en `registro_telegram.json`.

## 2. Diagnóstico (con datos)

### 2.1 La frecuencia de los últimos 10 exagera muchísimo
857 candidatos resueltos del bot:

| Frecuencia vista | n | El bot estimaba | Pasó de verdad | La cuota decía |
|---|---|---|---|---|
| 60-70 % | 45 | 62 % | 51 % | 53 % |
| 70-80 % | 221 | 76 % | **58 %** | 64 % |
| 80-90 % | 459 | 83 % | **62 %** | 70 % |
| 90-100 % | 132 | 94 % | **70 %** | 75 % |

Un «9 de 10» acaba siendo un ~70 %, por debajo de lo que ya dice la cuota con margen. Es regresión a la media de
manual: con 10 partidos los extremos son casi siempre suerte.

### 2.2 Qué capa predice mejor (mismos 746 casos)
| Probabilidad | Brier ↓ | Log Loss ↓ |
|---|---|---|
| 1/cuota de bet365 (con margen) | **0,2398** | **0,675** |
| `prob_aprendida` (modelo_patas) | 0,2435 | 0,682 |
| Frecuencia últimos 10 (la que decide hoy) | 0,2731 | 0,841 |

Regresión logística (walk-forward: ajustada con la 1ª mitad temporal y probada en la 2ª, n = 429):
logit(p) = −0,42 + 0,50·logit(1/cuota) + 0,26·logit(frecuencia). Brier fuera de muestra: cuota sola 0,2372, cuota + frecuencia 0,2365.
**La frecuencia aporta muy poco por encima de la cuota.** Hoy no hay ventaja demostrada en los candidatos automáticos.

### 2.3 Rentabilidad de los candidatos automáticos (apuesta plana a la cuota apuntada)
- Todos: **−9,0 %**, que es más o menos el margen de bet365.
- Los que pasarían el filtro de Telegram (cuota 1,40–1,90 y frecuencia ≥ 80 %): n = 280, acierto 60 %, **−5,6 %**.
- `valor.py` (Poisson/NB): 136 resueltos, cuota media 2,88, acierto 31 %, **−18 %**.

| Familia | n | Acierto | La cuota decía | ROI |
|---|---|---|---|---|
| goles | 271 | 63 % | 70 % | −8,8 % |
| jugador | 257 | 64 % | 73 % | −11,4 % |
| resultado | 170 | 59 % | 65 % | −7,8 % |
| **córners** | 74 | 61 % | 60 % | **+0,3 %** |
| tarjetas | 56 | 59 % | 63 % | −6,4 % |

| Lado | n | Acierto | ROI |
|---|---|---|---|
| Local | 269 | 66 % | −2,3 % |
| Visitante | 236 | 57 % | **−13,3 %** |
| Partido entero | 352 | 62 % | −11,2 % |

Competiciones peores: Ligue 1 (−21,8 %, n = 73), LaLiga (−16,5 %, n = 70), Champions (−16,1 %, n = 54). Mejores: Europa
League (+9,1 %, n = 34) y Segunda (+6,2 %, n = 46). Ojo: con estos tamaños el margen de error es de ±15 puntos o más.

### 2.4 Lo publicado en Telegram sí va bien, pero no es mérito del modelo
47 picks publicados y resueltos (11/12 → 19/12): base 29/35 (83 %, **+25,7 %**), escalera 8/12 (67 %, +14,1 %).
La mayoría los eligieron a mano Claude o Marcos encima de los datos. Con n = 35 el intervalo es muy ancho
(acierto real probable entre ~67 % y ~93 %). No hay que presentarlo como rentabilidad demostrada.

### 2.5 Otros problemas
1. **Sesgo casa/fuera:** `picks_datos` mezcla casa y fuera; los picks del visitante rinden bastante peor.
2. **Muestras pequeñas:** el «encogido» (k = 2) es muy flojo; habría que encoger con unos 8-15 partidos.
3. **«Peor lado» (min):** no es una probabilidad; además los dos lados están correlacionados (mismos partidos y rivales).
4. **Liga y copa/Europa mezcladas** en los últimos 10 (ya se notó el 08/12 en Champions).
5. **Margen de bet365 sin quitar:** el feed trae las dos caras (más/menos, sí/no, 1X2) en los mercados de equipo, así
   que se puede normalizar ahí. En los de jugador solo hay un lado, y el margen hay que aprenderlo por familia.
6. **Registro incompleto:** muchos picks publicados no guardan `prob_estimada`, y así no se puede calibrar lo que sale.
7. **Calibración de Telegram:** `calibracion_tg.json` tiene 1 pick (nadie lo llamaba; el informe usa el registro).
8. **Capas duplicadas** (`picks.py`, `picks_datos`, `selector_v2`, `valor.py`) con reglas distintas: difícil saber qué decide.

## 3. Qué mercados se pueden modelar con la API actual
| Mercado | Datos en la API | Estado | Modelo candidato |
|---|---|---|---|
| Goles (equipo y partido) | goles, xG, descanso | **VIABLE** | Poisson / Dixon-Coles con tasas ataque-defensa y xG (el xG ya gana a la frecuencia en Brier: +1,5 0,163 frente a 0,171; ambos marcan 0,245 frente a 0,261) |
| Ambos marcan | goles, xG | **VIABLE** | el mismo Poisson |
| Córners (equipo, total, 1x2) | córners y por partes | **VIABLE** | binomial negativa con tasas propias/concedidas casa-fuera |
| Tiros y a puerta (equipo) | tiros, a puerta | **VIABLE** | binomial negativa |
| Faltas de equipo | faltas | **VIABLE** | binomial negativa (+ árbitro) |
| Resultado / doble oportunidad | goles, xG | **PARCIAL** | Poisson da el 1X2, pero el mercado de 1X2 es el más eficiente; el registro dice 59 % frente a 65 % |
| Tarjetas | amarillas, rojas, árbitro | **PARCIAL** (y prohibidas en Telegram) | binomial negativa + árbitro |
| Jugadores (tiros, faltas) | estadísticas por partido y minutos | **PARCIAL** | binomial por minutos; depende de la alineación y la cuota solo trae un lado |
| Mitades | descanso, stats por partes | **PARCIAL** (casi todo prohibido en Telegram) | Poisson con reparto 45/55 |
| Pago anticipado por 2 goles y otras promos | no viene en la API | **SIN DATO** → `[REVISAR EN BET365]` | — |

## 4. Límites para las fases siguientes
- **Backtesting de probabilidad:** se puede hacer bien con los ~3.480 partidos (walk-forward, sin mirar el futuro) para
  goles, córners, tiros y faltas. Métricas: Brier, Log Loss, calibración.
- **Backtesting de EV/ROI:** solo con los ~860 candidatos que guardaron cuota (2 meses). Para más hay que **empezar a
  guardar una foto de las cuotas de cada partido antes de empezar** (cambio pequeño; sin API nueva).
- **Machine learning (Random Forest, Gradient Boosting):** con ~860 casos con cuota no se justifica todavía; se
  sobreajustaría. Primero modelos estadísticos y una regresión logística calibrada.
- **Kelly:** no hasta que la calibración sea buena; seguir con stake fijo.

## 5. Propuesta para la Fase 2-4 (pendiente del OK de Marcos)
1. Empezar a guardar las cuotas de cierre de bet365 de todos los partidos (base del backtesting futuro).
2. Backtest walk-forward con el histórico: frecuencia actual / frecuencia encogida (Bayes) / casa-fuera separados /
   Poisson-xG / binomial negativa, por mercado. Gana solo lo que mejore el Brier fuera de muestra.
3. Probabilidad final = calibrada por mercado (Platt o isotónica cuando haya ≥ 200 casos por mercado), comparada con la
   probabilidad de bet365 sin margen. EV = p·cuota − 1.
4. Niveles A/B/C ligados al EV medido, respetando las normas de REGLAS.md (4-5 picks, 1,40-1,90, mercados prohibidos).
5. Registro con `prob_estimada` siempre y versión del modelo, para poder volver atrás.

Nada de esto se activa sin enseñárselo antes a Marcos.
