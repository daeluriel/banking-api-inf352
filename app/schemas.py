from pydantic import BaseModel, EmailStr, Field, validator
from typing import Optional, List
from datetime import datetime
from app.models import UserRole, AccountStatus, TransactionType, TransactionStatus


# ─────────────────────────────────────────────
#  USER SCHEMAS
# ─────────────────────────────────────────────

class UserCreate(BaseModel):
    """Données pour créer un nouvel utilisateur."""
    first_name: str = Field(..., min_length=2, max_length=100, example="Jean")
    last_name: str = Field(..., min_length=2, max_length=100, example="Mbarga")
    email: EmailStr = Field(..., example="jean.mbarga@email.cm")
    phone: str = Field(..., min_length=9, max_length=20, example="+237 691234567")
    password: str = Field(..., min_length=8, example="MotDePasse123!")
    role: Optional[UserRole] = Field(default=UserRole.CLIENT, example="client")
    initial_deposit: Optional[float] = Field(default=0.0, ge=0, example=50000.0)

    @validator("password")
    def password_strength(cls, v):
        if not any(c.isupper() for c in v):
            raise ValueError("Le mot de passe doit contenir au moins une majuscule.")
        if not any(c.isdigit() for c in v):
            raise ValueError("Le mot de passe doit contenir au moins un chiffre.")
        return v

    class Config:
        schema_extra = {
            "example": {
                "first_name": "Jean",
                "last_name": "Mbarga",
                "email": "jean.mbarga@email.cm",
                "phone": "+237691234567",
                "password": "SecurePass1!",
                "role": "client",
                "initial_deposit": 50000.0,
            }
        }


class UserUpdate(BaseModel):
    """Données pour mettre à jour un utilisateur."""
    first_name: Optional[str] = Field(None, min_length=2, max_length=100)
    last_name: Optional[str] = Field(None, min_length=2, max_length=100)
    phone: Optional[str] = Field(None, min_length=9, max_length=20)
    status: Optional[AccountStatus] = None

    class Config:
        schema_extra = {
            "example": {
                "first_name": "Jean-Pierre",
                "phone": "+237699876543",
                "status": "active",
            }
        }


class UserResponse(BaseModel):
    """Données retournées pour un utilisateur."""
    id: int
    first_name: str
    last_name: str
    email: str
    phone: str
    role: UserRole
    account_number: str
    balance: float
    status: AccountStatus
    is_active: bool
    created_at: datetime
    updated_at: Optional[datetime]

    class Config:
        orm_mode = True
        schema_extra = {
            "example": {
                "id": 1,
                "first_name": "Jean",
                "last_name": "Mbarga",
                "email": "jean.mbarga@email.cm",
                "phone": "+237691234567",
                "role": "client",
                "account_number": "BNK-20240001",
                "balance": 50000.0,
                "status": "active",
                "is_active": True,
                "created_at": "2024-01-15T10:30:00",
                "updated_at": "2024-01-15T10:30:00",
            }
        }


class UserListResponse(BaseModel):
    """Réponse paginée pour la liste des utilisateurs."""
    total: int = Field(..., example=42)
    page: int = Field(..., example=1)
    per_page: int = Field(..., example=10)
    users: List[UserResponse]

    class Config:
        schema_extra = {
            "example": {
                "total": 42,
                "page": 1,
                "per_page": 10,
                "users": [],
            }
        }


# ─────────────────────────────────────────────
#  TRANSACTION SCHEMAS
# ─────────────────────────────────────────────

class DepositRequest(BaseModel):
    """Requête pour un dépôt."""
    account_number: str = Field(..., example="BNK-20240001")
    amount: float = Field(..., gt=0, example=100000.0)
    description: Optional[str] = Field(None, example="Dépôt initial")

    class Config:
        schema_extra = {
            "example": {
                "account_number": "BNK-20240001",
                "amount": 100000.0,
                "description": "Dépôt salaire du mois",
            }
        }


class WithdrawalRequest(BaseModel):
    """Requête pour un retrait."""
    amount: float = Field(..., gt=0, example=25000.0)
    description: Optional[str] = Field(None, example="Retrait espèces")

    class Config:
        schema_extra = {
            "example": {
                "amount": 25000.0,
                "description": "Retrait pour dépenses courantes",
            }
        }


class TransferRequest(BaseModel):
    """Requête pour un virement."""
    receiver_account: str = Field(..., example="BNK-20240002")
    amount: float = Field(..., gt=0, example=50000.0)
    description: Optional[str] = Field(None, example="Paiement loyer")

    class Config:
        schema_extra = {
            "example": {
                "receiver_account": "BNK-20240002",
                "amount": 50000.0,
                "description": "Remboursement dette",
            }
        }


class TransactionResponse(BaseModel):
    """Données retournées pour une transaction."""
    id: int
    reference: str
    transaction_type: TransactionType
    amount: float
    currency: str
    status: TransactionStatus
    description: Optional[str]
    balance_before: Optional[float]
    balance_after: Optional[float]
    created_at: datetime
    completed_at: Optional[datetime]

    class Config:
        orm_mode = True
        schema_extra = {
            "example": {
                "id": 10,
                "reference": "TXN-20240115-0001",
                "transaction_type": "deposit",
                "amount": 100000.0,
                "currency": "XAF",
                "status": "completed",
                "description": "Dépôt salaire",
                "balance_before": 0.0,
                "balance_after": 100000.0,
                "created_at": "2024-01-15T10:30:00",
                "completed_at": "2024-01-15T10:30:01",
            }
        }


class TransactionListResponse(BaseModel):
    """Réponse paginée pour l'historique des transactions."""
    total: int
    page: int
    per_page: int
    transactions: List[TransactionResponse]


# ─────────────────────────────────────────────
#  AUTH SCHEMAS
# ─────────────────────────────────────────────

class LoginRequest(BaseModel):
    """Données de connexion."""
    email: EmailStr = Field(..., example="jean.mbarga@email.cm")
    password: str = Field(..., example="SecurePass1!")

    class Config:
        schema_extra = {
            "example": {
                "email": "jean.mbarga@email.cm",
                "password": "SecurePass1!",
            }
        }


class TokenResponse(BaseModel):
    """Réponse d'authentification avec token JWT."""
    access_token: str
    token_type: str = "bearer"
    expires_in: int = Field(..., example=3600)
    user: UserResponse

    class Config:
        schema_extra = {
            "example": {
                "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                "token_type": "bearer",
                "expires_in": 3600,
                "user": {},
            }
        }


# ─────────────────────────────────────────────
#  GENERIC SCHEMAS
# ─────────────────────────────────────────────

class MessageResponse(BaseModel):
    """Réponse générique avec message."""
    message: str
    success: bool = True

    class Config:
        schema_extra = {"example": {"message": "Opération effectuée avec succès.", "success": True}}


class ErrorResponse(BaseModel):
    """Réponse d'erreur standardisée."""
    detail: str
    error_code: Optional[str] = None

    class Config:
        schema_extra = {
            "example": {
                "detail": "Utilisateur non trouvé.",
                "error_code": "USER_NOT_FOUND",
            }
        }
