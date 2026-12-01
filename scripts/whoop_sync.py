#!/usr/bin/env python3
"""Baja los datos de WHOOP directo de su API oficial.

Uso:
    python3 scripts/whoop_sync.py            # ultimos 30 dias, se mezclan con lo que ya hay
    python3 scripts/whoop_sync.py --full     # historia completa (tarda mas)
    python3 scripts/whoop_sync.py --dias 90  # ultimos 90 dias

Guarda en data/whoop/whoop_data.json con la misma estructura de siempre.
Las credenciales viven en data/whoop_auth.json. El refresh token de WHOOP
ROTA en cada uso: por eso el script lo vuelve a guardar en cuanto lo recibe.
"""
import datetime as dt
import json
import pathlib
import sys
import time
import urllib.parse
import urllib.request

RAIZ = pathlib.Path(__file__).resolve().parent.parent
AUTH = RAIZ / "data" / "whoop_auth.json"
SALIDA = RAIZ / "data" / "whoop" / "whoop_data.json"

TOKEN_URL = "https://api.prod.whoop.com/oauth/oauth2/token"
API = "https://api.prod.whoop.com/developer/v2"

COLECCIONES = {           # llave en el JSON -> ruta en la API
    "cycles": "cycle",
    "recovery": "recovery",
    "sleep": "activity/sleep",
    "workouts": "activity/workout",
}
LLAVE_ID = {"cycles": "id", "recovery": "cycle_id", "sleep": "id", "workouts": "id"}


def pedir(url, datos=None, token=None):
    cuerpo = urllib.parse.urlencode(datos).encode() if datos else None
    # Cloudflare rechaza el agente por defecto de Python (error 1010).
    cabeceras = {"User-Agent": "whoop-sync/1.0", "Accept": "application/json"}
    if token:
        cabeceras["Authorization"] = f"Bearer {token}"
    if datos:
        cabeceras["Content-Type"] = "application/x-www-form-urlencoded"
    req = urllib.request.Request(url, data=cuerpo, headers=cabeceras)
    for intento in range(4):
        try:
            with urllib.request.urlopen(req, timeout=45) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            if e.code == 429 and intento < 3:       # rate limit: 100 por minuto
                time.sleep(20)
                continue
            raise SystemExit(f"Error {e.code} en {url}\n{e.read().decode()[:400]}")
        except Exception:
            if intento < 3:
                time.sleep(3)
                continue
            raise


def token_de_acceso():
    """Renueva el acceso y GUARDA el refresh token nuevo antes de hacer nada mas."""
    if not AUTH.exists():
        raise SystemExit(f"Falta {AUTH}. Ahi van client_id, client_secret y refresh_token.")
    cred = json.loads(AUTH.read_text())
    r = pedir(TOKEN_URL, {
        "grant_type": "refresh_token",
        "refresh_token": cred["refresh_token"],
        "client_id": cred["client_id"],
        "client_secret": cred["client_secret"],
        "scope": "offline",
    })
    cred["refresh_token"] = r["refresh_token"]
    cred["ultima_renovacion"] = dt.datetime.now().isoformat(timespec="seconds")
    AUTH.write_text(json.dumps(cred, indent=2) + "\n")
    return r["access_token"]


def traer(ruta, token, desde=None):
    registros, siguiente, paginas = [], None, 0
    while True:
        q = {"limit": 25}
        if desde:
            q["start"] = desde
        if siguiente:
            q["nextToken"] = siguiente
        d = pedir(f"{API}/{ruta}?{urllib.parse.urlencode(q)}", token=token)
        registros += d.get("records", [])
        siguiente = d.get("next_token")
        paginas += 1
        if not siguiente:
            return registros
        if paginas % 80 == 0:       # no pasarse de 100 peticiones por minuto
            time.sleep(60)


def main():
    completo = "--full" in sys.argv
    dias = 30
    if "--dias" in sys.argv:
        dias = int(sys.argv[sys.argv.index("--dias") + 1])

    token = token_de_acceso()
    desde = None if completo else (
        dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=dias)
    ).strftime("%Y-%m-%dT%H:%M:%S.000Z")

    viejo = json.loads(SALIDA.read_text()) if SALIDA.exists() else {}
    datos = {
        "profile": pedir(f"{API}/user/profile/basic", token=token),
        "body": pedir(f"{API}/user/measurement/body", token=token),
    }

    for llave, ruta in COLECCIONES.items():
        nuevos = traer(ruta, token, desde)
        idk = LLAVE_ID[llave]
        mezcla = {r[idk]: r for r in viejo.get(llave, [])}
        antes = len(mezcla)
        mezcla.update({r[idk]: r for r in nuevos})
        datos[llave] = sorted(mezcla.values(), key=lambda r: r.get("start") or r.get("created_at") or "")
        print(f"{llave:10} {len(nuevos):4} bajados  ->  {len(datos[llave])} en total (+{len(mezcla)-antes})")

    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    SALIDA.write_text(json.dumps(datos))
    print(f"\nGuardado en {SALIDA}")
    if datos["recovery"]:
        u = datos["recovery"][-1]
        s = u.get("score") or {}
        print(f"Ultima recuperacion: {u['created_at'][:10]}  "
              f"{s.get('recovery_score')}%  HRV {s.get('hrv_rmssd_milli')}  "
              f"FC reposo {s.get('resting_heart_rate')}")


if __name__ == "__main__":
    main()
