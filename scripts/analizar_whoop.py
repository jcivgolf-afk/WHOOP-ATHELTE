#!/usr/bin/env python3
"""Analiza el JSON de WHOOP de José y da el estado de hoy, tendencias y alertas.

Uso:
    python3 scripts/analizar_whoop.py ~/Downloads/whoop_data.json [--dias 14] [--tz -6]
"""
import argparse
import collections
import datetime as dt
import json
import statistics as st

ZONAS = ["zone_zero_milli", "zone_one_milli", "zone_two_milli",
         "zone_three_milli", "zone_four_milli", "zone_five_milli"]
NOMBRES_ZONA = ["Z0", "Z1", "Z2", "Z3", "Z4", "Z5"]


def p(s):
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))


def media(xs):
    xs = [x for x in xs if x is not None]
    return round(st.mean(xs), 1) if xs else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("archivo")
    ap.add_argument("--dias", type=int, default=14, help="días a mostrar en el detalle diario")
    ap.add_argument("--tz", type=float, default=-6, help="huso horario en horas (San Antonio = -6)")
    a = ap.parse_args()

    tz = dt.timezone(dt.timedelta(hours=a.tz))
    d = json.load(open(a.archivo))

    # Recuperación por día
    rec = {}
    for r in d["recovery"]:
        if r.get("score_state") == "SCORED" and r.get("score"):
            dia = p(r["created_at"]).astimezone(tz).date()
            rec[dia] = r["score"]

    # Sueño por noche (sin siestas)
    sueno = {}
    for s in d["sleep"]:
        if s.get("nap") or s.get("score_state") != "SCORED" or not s.get("score"):
            continue
        ss = s["score"]["stage_summary"]
        horas = (ss["total_in_bed_time_milli"] - ss["total_awake_time_milli"]) / 3.6e6
        sueno[p(s["end"]).astimezone(tz).date()] = (horas, s["score"].get("sleep_performance_percentage"))

    dias = sorted(rec)
    if not dias:
        print("No hay recuperaciones en el archivo.")
        return
    hoy = dias[-1]
    s = rec[hoy]

    def base(campo, n=7):
        prev = [rec[x][campo] for x in dias if hoy - dt.timedelta(days=n) <= x < hoy]
        return media(prev)

    hrv_base, fc_base = base("hrv_rmssd_milli"), base("resting_heart_rate")
    print(f"=== Estado de hoy ({hoy}) ===")
    color = "VERDE" if s["recovery_score"] >= 67 else "AMARILLO" if s["recovery_score"] >= 34 else "ROJO"
    print(f"Recuperación: {round(s['recovery_score'])}% ({color})")
    print(f"HRV: {round(s['hrv_rmssd_milli'])} ms (base 7 días: {hrv_base})")
    print(f"FC reposo: {round(s['resting_heart_rate'])} (base 7 días: {fc_base})")
    if hoy in sueno:
        h, perf = sueno[hoy]
        print(f"Sueño: {h:.1f} h, rendimiento {perf}%")

    # Alerta temprana: 2+ de los últimos 3 días con HRV -15% y FC +4 sobre la base de 14 días
    alertas = 0
    for x in dias[-3:]:
        prev = [rec[y] for y in dias if x - dt.timedelta(days=14) <= y < x - dt.timedelta(days=2)]
        if len(prev) < 5:
            continue
        hb = st.mean(v["hrv_rmssd_milli"] for v in prev)
        fb = st.mean(v["resting_heart_rate"] for v in prev)
        if rec[x]["hrv_rmssd_milli"] < 0.85 * hb and rec[x]["resting_heart_rate"] > fb + 4:
            alertas += 1
    if alertas >= 2:
        print("ALERTA: HRV abajo y FC en reposo arriba varios días seguidos. Bajar la carga hoy.")

    print(f"\n=== Últimos {a.dias} días ===")
    print("fecha       rec  HRV  FCr  sueño")
    for x in dias[-a.dias:]:
        v = rec[x]
        h = f"{sueno[x][0]:.1f}" if x in sueno else "-"
        print(f"{x}  {round(v['recovery_score']):>3}  {round(v['hrv_rmssd_milli']):>3}  "
              f"{round(v['resting_heart_rate']):>3}  {h:>5}")

    print("\n=== Meses ===")
    print("mes      rec  rojos   HRV   FCr")
    por_mes = collections.defaultdict(list)
    for x in dias:
        por_mes[x.strftime("%Y-%m")].append(rec[x])
    for m in sorted(por_mes)[-6:]:
        L = por_mes[m]
        print(f"{m}  {media([v['recovery_score'] for v in L]):>4}  "
              f"{sum(1 for v in L if v['recovery_score'] < 34):>5}  "
              f"{media([v['hrv_rmssd_milli'] for v in L]):>5}  "
              f"{media([v['resting_heart_rate'] for v in L]):>4}")

    print("\n=== Carreras (últimos 30 días) ===")
    desde = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=30)
    zonas = [0] * 6
    for w in sorted(d["workouts"], key=lambda w: w["start"]):
        if w.get("sport_name") != "running" or not w.get("score") or p(w["start"]) < desde:
            continue
        sc = w["score"]
        minutos = (p(w["end"]) - p(w["start"])).total_seconds() / 60
        km = (sc.get("distance_meter") or 0) / 1000
        ritmo = f"{int(minutos / km)}:{int((minutos / km % 1) * 60):02d}/km" if km > 1 else "-"
        print(f"{p(w['start']).astimezone(tz).date()}  {km:5.2f} km  {minutos:4.0f} min  {ritmo:>9}  "
              f"FC {sc['average_heart_rate']}/{sc['max_heart_rate']}  esfuerzo {sc['strain']:.1f}")
        for i, k in enumerate(ZONAS):
            zonas[i] += (sc.get("zone_durations") or {}).get(k) or 0
    total = sum(zonas)
    if total:
        reparto = "  ".join(f"{n} {round(100 * z / total)}%" for n, z in zip(NOMBRES_ZONA, zonas))
        print(f"Zonas al correr: {reparto}")
        if zonas[2] / total < 0.5:
            print("Nota: menos de la mitad del tiempo en Z2. Los días suaves van demasiado rápido.")


if __name__ == "__main__":
    main()
