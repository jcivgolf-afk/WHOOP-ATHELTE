# Coach José — agente de entrenamiento para Claude Code

## Cómo usarlo
1. Descomprime esta carpeta donde quieras (por ejemplo `~/coach-jose`).
2. En la Terminal: `cd ~/coach-jose && claude`
3. Claude Code lee `CLAUDE.md` solo y ya sabe quién eres, tu plan y tus reglas.

## Cosas que le puedes pedir
- "Check-in de hoy": baja tu WHOOP (`~/Desktop/WHOOP.command`), corre el análisis y te dice qué toca.
- "Registra la sesión de hoy: 12 km, 1:15, pulso 148".
- "¿Cómo voy para la carrera?"
- "Arma la semana que viene."

## Archivos
- `CLAUDE.md` — quién eres, metas, equipo y reglas del entrenador.
- `scripts/analizar_whoop.py` — estado de hoy, tendencias, alertas y zonas al correr.
- `data/plan.csv` — plan hasta el 13 de diciembre.
- `registro/sesiones.csv` — registro de entrenamientos.

## En este repositorio (sesiones en la nube)

El JSON de WHOOP vive en `data/whoop/whoop_data.json`. Para analizarlo:

```
python3 scripts/analizar_whoop.py data/whoop/whoop_data.json --dias 14
```

Para actualizarlo: corre `~/Desktop/WHOOP.command` en tu Mac y sube el
`whoop_data.json` nuevo a la conversación.

## Control del cuerpo y suplementación

| Qué | Archivo |
| --- | --- |
| Protocolo de suplementos (qué, cuánto, cuándo, certificación) | `data/suplementos.csv` |
| Lo que tomaste cada día | `registro/suplementos.csv` |
| Peso, HRV, FC, sueño, energía, dolor | `registro/cuerpo.csv` |
| Molestias y dolores | `registro/molestias.csv` |
| Análisis de sangre para el médico | `data/analisis_sangre.md` |

Reporte de control del cuerpo:

```
python3 scripts/reporte_cuerpo.py
```

**No tienes que llenar nada a mano.** Dime qué tomaste, cuánto pesas o qué te duele y yo lo anoto.

## Centro de Mando (tablero interactivo)

https://claude.ai/artifact/838FvtGvKxk9Gofvt3XwoV

Se actualiza en cada sesión con datos nuevos. Las fuentes del tablero se generan con:

```
python3 scripts/generar_tablero.py
```

Eso escribe los CSV en `dashboard/`, que es lo que se sube al tablero. `dashboard/index.html` es
una copia de la página del tablero, para tener historial en git.

## Skills instalados

Se fijan en `skills-lock.json` y no se guardan en git (pesan mucho). Para restaurarlos:

```bash
npx skills add https://github.com/vercel-labs/skills --skill find-skills
```

```bash
npx skills add https://github.com/leonxlnx/taste-skill --skill design-taste-frontend
```

El segundo necesita Node 22+ y un Chrome. En las sesiones en la nube los dos ya estan
instalados (`node` v22 y `/usr/bin/google-chrome`), asi que no hay que configurar nada.

## Datos de golf

```bash
npx skills add https://github.com/machina-sports/sports-skills --skill golf-data
```

```bash
pip install sports-skills
```

Después, por ejemplo:

```bash
sports-skills golf get_schedule --tour=pga --year=2027
```

Calendario 2027 ya descargado: `data/calendario_2027.csv`. Ver sección 18 de `CLAUDE.md`.
