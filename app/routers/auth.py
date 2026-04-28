from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import User
from app.schemas import LoginRequest, TokenResponse
from app.utils import verify_password, create_access_token
from datetime import timedelta

router = APIRouter()


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Connexion utilisateur",
    description="""
Authentifie un utilisateur et retourne un token JWT.

**Le token doit être inclus dans toutes les requêtes protégées** sous la forme :
```
Authorization: Bearer <token>
```
    """,
    responses={
        200: {"description": "Connexion réussie, token retourné"},
        401: {"description": "Email ou mot de passe incorrect"},
        403: {"description": "Compte suspendu ou désactivé"},
    },
)
def login(request: LoginRequest, db: Session = Depends(get_db)):
    """Authentification par email et mot de passe."""
    user = db.query(User).filter(User.email == request.email).first()

    if not user or not verify_password(request.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email ou mot de passe incorrect.",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Ce compte a été désactivé. Contactez l'administrateur.",
        )

    token = create_access_token(
        data={"sub": str(user.id), "role": user.role},
        expires_delta=timedelta(hours=1),
    )

    return TokenResponse(
        access_token=token,
        token_type="bearer",
        expires_in=3600,
        user=user,
    )
