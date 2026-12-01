"""Cambia la contrasena de una usuaria desde la consola, por si se olvida. Solo funciona en esta computadora."""
import getpass
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import almacen as A  # noqa: E402

A.iniciar()
us = A.q("SELECT id, nombre, usuario FROM usuarios ORDER BY id")
if not us:
    print("Todavia no hay usuarias. Abre Bloom y crea tu perfil.")
    sys.exit()
for u in us:
    print(f"  {u['id']}. {u['nombre']} ({u['usuario']})")
uid = int(input("Numero de usuaria: ") or us[0]["id"])
n1 = getpass.getpass("Nueva contrasena: ")
n2 = getpass.getpass("Repite la contrasena: ")
if n1 != n2 or len(n1) < 6:
    print("No coinciden o tiene menos de 6 caracteres. No se cambio nada.")
else:
    A.cambiar_clave(uid, n1)
    print("Contrasena cambiada. Si Bloom estaba abierto, vuelve a entrar.")
