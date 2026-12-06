#!/usr/bin/env python3
"""Genera dashboard/whoop_diario.csv: 120 días de WHOOP, un renglón por día."""
import collections
import csv
import datetime as dt
import json
import pathlib

RAIZ = pathlib.Path(__file__).resolve().parent.parent
d = json.loads((RAIZ / "data/whoop/whoop_data.json").read_text())

rec = {r["created_at"][:10]: r["score"] for r in d["recovery"]
       if (r.get("score") or {}).get("recovery_score") is not None}
cyc = {}
for c in d["cycles"]:
    s = c.get("score") or {}
    if s.get("strain") is not None:
        cyc[(c.get("start") or c["created_at"])[:10]] = (s, c.get("step_count"))
slp = {}
for x in d["sleep"]:
    sc = x.get("score") or {}
    if not x.get("nap") and (sc.get("stage_summary") or {}):
        slp[(x.get("end") or "")[:10]] = (sc, sc["stage_summary"])
wk = collections.defaultdict(list)
for w in d["workouts"]:
    if (w.get("score") or {}).get("strain") is not None:
        wk[(w.get("start") or "")[:10]].append(w)

hoy = max(list(rec) + list(cyc))
ini = dt.date.fromisoformat(hoy) - dt.timedelta(days=119)
h = lambda v: round(v / 3600000, 2) if v else ""
mins = lambda w: (dt.datetime.fromisoformat(w["end"].replace("Z", "+00:00"))
                  - dt.datetime.fromisoformat(w["start"].replace("Z", "+00:00"))).total_seconds() / 60

filas, x = [], ini
while x <= dt.date.fromisoformat(hoy):
    k = x.isoformat()
    r = rec.get(k, {})
    c, pasos = cyc.get(k, ({}, None))
    sc, st = slp.get(k, ({}, {}))
    dep = wk.get(k, [])
    rv = r.get("recovery_score")
    filas.append({
        "fecha": k, "dia": ["lun", "mar", "mie", "jue", "vie", "sab", "dom"][x.weekday()],
        "recuperacion": round(rv) if rv is not None else "",
        "estado": "" if rv is None else "rojo" if rv < 34 else "amarillo" if rv < 67 else "verde",
        "hrv": round(r["hrv_rmssd_milli"]) if r.get("hrv_rmssd_milli") else "",
        "fc_reposo": round(r["resting_heart_rate"]) if r.get("resting_heart_rate") else "",
        "spo2": round(r["spo2_percentage"], 1) if r.get("spo2_percentage") else "",
        "temp_piel": round(r["skin_temp_celsius"], 1) if r.get("skin_temp_celsius") else "",
        "esfuerzo": round(c["strain"], 1) if c.get("strain") else "",
        "fc_prom": round(c["average_heart_rate"]) if c.get("average_heart_rate") else "",
        "fc_max": round(c["max_heart_rate"]) if c.get("max_heart_rate") else "",
        "calorias": round(c["kilojoule"] / 4.184) if c.get("kilojoule") else "",
        "pasos": pasos or "",
        "sueno_h": h(st.get("total_in_bed_time_milli", 0) - st.get("total_awake_time_milli", 0)),
        "cama_h": h(st.get("total_in_bed_time_milli")),
        "profundo_h": h(st.get("total_slow_wave_sleep_time_milli")),
        "rem_h": h(st.get("total_rem_sleep_time_milli")),
        "ligero_h": h(st.get("total_light_sleep_time_milli")),
        "despierto_h": h(st.get("total_awake_time_milli")),
        "rend_sueno": round(sc["sleep_performance_percentage"]) if sc.get("sleep_performance_percentage") else "",
        "consistencia": round(sc["sleep_consistency_percentage"]) if sc.get("sleep_consistency_percentage") else "",
        "eficiencia": round(sc["sleep_efficiency_percentage"]) if sc.get("sleep_efficiency_percentage") else "",
        "resp_rate": round(sc["respiratory_rate"], 1) if sc.get("respiratory_rate") else "",
        "deportes": " + ".join(w["sport_name"] for w in dep),
        "min_deporte": round(sum(mins(w) for w in dep)) if dep else "",
    })
    x += dt.timedelta(days=1)

salida = RAIZ / "dashboard/whoop_diario.csv"
with salida.open("w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(filas[0]))
    w.writeheader()
    w.writerows(filas)
con = sum(1 for f in filas if f["recuperacion"] != "")
print(f"whoop_diario.csv: {len(filas)} dias, {con} con dato, {len(filas)-con} sin")
