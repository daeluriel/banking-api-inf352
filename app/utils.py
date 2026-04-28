from passlib.context import CryptContext
from jose import JWTError, jwt
from datetime import datetime, timedelta
from typing import Optional
import random
import string
import os

# ─────────────────────────────────────────────
#  CONFIGURATION SÉCURITÉ
# ─────────────────────────────────────────────
# En production, définir SECRET_KEY dans les variables d'environnement Render
SECRET_KEY = os.environ.get("SECRET_KEY", "inf352-banking-secret-key-change-in-production-2024")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    """Hashe un mot de passe avec bcrypt."""
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Vérifie si un mot de passe correspond au hash."""
    return pwd_context.verify(plain_password, hashed_password)


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """Génère un token JWT."""
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def decode_token(token: str) -> Optional[dict]:
    """Décode et valide un token JWT."""
    try:
        return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except JWTError:
        return None


def generate_account_number() -> str:
    """Génère un numéro de compte bancaire unique."""
    year = datetime.now().year
    random_digits = "".join(random.choices(string.digits, k=6))
    return f"BNK-{year}{random_digits}"


def generate_transaction_reference() -> str:
    """Génère une référence de transaction unique."""
    date_str = datetime.now().strftime("%Y%m%d%H%M%S")
    random_suffix = "".join(random.choices(string.ascii_uppercase + string.digits, k=4))
    return f"TXN-{date_str}-{random_suffix}"
