"""Authentification par clé API et rôles."""
import secrets
from typing import Annotated

from fastapi import Depends, Header, HTTPException, status

from Regragui_Nisrine.TP9.maintai.config import get_settings


def require_api_key(x_api_key: str | None = Header(default=None)) -> str:
    s = get_settings()

    if s.api_key is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="MAINTAI_API_KEY n'est pas configurée sur le serveur",
        )

    if x_api_key is not None:
        if s.admin_key is not None and secrets.compare_digest(
            x_api_key, s.admin_key
        ):
            return "admin"

        if secrets.compare_digest(x_api_key, s.api_key):
            return "technicien"

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Clé API absente ou invalide",
    )


def require_admin(role: Annotated[str, Depends(require_api_key)]) -> str:
    if role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Accès réservé à l'administrateur",
        )

    return role