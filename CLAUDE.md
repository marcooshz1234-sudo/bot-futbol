# CLAUDE.md · Léelo antes de hacer nada

Proyecto **@combilocas** de Marcos: bot de pronósticos de fútbol (Telegram, Threads, Instagram) en este repo.

## Al empezar CUALQUIER sesión (en este orden)
1. `git pull` (en la nube, en `/home/claude/bot-futbol`; la copia del Mac de Marcos está vieja desde el 1/11: no se toca ni se hace pull ahí, la verdad es GitHub) y lee **`REGLAS.md`**: todas las normas de Marcos al día. Si algo choca con otra cosa, manda REGLAS.md.
2. **`MANUAL_PROYECTO.md`**: qué es cada pieza y cómo funciona.
3. El final de **`informes/bitacora/AAAA-MM.md`** (mes actual): lo que se ha hecho y lo pendiente de los últimos días.
   Para saber qué salió de verdad en Telegram, manda `publicaciones/enviados.json` y `mensaje_id` en la cola, no lo «pendiente» de la bitácora.
4. Si el Mac de Marcos está enlazado: su bóveda de Obsidian «Combilocas» (iCloud) → `00 Inicio/Pendientes.md` y la
   última nota de `05 Diario/`. Es una copia para él; la verdad está en este repo.

## Proyecto compartido con Paco (16/12, Marcos)
Otro asistente, **Paco**, también lee el repo y lo cambia solo con el OK de Marcos. Para que los dos sepamos qué ha hecho el otro:
1. **Antes de cambiar nada:** `git pull`, leer el final de `informes/bitacora/AAAA-MM.md` y mirar los últimos commits de main
   (`git log -15 --format="%h %ci %an %s" main`).
2. **Después de cada cambio, en el MISMO commit**, una entrada al final de la bitácora:
   `- DD/MM HH:MM (Madrid) · Claude|Paco · Qué: … · Por qué: … · Pendiente: … · Comprobado: sí/no (cómo)`.
3. **No borrar ni reescribir** lo que haya apuntado Paco. Si algo está mal, una entrada NUEVA que lo corrija.
4. **Si un cambio de Paco choca con una orden de Marcos, no deshacerlo por mi cuenta: preguntar a Marcos.**
5. Todo lo demás de CLAUDE.md y REGLAS.md sigue igual: enseñar antes de subir nada.

## «¿Cómo vamos hoy en Telegram?» / resumen del día
**Siempre** `python3 hoy_telegram.py` (o con la fecha) y contestar con lo que sale ahí, sin contar a mano: incluye las
copias de tipsters, que son las que se olvidaban (15/12, Marcos: «siempre se te pasa una»).

## Cómo trabajar con Marcos (resumen; el detalle en REGLAS.md)
- Español, corto, con tablas; a menudo escribe desde el móvil.
- **Enseñar antes de subir**: nada nuevo se publica ni se cambia en el estilo sin que lo vea. Arreglos pequeños sí, con test.
- **«Arreglado» = no vuelve a pasar**: cada arreglo lleva su test en `tests/` y una línea en la bitácora.
- Nunca decir que algo está hecho sin comprobarlo. Nunca pedir, ver ni pegar tokens o contraseñas (las pone él).
- Nunca borrar publicaciones ni editar un post de Telegram ya publicado. bet365 solo lectura.
- Lo que Marcos tenga que abrir o hacer él, en su **Escritorio**.
- Post que Marcos ya aprobó («súbelo»): en la cola con `"ok_marcos": true` (si no, el filtro común puede dejarlo esperando su OK).
  La escalera propuesta, siempre con `python3 proponer_escalera.py` (cola + requiere_ok; desde el 16/12 tarde NUNCA sale sola, solo con su ✅), nunca solo como pregunta.
- Antes de commit: `timeout 300 python3 -m unittest discover -s tests` y `node tests/test_panel.cjs`.
  Push: `for i in 1 2 3 4; do git pull -q --rebase --autostash -X theirs; git push -q && break; sleep 10; done`.

## Al acabar
Una línea por cambio en la bitácora del mes (qué y por qué) y, si es una norma nueva de Marcos, en `REGLAS.md`
(y su copia en el proyecto de claude.ai: `claude/REGLAS_NOVIEMBRE.md`).
Si el Mac está enlazado, **copia a Obsidian** (Marcos abre los chats nuevos con «lee el Obsidian»): `REGLAS.md` →
`00 Inicio/Reglas.md`, `MANUAL_PROYECTO.md` → `00 Inicio/Manual del proyecto.md`, la bitácora → `01 Bot/Bitácora noviembre.md`,
y pon al día `00 Inicio/Pendientes.md` y la nota del día en `05 Diario/AAAA-MM-DD.md`.
