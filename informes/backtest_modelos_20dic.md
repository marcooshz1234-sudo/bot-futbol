# Backtest de modelos · Fases 2-4 · 20/12/2026

OK de Marcos (20/12 00:18) para las fases 2-4, **sin tocar nada de lo que publica**. Este informe solo compara modelos
en paralelo. El bot sigue igual.

Cómo reproducirlo:
- `python3 backtest/correr.py` → `informes/backtest_20dic.json`
- `python3 backtest/ev_cuotas.py` → `informes/backtest_ev_20dic.json`

## 0. Lo que se ha hecho
1. **Archivo de cuotas** (`cuotas_historico.py`, en el bucle cada 5 min). Guarda las cuotas de bet365 y la mediana de
   las otras casas que el bot ya baja: hora, partido, mercado, línea, selección y cuota, con la serie de cambios y la
   **última captura real antes del inicio**. Sin llamadas nuevas a la API. Antes se borraban 6 h después del partido.
2. **Backtest walk-forward** (`backtest/`): cada partido se predice solo con lo jugado antes; mismos partidos y mismos
   resultados para todos los modelos de cada mercado.

## 1. Datos usados
- Historial: **3.479 partidos** (07/07 → 19/12/2026, 27 competiciones). Evaluados desde el 15/08, con al menos 6
  partidos previos de cada equipo.
- Partidos evaluados por familia:

| Familia | Partidos | Predicciones |
|---|---|---|
| Goles y ambos marcan | 1.253 | 10.024 |
| Resultado / doble oportunidad | 1.253 | 6.265 |
| Córners | 1.403 | 14.030 |
| Tiros | 1.369 | 10.952 |
| Tiros a puerta | 1.403 | 11.224 |
| Faltas | 1.352 | 10.816 |

- Con cuota real de bet365 solo hay **398 candidatos** del bot (23/10 → 19/12) en mercados que los modelos calculan.
  De esos solo se guardó un lado, así que **no se puede quitar el margen en el histórico**. Se podrá con el archivo
  nuevo, a partir de hoy.

Mercados (líneas fijas): goles +1,5/+2,5/+3,5, ambos marcan, local/visitante +0,5/+1,5, 1X2, 1X, X2; córners totales
8,5/9,5/10,5, por equipo y «quién saca más»; lo mismo para tiros, tiros a puerta y faltas con sus líneas habituales.

## 2. Qué modelo gana en cada mercado (Brier: más bajo = mejor)
| Familia | Gana | Brier ganador | Brier actual | Mejora vs actual | IC 95 % de la mejora | ¿Sólido? |
|---|---|---|---|---|---|---|
| Goles / ambos marcan | **Poisson goles + xG** | 0,2123 | 0,2306 | **−7,9 %** | −0,022 a −0,015 | ✅ Sí |
| Resultado / doble op. | **Poisson goles + xG** | 0,2043 | 0,2257 | **−9,5 %** | −0,025 a −0,018 | ✅ Sí |
| Córners | **Binomial negativa** | 0,2336 | 0,2500 | **−6,6 %** | −0,020 a −0,013 | ✅ Sí |
| Tiros | **Binomial negativa** | 0,1834 | 0,2172 | **−15,6 %** | −0,037 a −0,030 | ✅ Sí |
| Tiros a puerta | **Binomial negativa** | 0,2133 | 0,2359 | **−9,6 %** | −0,027 a −0,019 | ✅ Sí |
| Faltas | **Binomial negativa ≈ Poisson** | 0,2168 | 0,2335 | **−7,2 %** | −0,020 a −0,013 | ✅ Sí |

- **Estable en el tiempo:** el ganador gana al actual en los 3 bloques de tiempo de cada familia (ago-oct, oct-nov,
  nov-dic) y en todos los grupos de competición (5 grandes, Europa, resto).
- **El modelo actual es el peor en todas las familias, y en 5 de 6 queda incluso por debajo de usar solo la tasa
  media de la liga.** El motivo: el «peor de los dos lados» no es una probabilidad. Abajo se queda corto (un 17 %
  estimado acaba en un 31-36 %) y arriba se pasa (un 93 % acaba en un 81-88 %).
- El ganador también gana a la «tasa base de la liga» en todas las familias, con el intervalo lejos de 0.

### Calibración del ganador (estimado → real)
- **Goles:** muy bien calibrado en todos los tramos, por ejemplo 75 % → 73 % o 84 % → 82 %.
- **Resultado:** bien; en 74-84 % se queda algo corto (real 79-87 %).
- **Córners:** se queda corto en las probabilidades bajas (26 % → 34 %). En los **totales de córners del partido** la
  tasa de la liga gana al modelo, así que habría que recalibrar.
- **Tiros:** algo corto en la parte alta (85 % → 89 %); una recalibración isotónica lo arreglaría.

## 3. Lo que NO merece implementarse
| Candidato | Resultado | Decisión |
|---|---|---|
| **Dixon-Coles** | ρ estimado ≈ 0,02; diferencia con Poisson −0,00002 (IC −0,00007 a +0,00003) | ❌ No aporta |
| **Separar casa/fuera** (frecuencia, Poisson y binomial negativa) | Peor en todas las familias: se pierden la mitad de los partidos | ❌ No (y `selector_v2`, que se basa en eso, tampoco debería activarse) |
| **Poisson solo con goles** | Peor que con xG (0,2162 frente a 0,2123) | ❌ Usar xG |
| **Binomial negativa en faltas** | r ≈ 100: las faltas no están sobredispersas; igual que Poisson | ➖ Da igual (Poisson basta) |
| **Machine learning** (Random Forest, Gradient Boosting) | Solo 398 casos con cuota | ❌ Todavía no: se sobreajustaría |
| **Kelly** | No hay EV demostrado (punto 4) | ❌ Seguir con stake fijo |
| **`valor.py`** (el Poisson/binomial negativa antiguo) | 136 picks, −18 % | ❌ Sustituir por el nuevo |

## 4. EV y ROI con cuotas reales (398 candidatos, solo un lado de la cuota)
| Probabilidad | Brier |
|---|---|
| 1/cuota bet365 (con margen) | **0,2379** |
| Modelo walk-forward | 0,2383 |
| prob_aprendida (bot, n = 323) | 0,2442 |
| Frecuencia (bot) | 0,2664 |

| Estrategia (1 u por pick) | n | Acierto | ROI | IC 95 % |
|---|---|---|---|---|
| Todos los candidatos del bot | 398 | 61 % | −8,1 % | −15,9 % a −0,9 % |
| Modelo: EV > 0 | 243 | 61 % | −4,6 % | −14,1 % a +4,9 % |
| Modelo: EV > 0 y cuota 1,40-1,90 | 166 | 60 % | −3,5 % | −15,6 % a +9,1 % |
| Los que el modelo descartaría (EV ≤ 0) | 155 | 59 % | **−13,6 %** | −25,8 % a −2,4 % |

**Lectura honesta:** el modelo nuevo predice tan bien como bet365 (no mejor) y mucho mejor que lo que usa hoy el bot.
Como filtro, quita los picks que más pierden (−13,6 %), pero **no hay rentabilidad positiva demostrada**: el intervalo
de lo que deja pasar va de −14 % a +5 %. Con el archivo de cuotas (y quitando el margen) se podrá medir de verdad en
unas semanas.

## 5. Qué es sólido y qué no
- ✅ **Sólido:** los modelos nuevos predicen mejor que el actual en las 6 familias (miles de predicciones, intervalos
  lejos de 0, estable en el tiempo y por competición). La binomial negativa gana al Poisson en córners (−0,0033,
  IC −0,0046 a −0,0020).
- ⚠️ **No sólido todavía:** cualquier afirmación de rentabilidad (EV/ROI). Tampoco las diferencias entre las variantes
  de goles (con xG, mezcla, Dixon-Coles) ni entre binomial negativa y Poisson en tiros, tiros a puerta y faltas.
- ⛔ **No probado:** jugadores, tarjetas, mitades (prohibidos en Telegram o con datos parciales) ni promos de bet365.

## 6. Arquitectura recomendada para la siguiente fase
1. **Un modelo por familia** (sustituye a las capas duplicadas):
   - `modelo_goles`: Poisson con ataque/defensa de goles + xG y medias de liga por campo. De ahí salen goles, ambos
     marcan, goles por equipo, 1X2 y doble oportunidad.
   - `modelo_conteos`: binomial negativa (Poisson en faltas) para córners, tiros y tiros a puerta, totales, por equipo
     y «quién hace más».
2. **Capa de calibración por mercado:** isotónica o Platt cuando haya 300 o más casos por mercado. Ya hace falta en
   los totales de córners y en la parte alta de tiros.
3. **Capa de mercado:** cuota de bet365 sin margen cuando haya los dos lados (archivo nuevo) → probabilidad justa, EV =
   p·cuota − 1, cuota justa y ventaja.
4. **Selector central:** las reglas de hoy (REGLAS.md: 4-5 picks, 1,40-1,90, mercados prohibidos, 2 por partido…),
   alimentadas con la probabilidad calibrada en lugar de la frecuencia. Niveles A/B/C según EV medido y calidad del
   dato.
5. **Modo sombra 3-4 semanas:** el modelo nuevo apunta su probabilidad y su EV en el registro junto al actual, sin
   decidir nada. Se compara con las cuotas reales archivadas y, si se confirma, Marcos decide si lo activa.
6. **A retirar o fusionar** (cuando Marcos lo apruebe): la probabilidad por frecuencia de `picks_datos`/`picks.py`,
   `valor.py` y `selector_v2`. `aprender`/`modelo_patas` quedan solo como calibración hasta que la nueva los sustituya.

## 6 bis. Jugadores (añadido el 20/12, «El Becario jugadores»)
Modelo: ritmo por 90' (media ponderada, encogido hacia su posición) × minutos esperados si es titular × contexto del
partido (lo que se espera hoy de su equipo frente a lo habitual), con Poisson. Backtest walk-forward con jugadores que
jugaron más de 45' (no hay dato de titular). `python3 backtest/jugadores.py` y `backtest/ev_jugadores.py`.

| Estadística | Predicciones | Brier modelo | Brier actual | Mejora | IC 95 % |
|---|---|---|---|---|---|
| Tiros (1+, 2+, 3+) | 65.265 | 0,1407 | 0,1685 | −16,5 % | −0,029 a −0,027 |
| Tiros a puerta (1+, 2+) | 43.710 | 0,1136 | 0,1516 | −25,1 % | −0,039 a −0,036 |
| Faltas cometidas (1+, 2+) | 43.616 | 0,1891 | 0,2062 | −8,3 % | −0,018 a −0,016 |

- Estable en los 3 bloques de tiempo. El «contexto» mejora algo en tiros (−0,0013, sólido); en tiros a puerta y faltas,
  apenas.
- El actual exagera mucho: estima un 42 % de media en tiros cuando pasa un 30 %; en faltas, un «83 %» sale un 72 %.
- Con cuotas reales (224 picks de jugador del bot): Brier del modelo 0,2219 frente a 0,2222 de 1/cuota y 0,2578 de la
  frecuencia del bot. Con EV > 0: 65 picks, ROI +0,9 % (IC −16 % a +17 %); descartados: −9,2 %. **Sin EV demostrado.**
- El Becario apunta los mercados de jugador de bet365 («Nombre - N»: tiros y faltas) como «si es titular». Ahí bet365
  solo da un lado y no se puede quitar el margen. Las reglas de anulación si no juega o sale tarde están [REVISAR EN BET365].

## 7. Limitaciones
- Una sola temporada (5 meses). Sin cuotas históricas salvo 398 candidatos y con un solo lado.
- Líneas fijas: en la práctica bet365 mueve las líneas; el archivo nuevo permitirá evaluar las reales.
- El xG falta en ~40 % de los partidos; ahí el modelo usa solo los goles.
- No se ha cambiado nada del bot ni de lo que publica.
