#!/usr/bin/env python3
"""Prepara TODO lo del Centro de Mando en un solo paso.

    python3 scripts/actualizar_tablero.py

Baja WHOOP, regenera los CSV del tablero, recalcula la curva y dice qué
cambió desde la última vez. Lo único que queda después es subir a
claude.ai los archivos que la salida marque como cambiados.
"""
import hashlib
import json
import pathlib
import subprocess
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
TAB = RAIZ / "dashboard"
HUELLAS = TAB / ".huellas.json"


def correr(*args):
    r = subprocess.run([sys.executable] + list(args), cwd=RAIZ, capture_output=True, text=True)
    if r.returncode:
        print(r.stdout[-1500:]); print(r.stderr[-1500:])
        raise SystemExit(f"Fallo: {' '.join(args)}")
    return r.stdout


def huella(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()[:16]


def main():
    print("1/4  Bajando WHOOP...")
    print("    ", correr("scripts/whoop_sync.py", "--dias", "14").strip().splitlines()[-1])

    antes = json.loads(HUELLAS.read_text()) if HUELLAS.exists() else {}

    print("2/4  Regenerando los CSV del tablero...")
    correr("scripts/generar_tablero.py")
    correr("scripts/whoop_diario.py")

    print("3/4  Recalculando la curva de rendimiento...")
    for linea in correr("scripts/curva_rendimiento.py").strip().splitlines()[-2:]:
        print("    ", linea)

    print("4/4  Comparando con la última subida...\n")
    ahora, cambiados = {}, []
    for p in sorted(TAB.glob("*.csv")):
        ahora[p.name] = huella(p)
        if antes.get(p.name) != ahora[p.name]:
            cambiados.append(p.name)
    HUELLAS.write_text(json.dumps(ahora, indent=2) + "\n")

    if not cambiados:
        print("Nada cambió. No hay que subir nada.")
        return
    print("CAMBIARON — hay que subir estos al artifact:")
    for n in cambiados:
        print("  ", n)
    print("\nLos demás quedan igual y no se tocan.")


if __name__ == "__main__":
    main()
