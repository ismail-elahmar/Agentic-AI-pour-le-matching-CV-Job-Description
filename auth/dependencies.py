
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from auth.security import decode_access_token
from database import get_user_by_id

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme)
):
    if credentials is None:
        raise HTTPException(
            status_code=401,
            detail="Vous devez vous connecter."
        )

    payload = decode_access_token(credentials.credentials)

    if not payload or not payload.get("sub"):
        raise HTTPException(
            status_code=401,
            detail="Session invalide ou expirée."
        )

    try:
        user_id = int(payload["sub"])
    except (ValueError, TypeError):
        raise HTTPException(401, "Token invalide.")

    user = get_user_by_id(user_id)

    if not user:
        raise HTTPException(401, "Utilisateur introuvable.")

    return user


def require_candidate(user=Depends(get_current_user)):
    if user["role"] != "candidate":
        raise HTTPException(
            status_code=403,
            detail="Accès réservé aux candidats."
        )
    return user


def require_admin(user=Depends(get_current_user)):
    if user["role"] != "admin":
        raise HTTPException(
            status_code=403,
            detail="Accès réservé aux administrateurs."
        )
    return user
