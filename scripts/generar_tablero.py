import json, csv, datetime as dt, collections, statistics as st, os
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "dashboard")
d = json.load(open("data/whoop/whoop_data.json"))
tz = dt.timezone(dt.timedelta(hours=-6))
def p(s): return dt.datetime.fromisoformat(s.replace("Z","+00:00")).astimezone(tz)
ZON = ["zone_one_milli","zone_two_milli","zone_three_milli","zone_four_milli","zone_five_milli"]

rec = {}
for r in d["recovery"]:
    sc = r.get("score")
    if r.get("score_state")=="SCORED" and sc: rec[p(r["created_at"]).date()] = sc
sue = {}
for s in d["sleep"]:
    sc = s.get("score")
    if s.get("nap") or s.get("score_state")!="SCORED" or not sc: continue
    ss = sc["stage_summary"]
    sue[p(s["end"]).date()] = (ss["total_in_bed_time_milli"]-ss["total_awake_time_milli"])/3.6e6
stn = {}
for c in d["cycles"]:
    sc = c.get("score")
    if sc and sc.get("strain") is not None: stn[p(c["start"]).date()] = sc["strain"]

def w(nombre, filas, cols):
    with open(os.path.join(OUT,nombre),"w",newline="") as f:
        wr = csv.DictWriter(f, fieldnames=cols); wr.writeheader(); wr.writerows(filas)
    print(nombre, len(filas), "filas")

# 1. diario: ultimos 90 dias
hoy = max(rec); desde = hoy - dt.timedelta(days=89)
diario = [{"fecha": x.isoformat(),
           "recuperacion": round(rec[x]["recovery_score"]),
           "hrv": round(rec[x]["hrv_rmssd_milli"]),
           "fc_reposo": round(rec[x]["resting_heart_rate"]),
           "sueno_h": round(sue[x],1) if x in sue else "",
           "esfuerzo": round(stn[x],1) if x in stn else ""}
          for x in sorted(k for k in rec if k >= desde)]
w("diario.csv", diario, ["fecha","recuperacion","hrv","fc_reposo","sueno_h","esfuerzo"])

# 2. meses: ultimos 7 meses
pm = collections.defaultdict(list)
for x in sorted(rec): pm[x.strftime("%Y-%m")].append(x)
meses = []
for m in sorted(pm)[-7:]:
    L = pm[m]
    meses.append({"mes": m,
        "recuperacion": round(st.mean(rec[x]["recovery_score"] for x in L),1),
        "dias_rojo": sum(1 for x in L if rec[x]["recovery_score"] < 34),
        "hrv": round(st.mean(rec[x]["hrv_rmssd_milli"] for x in L),1),
        "fc_reposo": round(st.mean(rec[x]["resting_heart_rate"] for x in L),1),
        "sueno_h": round(st.mean(sue[x] for x in L if x in sue),1) if any(x in sue for x in L) else ""})
w("meses.csv", meses, ["mes","recuperacion","dias_rojo","hrv","fc_reposo","sueno_h"])

# 3. zonas al correr por mes
bym = collections.defaultdict(lambda:[0]*5)
for wk in d["workouts"]:
    sc = wk.get("score")
    if wk.get("sport_name")!="running" or not sc: continue
    zd = sc.get("zone_durations") or {}
    m = p(wk["start"]).strftime("%Y-%m")
    for i,k in enumerate(ZON): bym[m][i] += (zd.get(k) or 0)
zonas = []
for m in sorted(bym)[-6:]:
    z = bym[m]; t = sum(z)
    if t < 600000: continue
    zonas.append({"mes": m, "minutos": round(t/60000),
        **{f"z{i+1}": round(100*z[i]/t) for i in range(5)}})
w("zonas.csv", zonas, ["mes","minutos","z1","z2","z3","z4","z5"])

# 4. corridas: carreras con distancia, ultimos 120 dias
limite = hoy - dt.timedelta(days=120)
corridas = []
for wk in sorted(d["workouts"], key=lambda x: x["start"]):
    sc = wk.get("score")
    if wk.get("sport_name")!="running" or not sc: continue
    f = p(wk["start"]).date()
    if f < limite: continue
    km = (sc.get("distance_meter") or 0)/1000
    mins = (p(wk["end"])-p(wk["start"])).total_seconds()/60
    zd = sc.get("zone_durations") or {}
    tz_tot = sum((zd.get(k) or 0) for k in ZON)
    corridas.append({"fecha": f.isoformat(), "km": round(km,2) if km else "",
        "minutos": round(mins,1),
        "ritmo_min_km": round(mins/km,2) if km > 1 else "",
        "fc_prom": sc.get("average_heart_rate"), "fc_max": sc.get("max_heart_rate"),
        "esfuerzo": round(sc["strain"],1),
        "pct_z2": round(100*(zd.get("zone_two_milli") or 0)/tz_tot) if tz_tot else ""})
w("corridas.csv", corridas, ["fecha","km","minutos","ritmo_min_km","fc_prom","fc_max","esfuerzo","pct_z2"])

# 5. carga por deporte, ultimos 30 dias
l30 = hoy - dt.timedelta(days=29)
dep = collections.defaultdict(lambda: {"sesiones":0,"minutos":0.0,"esfuerzo":0.0})
for wk in d["workouts"]:
    sc = wk.get("score")
    if not sc: continue
    f = p(wk["start"]).date()
    if f < l30 or f > hoy: continue
    k = wk.get("sport_name") or "otro"
    dep[k]["sesiones"] += 1
    dep[k]["minutos"] += (p(wk["end"])-p(wk["start"])).total_seconds()/60
    dep[k]["esfuerzo"] += sc.get("strain") or 0
ES = {"golf":"Golf","running":"Correr","weightlifting":"Pesas","cycling":"Bici","spin":"Spinning",
      "hiit":"HIIT","walking":"Caminar","activity":"Activacion","functional-fitness":"Funcional",
      "powerlifting":"Fuerza","tennis":"Tenis","dance":"Baile"}
carga = [{"deporte": ES.get(k,k.capitalize()), "sesiones": v["sesiones"],
          "minutos": round(v["minutos"]), "esfuerzo": round(v["esfuerzo"],1)}
         for k,v in sorted(dep.items(), key=lambda kv:-kv[1]["minutos"])]
w("carga.csv", carga, ["deporte","sesiones","minutos","esfuerzo"])

# 6. metas
metas = [
 {"meta":"Cero dias en rojo por mes","unidad":"dias","actual":meses[-1]["dias_rojo"],"objetivo":0,"fecha_limite":"2027-03-31","direccion":"bajar"},
 {"meta":"VO2max","unidad":"ml/kg/min","actual":58,"objetivo":62,"fecha_limite":"2027-03-31","direccion":"subir"},
 {"meta":"Tiempo corriendo en Z2","unidad":"%","actual":zonas[-1]["z2"],"objetivo":50,"fecha_limite":"2027-01-31","direccion":"subir"},
 {"meta":"HRV promedio","unidad":"ms","actual":meses[-1]["hrv"],"objetivo":144,"fecha_limite":"2027-03-31","direccion":"subir"},
 {"meta":"FC en reposo","unidad":"lpm","actual":meses[-1]["fc_reposo"],"objetivo":47.5,"fecha_limite":"2027-03-31","direccion":"bajar"},
 {"meta":"5k","unidad":"min","actual":26.8,"objetivo":21.67,"fecha_limite":"2028-05-31","direccion":"bajar"},
]
w("metas.csv", metas, ["meta","unidad","actual","objetivo","fecha_limite","direccion"])

# 7. plan
plan = list(csv.DictReader(open("data/plan.csv")))
w("plan.csv", [{"fecha":r["fecha"],"sesion":r["sesion"],"km":r["km"],"objetivo":r["objetivo"]} for r in plan],
  ["fecha","sesion","km","objetivo"])

# 8. suplementos
sup = list(csv.DictReader(open("data/suplementos.csv")))
w("suplementos.csv", [{"suplemento":r["suplemento"],"dosis":r["dosis"],"cuando":r["cuando"],
   "certificacion":r["certificacion_antidopaje"],"estado":r["estado"]} for r in sup],
  ["suplemento","dosis","cuando","certificacion","estado"])

print("\n--- resumen ---")
print("ultimo dia:", hoy, "rec", round(rec[hoy]["recovery_score"]), "hrv", round(rec[hoy]["hrv_rmssd_milli"]), "fcr", round(rec[hoy]["resting_heart_rate"]))
print("mes actual:", meses[-1])
print("zonas mes actual:", zonas[-1])
print("dias de datos diarios:", len(diario))
