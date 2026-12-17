"""Authentification par clé API (en-tête X-API-Key) et rôles : technicien ou admin."""
import os
import secrets
from typing import Annotated

from fastapi import Depends, Header, HTTPException, status

from maintai.config import get_settings


def require_api_key(x_api_key: str | None = Header(default=None)) -> str:
    """Refuse la requête si la clé est absente ou fausse ; sinon rend le rôle de la clé."""
    s = get_settings()
    clients = [(s.api_key, "technicien"), (s.admin_key, "admin")]
    for name, value in os.environ.items():
        if name.startswith("MAINTAI_CLIENT_TECH_"):
            clients.append((value, "technicien"))
        elif name.startswith("MAINTAI_CLIENT_ADMIN_"):
            clients.append((value, "admin"))
    keys = [key for key, _ in clients if key]
    if not keys or len(set(keys)) != len(keys):
        raise HTTPException(status_code=500, detail="Configuration des clés absente ou ambiguë")
    for key, role in clients:
        if key and x_api_key and secrets.compare_digest(x_api_key.encode(), key.encode()):
            return role
    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Clé API absente ou invalide")


def require_admin(role: Annotated[str, Depends(require_api_key)]) -> str:
    """Une clé valide ne suffit pas : il faut la clé admin (403 sinon)."""
    if role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Accès réservé à l'administrateur")
    return role
