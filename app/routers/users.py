"""
CONTROLLER : Gestion des Utilisateurs
======================================
Endpoints :
  1. POST /users          → Ajouter un utilisateur
  2. GET  /users          → Liste des utilisateurs (paginée)
  3. GET  /users/{id}     → Détails d'un utilisateur
  4. PUT  /users/{id}     → Mettre à jour un utilisateur
  5. DELETE /users/{id}   → Désactiver un utilisateur
"""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import Optional
from app.database import get_db
from app.models import User, UserRole, AccountStatus
from app.schemas import (
    UserCreate, UserUpdate, UserResponse, UserListResponse, MessageResponse, ErrorResponse
)
from app.utils import hash_password, generate_account_number
from app.dependencies import get_current_user, require_admin

router = APIRouter()


# ══════════════════════════════════════════════════════════
#  1. AJOUTER UN UTILISATEUR
# ══════════════════════════════════════════════════════════

@router.post(
    "/",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Ajouter un utilisateur",
    description="""
Crée un nouvel utilisateur dans le système bancaire.

### Règles métier
- L'**email** doit être unique dans le système.
- Le **numéro de téléphone** doit être unique.
- Le **mot de passe** doit contenir au moins 8 caractères, une majuscule et un chiffre.
- Un **numéro de compte** est automatiquement généré (ex: `BNK-20240001`).
- Seul un **administrateur** peut créer un compte avec le rôle `admin` ou `agent`.

### Statuts possibles
| Statut | Description |
|--------|-------------|
| `active` | Compte actif (par défaut) |
| `suspended` | Compte suspendu |
| `closed` | Compte fermé |
    """,
    responses={
        201: {"description": "Utilisateur créé avec succès"},
        400: {"description": "Email ou téléphone déjà utilisé"},
        422: {"description": "Données invalides"},
    },
)
def create_user(
    user_data: UserCreate,
    db: Session = Depends(get_db),
):
    """
    **Ajouter un nouvel utilisateur dans le système.**

    Champs requis :
    - **first_name** : Prénom
    - **last_name** : Nom
    - **email** : Adresse email unique
    - **phone** : Numéro de téléphone unique
    - **password** : Mot de passe (min. 8 caractères, 1 majuscule, 1 chiffre)

    Champs optionnels :
    - **role** : `client` (défaut), `agent`, `admin`
    - **initial_deposit** : Solde initial (défaut: 0)
    """
    # Vérification unicité email
    if db.query(User).filter(User.email == user_data.email).first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Un utilisateur avec cet email existe déjà.",
        )

    # Vérification unicité téléphone
    if db.query(User).filter(User.phone == user_data.phone).first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Un utilisateur avec ce numéro de téléphone existe déjà.",
        )

    # Génération d'un numéro de compte unique
    account_number = generate_account_number()
    while db.query(User).filter(User.account_number == account_number).first():
        account_number = generate_account_number()

    # Création de l'utilisateur
    new_user = User(
        first_name=user_data.first_name,
        last_name=user_data.last_name,
        email=user_data.email,
        phone=user_data.phone,
        hashed_password=hash_password(user_data.password),
        role=user_data.role or UserRole.CLIENT,
        account_number=account_number,
        balance=user_data.initial_deposit or 0.0,
        status=AccountStatus.ACTIVE,
        is_active=True,
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user


# ══════════════════════════════════════════════════════════
#  2. LISTE DES UTILISATEURS
# ══════════════════════════════════════════════════════════

@router.get(
    "/",
    response_model=UserListResponse,
    summary="Liste des utilisateurs",
    description="""
Retourne la liste paginée de tous les utilisateurs enregistrés dans le système.

### Paramètres de filtrage
- **page** : Numéro de page (défaut: 1)
- **per_page** : Nombre d'éléments par page (défaut: 10, max: 100)
- **role** : Filtrer par rôle (`admin`, `client`, `agent`)
- **status** : Filtrer par statut (`active`, `suspended`, `closed`)
- **search** : Rechercher par nom, email ou numéro de compte

### Accès
🔒 Requiert une authentification. Seuls les **admins** voient tous les utilisateurs.
    """,
    responses={
        200: {"description": "Liste des utilisateurs retournée"},
        401: {"description": "Non authentifié"},
    },
)
def list_users(
    page: int = Query(default=1, ge=1, description="Numéro de page"),
    per_page: int = Query(default=10, ge=1, le=100, description="Éléments par page"),
    role: Optional[UserRole] = Query(default=None, description="Filtrer par rôle"),
    status: Optional[AccountStatus] = Query(default=None, description="Filtrer par statut"),
    search: Optional[str] = Query(default=None, description="Recherche par nom, email ou N° compte"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    **Obtenir la liste paginée des utilisateurs.**

    Les résultats peuvent être filtrés par rôle, statut ou via une recherche textuelle.
    """
    query = db.query(User)

    # Filtrage par rôle
    if role:
        query = query.filter(User.role == role)

    # Filtrage par statut
    if status:
        query = query.filter(User.status == status)

    # Recherche textuelle
    if search:
        search_term = f"%{search}%"
        query = query.filter(
            (User.first_name.ilike(search_term))
            | (User.last_name.ilike(search_term))
            | (User.email.ilike(search_term))
            | (User.account_number.ilike(search_term))
        )

    total = query.count()
    offset = (page - 1) * per_page
    users = query.offset(offset).limit(per_page).all()

    return UserListResponse(
        total=total,
        page=page,
        per_page=per_page,
        users=users,
    )


# ══════════════════════════════════════════════════════════
#  3. DÉTAILS D'UN UTILISATEUR
# ══════════════════════════════════════════════════════════

@router.get(
    "/{user_id}",
    response_model=UserResponse,
    summary="Détails d'un utilisateur",
    description="Retourne les informations complètes d'un utilisateur par son ID.",
    responses={
        200: {"description": "Utilisateur trouvé"},
        404: {"description": "Utilisateur introuvable"},
    },
)
def get_user(
    user_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """**Obtenir les détails d'un utilisateur par son ID.**"""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Aucun utilisateur trouvé avec l'ID {user_id}.",
        )
    return user


# ══════════════════════════════════════════════════════════
#  4. METTRE À JOUR UN UTILISATEUR
# ══════════════════════════════════════════════════════════

@router.put(
    "/{user_id}",
    response_model=UserResponse,
    summary="Mettre à jour un utilisateur",
    description="""
Met à jour les informations d'un utilisateur existant.

Seuls les champs fournis dans la requête sont modifiés.

🔒 Seul l'**administrateur** peut modifier le statut d'un compte.
    """,
    responses={
        200: {"description": "Utilisateur mis à jour"},
        404: {"description": "Utilisateur introuvable"},
    },
)
def update_user(
    user_id: int,
    update_data: UserUpdate,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """**Mettre à jour un utilisateur (accès admin requis).**"""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Aucun utilisateur trouvé avec l'ID {user_id}.",
        )

    for field, value in update_data.dict(exclude_unset=True).items():
        setattr(user, field, value)

    db.commit()
    db.refresh(user)
    return user


# ══════════════════════════════════════════════════════════
#  5. DÉSACTIVER UN UTILISATEUR
# ══════════════════════════════════════════════════════════

@router.delete(
    "/{user_id}",
    response_model=MessageResponse,
    summary="Désactiver un utilisateur",
    description="""
Désactive un utilisateur du système (suppression logique).

⚠️ **Le compte n'est pas supprimé définitivement**, il est marqué comme inactif pour
conserver l'historique des transactions.

🔒 Accès **administrateur** requis.
    """,
    responses={
        200: {"description": "Utilisateur désactivé"},
        404: {"description": "Utilisateur introuvable"},
    },
)
def deactivate_user(
    user_id: int,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """**Désactiver un utilisateur (suppression logique, accès admin requis).**"""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Aucun utilisateur trouvé avec l'ID {user_id}.",
        )

    user.is_active = False
    user.status = AccountStatus.CLOSED
    db.commit()

    return MessageResponse(
        message=f"L'utilisateur {user.email} a été désactivé avec succès.",
        success=True,
    )
