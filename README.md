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
