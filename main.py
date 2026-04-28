from fastapi import FastAPI
from fastapi.openapi.utils import get_openapi
from app.database import Base, engine
from app.routers import users, transactions, auth

# Create tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Banking Transaction Management API",
    description="""
## API de Gestion des Transactions Bancaires

Cette API permet de gérer les utilisateurs et les transactions bancaires de manière sécurisée.

### Fonctionnalités principales
- **Authentification** : Connexion sécurisée par JWT
- **Gestion des utilisateurs** : Ajout, liste, mise à jour, suppression
- **Transactions bancaires** : Dépôt, retrait, virement, historique
- **Interface Admin** : Supervision complète du système

### Sécurité
- Authentification JWT (Bearer Token)
- Hashage des mots de passe (bcrypt)
- Validation stricte des données (Pydantic)

### Codes d'erreur
| Code | Description |
|------|-------------|
| 400  | Requête invalide |
| 401  | Non authentifié |
| 403  | Accès refusé |
| 404  | Ressource introuvable |
| 422  | Données invalides |
| 500  | Erreur serveur |
    """,
    version="1.0.0",
    contact={
        "name": "INF352 - Équipe Dev",
        "email": "inf352@univ-yde.cm",
    },
    license_info={
        "name": "MIT License",
        "url": "https://opensource.org/licenses/MIT",
    },
    openapi_tags=[
        {
            "name": "auth",
            "description": "Opérations d'authentification et gestion des sessions",
        },
        {
            "name": "users",
            "description": "Gestion des utilisateurs : création, liste, mise à jour, suppression",
        },
        {
            "name": "transactions",
            "description": "Gestion des transactions bancaires : dépôt, retrait, virement",
        },
        {
            "name": "admin",
            "description": "Opérations réservées aux administrateurs",
        },
    ],
)

app.include_router(auth.router, prefix="/api/v1/auth", tags=["auth"])
app.include_router(users.router, prefix="/api/v1/users", tags=["users"])
app.include_router(transactions.router, prefix="/api/v1/transactions", tags=["transactions"])


@app.get("/", tags=["health"])
def root():
    """Point d'entrée de l'API - Vérification de l'état du serveur."""
    return {
        "message": "Banking Transaction API",
        "version": "1.0.0",
        "status": "running",
        "docs": "/docs",
        "redoc": "/redoc",
    }


@app.get("/health", tags=["health"])
def health_check():
    """Vérification de la santé de l'API."""
    return {"status": "healthy", "database": "connected"}
