"""Gestión de usuarios: autenticación, carpetas personales, validación.

Sistema simple: nombre + contraseña almacenados localmente en data/users.json
No hay encriptación pesada (es local, offline). Cada usuario tiene su carpeta
en knowledge/users/{username}/ donde se guardan sus documentos.

SIN USUARIO MAESTRO: no existe ninguna credencial hardcodeada. Cada instalación
solo tiene los usuarios que su propietario crea localmente. (El antiguo
'gt_master' era un backdoor — su contraseña vivía en el código fuente público —
y fue purgado por seguridad.)
"""

import json
import hashlib
import shutil
from pathlib import Path
from datetime import datetime

from core.nlu import BASE_DIR, DATA_DIR


USERS_FILE = Path(DATA_DIR) / "users.json"
USERS_DIR  = Path(BASE_DIR) / "knowledge" / "users"


def _hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()[:32]


def _ensure_dirs():
    USERS_DIR.mkdir(parents=True, exist_ok=True)
    if not USERS_FILE.exists():
        with open(USERS_FILE, "w", encoding="utf-8") as f:
            json.dump({}, f)


# ── Autenticación ──────────────────────────────────────────────────────────

def login(username: str, password: str) -> dict:
    """Autentica un usuario regular contra data/users.json."""
    _ensure_dirs()

    with open(USERS_FILE, "r", encoding="utf-8") as f:
        users = json.load(f)

    if username not in users:
        return {"success": False, "message": "Usuario no encontrado"}

    if users[username]["password_hash"] != _hash_password(password):
        return {"success": False, "message": "Contraseña incorrecta"}

    return {
        "success": True,
        "message": f"Bienvenido, {username}",
        "user": {
            "username":  username,
            "folder":    users[username]["folder"],
            "is_master": False,
        },
    }


def create_user(username: str, password: str) -> dict:
    """Crea un nuevo usuario regular."""
    _ensure_dirs()

    if not username or len(username) < 3:
        return {"success": False, "message": "El nombre debe tener al menos 3 caracteres"}

    if not password or len(password) < 4:
        return {"success": False, "message": "La contraseña debe tener al menos 4 caracteres"}

    if not all(c.isalnum() or c in "-_" for c in username):
        return {"success": False, "message": "Solo letras, números, - y _"}

    with open(USERS_FILE, "r", encoding="utf-8") as f:
        users = json.load(f)

    if username in users:
        return {"success": False, "message": f"El usuario '{username}' ya existe"}

    # Crea carpeta propia del usuario
    user_dir = USERS_DIR / username
    user_dir.mkdir(parents=True, exist_ok=True)

    users[username] = {
        "password_hash": _hash_password(password),
        "created":       datetime.now().isoformat(),
        "folder":        str(user_dir),
    }

    with open(USERS_FILE, "w", encoding="utf-8") as f:
        json.dump(users, f, indent=2, ensure_ascii=False)

    return {
        "success": True,
        "message": f"Usuario '{username}' creado",
        "user": {"username": username, "folder": str(user_dir), "is_master": False},
    }


def get_user_folder(username: str) -> Path:
    """Devuelve la carpeta personal del usuario, o None si no existe."""
    _ensure_dirs()
    with open(USERS_FILE, "r", encoding="utf-8") as f:
        users = json.load(f)

    if username not in users:
        return None

    folder = Path(users[username]["folder"])
    try:
        folder.relative_to(USERS_DIR)   # previene path traversal
    except ValueError:
        return None

    return folder


def list_users() -> list:
    """Lista todos los usuarios regulares (sin contraseñas)."""
    _ensure_dirs()
    with open(USERS_FILE, "r", encoding="utf-8") as f:
        users = json.load(f)

    result = []
    for u, data in users.items():
        result.append({
            "username":  u,
            "created":   data["created"],
            "folder":    data["folder"],
            "is_master": False,
        })
    return result


def delete_user(username: str, password: str) -> dict:
    """Elimina un usuario regular (requiere su propia contraseña)."""
    _ensure_dirs()
    auth = login(username, password)
    if not auth["success"]:
        return auth

    with open(USERS_FILE, "r", encoding="utf-8") as f:
        users = json.load(f)

    if username not in users:
        return {"success": False, "message": "Usuario no encontrado"}

    del users[username]
    with open(USERS_FILE, "w", encoding="utf-8") as f:
        json.dump(users, f, indent=2, ensure_ascii=False)

    return {"success": True, "message": f"Usuario '{username}' eliminado"}


def user_exists(username: str) -> bool:
    _ensure_dirs()
    with open(USERS_FILE, "r", encoding="utf-8") as f:
        users = json.load(f)
    return username in users


def is_master(username: str) -> bool:
    """Conservado por compatibilidad de API. Ya no existe usuario maestro:
    devuelve siempre False (no hay credencial con privilegios elevados)."""
    return False
