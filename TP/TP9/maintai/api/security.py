"""Authentification par clé API (en-tête X-API-Key) et rôles : technicien ou admin."""
import secrets
from typing import Annotated

from fastapi import Depends, Header, HTTPException, status

from maintai.config import get_settings


def require_api_key(x_api_key: str | None = Header(default=None)) -> str:
    """Refuse la requête si la clé est absente ou fausse ; sinon rend le rôle de la clé."""
    s = get_settings()
    if s.api_key is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="MAINTAI_API_KEY n'est pas configurée sur le serveur",
        )
    if s.admin_key and s.admin_key == s.api_key:
        raise HTTPException(status_code=500, detail="Les deux rôles exigent des clés distinctes")
    if x_api_key and s.admin_key and secrets.compare_digest(x_api_key.encode(), s.admin_key.encode()):
        return "admin"
    if x_api_key is not None and secrets.compare_digest(x_api_key.encode(), s.api_key.encode()):
        return "technicien"
    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Clé API absente ou invalide")


def require_admin(role: Annotated[str, Depends(require_api_key)]) -> str:
    """Une clé valide ne suffit pas : il faut la clé admin (403 sinon)."""
    if role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Accès réservé à l'administrateur")
    return role
