#!/usr/bin/env python3
"""Curva de rendimiento de José a partir del esfuerzo diario de WHOOP.

Modelo clásico de carga (el que usan los equipos de élite), sobre el esfuerzo de WHOOP:
  - Condición (CTL): promedio exponencial de 42 días. Lo que tienes construido.
  - Fatiga (ATL): promedio exponencial de 7 días. Lo que traes encima hoy.
  - Forma (TSB): condición menos fatiga. Positivo = llegas fresco a competir.

Dos advertencias honestas:
  1. El esfuerzo de WHOOP es una escala 0–21 logarítmica, no es TSS de potencia. Esto es un
     índice relativo: sirve para la tendencia y para decidir cuándo afinar, no para comparar
     contra otro atleta.
  2. Hay días sin registro (no trajo el WHOOP o no sincronizó). Esos días se rellenan con la
     mediana de los 14 días anteriores y se marcan con `estimado=1`. Rellenarlos con cero
     hundía la curva y mentía.
"""
import csv, datetime as dt, json, os, statistics as st, sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TZ = dt.timezone(dt.timedelta(hours=-6))
DESDE_GRAFICA = dt.date(2026, 8, 1)  # antes de agosto la cobertura es demasiado pobre


def p(s):
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(TZ)


def main():
    archivo = sys.argv[1] if len(sys.argv) > 1 else os.path.join(RAIZ, "data/whoop/whoop_data.json")
    salida = sys.argv[2] if len(sys.argv) > 2 else os.path.join(RAIZ, "dashboard")
    d = json.load(open(archivo))

    real = {}
    for c in d["cycles"]:
        sc = c.get("score")
        if sc and sc.get("strain") is not None:
            real[p(c["start"]).date()] = sc["strain"]
    if not real:
        print("No hay esfuerzo en el archivo."); return

    ini, fin = min(real), max(real)
    ctl = atl = 0.0
    recientes, filas = [], []
    x = ini
    while x <= fin:
        if x in real:
            s, estimado = real[x], 0
        else:
            s = st.median(recientes[-14:]) if recientes else 0.0
            estimado = 1
        recientes.append(s)
        ctl += (s - ctl) / 42.0
        atl += (s - atl) / 7.0
        filas.append({"fecha": x.isoformat(), "esfuerzo": round(s, 1), "estimado": estimado,
                      "condicion": round(ctl, 2), "fatiga": round(atl, 2),
                      "forma": round(ctl - atl, 2)})
        x += dt.timedelta(days=1)

    ult = [r for r in filas if r["fecha"] >= DESDE_GRAFICA.isoformat()]
    with open(os.path.join(salida, "forma.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["fecha", "esfuerzo", "estimado", "condicion", "fatiga", "forma"])
        w.writeheader(); w.writerows(ult)

    est = sum(r["estimado"] for r in ult)
    hoy = filas[-1]
    pico = max(filas, key=lambda r: r["condicion"])
    print(f"forma.csv: {len(ult)} dias ({ult[0]['fecha']} a {ult[-1]['fecha']}), "
          f"{est} estimados ({round(100*est/len(ult))}%)")
    print(f"HOY ({hoy['fecha']})  condicion {hoy['condicion']}  fatiga {hoy['fatiga']}  forma {hoy['forma']}")
    print(f"Condicion mas alta registrada: {pico['condicion']} el {pico['fecha']}")
    return hoy, pico


if __name__ == "__main__":
    main()
