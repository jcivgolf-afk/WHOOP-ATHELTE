#!/usr/bin/env python3
"""Reporte de control del cuerpo de José: estado, suplementos, molestias y alertas.

Uso:
    python3 scripts/reporte_cuerpo.py [--whoop data/whoop/whoop_data.json] [--dias 7]
"""
import argparse, csv, datetime as dt, json, os, statistics as st

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = lambda *p: os.path.join(RAIZ, *p)

# Su mejor version registrada (julio-agosto 2026) = la referencia.
MEJOR = {"hrv": 144.0, "fc": 47.5, "sueno": 7.6}
# Suplementos que deberian aparecer casi todos los dias.
DIARIOS = ["creatina", "magnesio"]
EVENTOS = [("2026-12-05", "Ensayo general 16 km"),
           ("2026-12-13", "Medio Maraton CDMX"),
           ("2026-12-16", "Prueba de FTP"),
           ("2027-01-01", "Arranca temporada / Monday Qualifiers")]


def lee(ruta):
    if not os.path.exists(ruta):
        return []
    with open(ruta, newline="") as f:
        return [r for r in csv.DictReader(f) if any(v.strip() for v in r.values())]


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def media(xs):
    xs = [x for x in xs if x is not None]
    return round(st.mean(xs), 1) if xs else None


def flecha(valor, base, mas_es_mejor=True):
    if valor is None or base is None:
        return ""
    d = valor - base
    if abs(d) < 0.05 * abs(base or 1):
        return "  (igual que tu mejor version)"
    bien = (d > 0) == mas_es_mejor
    return f"  ({'+' if d > 0 else ''}{round(d, 1)} vs tu mejor version — {'bien' if bien else 'por debajo'})"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--whoop", default=R("data", "whoop", "whoop_data.json"))
    ap.add_argument("--dias", type=int, default=7)
    a = ap.parse_args()

    cuerpo = lee(R("registro", "cuerpo.csv"))
    if not cuerpo:
        print("No hay registro/cuerpo.csv todavia.")
        return
    cuerpo.sort(key=lambda r: r["fecha"])
    hoy = cuerpo[-1]
    ult = cuerpo[-a.dias:]

    print(f"=== ESTADO ({hoy['fecha']}) ===")
    rec = num(hoy["recuperacion"])
    color = "VERDE" if rec and rec >= 67 else "AMARILLO" if rec and rec >= 34 else "ROJO"
    print(f"Recuperacion {rec:.0f}% ({color})" if rec else "Recuperacion: sin dato")
    for etq, col, ref, mas in [("HRV", "hrv", "hrv", True),
                               ("FC reposo", "fc_reposo", "fc", False),
                               ("Sueno", "sueno_h", "sueno", True)]:
        v = num(hoy[col])
        prom = media([num(r[col]) for r in ult])
        print(f"{etq:<10} {v if v is not None else '-':>6}   prom {a.dias} dias: {prom}"
              f"{flecha(v, MEJOR[ref], mas)}")
    for etq, col in [("Energia", "energia_1_10"), ("Animo", "animo_1_10"),
                     ("Dolor", "dolor_0_10"), ("Panza", "panza")]:
        if hoy.get(col, "").strip():
            extra = f" ({hoy['dolor_donde']})" if col == "dolor_0_10" and hoy.get("dolor_donde") else ""
            print(f"{etq:<10} {hoy[col]}{extra}")

    print(f"\n=== SUPLEMENTOS (ultimos {a.dias} dias) ===")
    log = lee(R("registro", "suplementos.csv"))
    fechas = [r["fecha"] for r in ult]
    recientes = [r for r in log if r["fecha"] in fechas]
    if not recientes:
        print("Sin registro. Dime que tomaste y lo anoto.")
    else:
        for clave in DIARIOS:
            dias_con = {r["fecha"] for r in recientes if clave in r["suplemento"].lower()}
            marca = "ok" if len(dias_con) >= len(fechas) - 1 else "FALTA"
            print(f"{clave.capitalize():<14} {len(dias_con)}/{len(fechas)} dias  [{marca}]")
        otros = sorted({r["suplemento"] for r in recientes
                        if not any(k in r["suplemento"].lower() for k in DIARIOS)})
        if otros:
            print("Otros: " + ", ".join(otros))
        sin_lote = sorted({r["suplemento"] for r in recientes if not r.get("lote", "").strip()})
        if sin_lote:
            print("Sin numero de lote registrado (antidopaje): " + ", ".join(sin_lote))

    print("\n=== MOLESTIAS ABIERTAS ===")
    mol = [r for r in lee(R("registro", "molestias.csv"))
           if "cerrad" not in (r.get("accion", "") + r.get("notas", "")).lower()]
    if not mol:
        print("Ninguna registrada.")
    for r in mol[-5:]:
        print(f"{r['fecha']}  {r['zona']} {r['dolor_0_10']}/10  "
              f"limita el swing: {r['limita_el_swing'] or '?'}  -> {r['accion']}")

    print("\n=== ALERTAS ===")
    alertas = []
    hrv7 = media([num(r["hrv"]) for r in ult])
    base30 = media([num(r["hrv"]) for r in cuerpo[:-a.dias]] or [None])
    if hrv7 and base30 and hrv7 < 0.9 * base30:
        alertas.append(f"HRV de la semana ({hrv7}) mas de 10% abajo de tu base ({base30}). Baja la carga.")
    rojos = sum(1 for r in cuerpo if (num(r["recuperacion"]) or 100) < 34)
    if rojos:
        alertas.append(f"{rojos} dia(s) en rojo en el periodo. Meta: cero por mes para marzo 2027.")
    prot = lee(R("data", "suplementos.csv"))
    verificar = [r["suplemento"] for r in prot if "VERIFICAR" in r["certificacion_antidopaje"]]
    if verificar:
        alertas.append("Certificacion antidopaje por confirmar: " + ", ".join(verificar))
    bloq = [r["suplemento"] for r in prot if r["estado"] == "bloqueado"]
    if bloq:
        alertas.append("Bloqueado hasta analisis de sangre: " + ", ".join(bloq))
    if not any(r.get("peso_kg", "").strip() for r in ult):
        alertas.append("Sin peso registrado esta semana. Pesate 1-2 veces por semana en ayunas.")
    print("\n".join(f"- {x}" for x in alertas) if alertas else "Nada que reportar.")

    print("\n=== CUENTA REGRESIVA ===")
    ref = dt.date.fromisoformat(hoy["fecha"])
    for f, nombre in EVENTOS:
        d = (dt.date.fromisoformat(f) - ref).days
        if d >= 0:
            print(f"{nombre:<38} {d:>3} dias ({f})")


if __name__ == "__main__":
    main()
