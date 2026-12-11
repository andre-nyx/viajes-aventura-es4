"""Módulo de seguridad y cifrado de credenciales usando la librería oficial bcrypt."""

import re
import bcrypt


def validar_fortaleza_password(password: str) -> str:
    """
    Valida que la contraseña cumpla estándares mínimos de seguridad:
    - Mínimo 8 caracteres y máximo 72 bytes (límite técnico de bcrypt).
    - Al menos una letra mayúscula, una minúscula y un número.
    """
    if not isinstance(password, str) or not password.strip():
        raise ValueError("La contraseña no puede estar vacía.")

    if len(password) < 8:
        raise ValueError("La contraseña debe tener al menos 8 caracteres.")

    if len(password.encode("utf-8")) > 72:
        raise ValueError("La contraseña no puede superar los 72 bytes.")

    if not re.search(r"[A-Z]", password):
        raise ValueError("La contraseña debe incluir al menos una letra mayúscula.")

    if not re.search(r"[a-z]", password):
        raise ValueError("La contraseña debe incluir al menos una letra minúscula.")

    if not re.search(r"\d", password):
        raise ValueError("La contraseña debe incluir al menos un número.")

    return password


def encriptar_password(password_plano: str) -> str:
    """Genera un hash seguro con salt aleatorio utilizando bcrypt."""
    validar_fortaleza_password(password_plano)
    salt = bcrypt.gensalt(rounds=12)
    hash_bytes = bcrypt.hashpw(password_plano.encode("utf-8"), salt)
    return hash_bytes.decode("utf-8")


def verificar_password(password_plano: str, password_hash: str) -> bool:
    """Compara de forma segura una contraseña en texto plano contra su hash bcrypt."""
    if not password_plano or not password_hash:
        return False
    try:
        return bcrypt.checkpw(
            password_plano.encode("utf-8"),
            password_hash.encode("utf-8"),
        )
    except (ValueError, TypeError):
        return False