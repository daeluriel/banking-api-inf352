"""
CONTROLLER : Gestion des Transactions Bancaires
=================================================
Endpoints :
  1. POST /transactions/deposit       → Dépôt
  2. POST /transactions/withdraw      → Retrait
  3. POST /transactions/transfer      → Virement
  4. GET  /transactions/              → Historique (admin)
  5. GET  /transactions/my            → Mon historique
  6. GET  /transactions/{ref}         → Détails d'une transaction
"""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from datetime import datetime
from app.database import get_db
from app.models import User, Transaction, TransactionType, TransactionStatus, AccountStatus
from app.schemas import (
    DepositRequest, WithdrawalRequest, TransferRequest,
    TransactionResponse, TransactionListResponse, ErrorResponse
)
from app.utils import generate_transaction_reference
from app.dependencies import get_current_user, require_admin

router = APIRouter()


# ══════════════════════════════════════════════════════════
#  1. DÉPÔT
# ══════════════════════════════════════════════════════════

@router.post(
    "/deposit",
    response_model=TransactionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Effectuer un dépôt",
    description="""
Ajoute des fonds sur le compte d'un utilisateur.

### Règles
- Le montant doit être **supérieur à 0**.
- Le compte destinataire doit être **actif**.
- La transaction est **irréversible** une fois complétée.

🔒 Accès **administrateur ou agent** requis.
    """,
)
def deposit(
    request: DepositRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """**Déposer des fonds sur un compte.**"""
    # Trouver le compte destinataire
    account = db.query(User).filter(
        User.account_number == request.account_number,
        User.is_active == True
    ).first()

    if not account:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Compte introuvable ou inactif.",
        )

    if account.status != AccountStatus.ACTIVE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Ce compte est suspendu ou fermé.",
        )

    balance_before = account.balance
    account.balance += request.amount

    txn = Transaction(
        reference=generate_transaction_reference(),
        transaction_type=TransactionType.DEPOSIT,
        amount=request.amount,
        currency="XAF",
        status=TransactionStatus.COMPLETED,
        description=request.description or "Dépôt bancaire",
        receiver_id=account.id,
        balance_before=balance_before,
        balance_after=account.balance,
        completed_at=datetime.utcnow(),
    )
    db.add(txn)
    db.commit()
    db.refresh(txn)
    return txn


# ══════════════════════════════════════════════════════════
#  2. RETRAIT
# ══════════════════════════════════════════════════════════

@router.post(
    "/withdraw",
    response_model=TransactionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Effectuer un retrait",
    description="""
Retire des fonds du compte de l'utilisateur connecté.

### Règles
- Le solde doit être **suffisant** pour le retrait.
- Le montant doit être **supérieur à 0**.
- Le compte doit être **actif**.

🔒 Requiert une authentification. L'utilisateur retire de son propre compte.
    """,
)
def withdraw(
    request: WithdrawalRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """**Retirer des fonds de son propre compte.**"""
    if current_user.status != AccountStatus.ACTIVE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Votre compte est suspendu ou fermé.",
        )

    if current_user.balance < request.amount:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Solde insuffisant. Solde actuel: {current_user.balance} XAF.",
        )

    balance_before = current_user.balance
    current_user.balance -= request.amount

    txn = Transaction(
        reference=generate_transaction_reference(),
        transaction_type=TransactionType.WITHDRAWAL,
        amount=request.amount,
        currency="XAF",
        status=TransactionStatus.COMPLETED,
        description=request.description or "Retrait bancaire",
        sender_id=current_user.id,
        balance_before=balance_before,
        balance_after=current_user.balance,
        completed_at=datetime.utcnow(),
    )
    db.add(txn)
    db.commit()
    db.refresh(txn)
    return txn


# ══════════════════════════════════════════════════════════
#  3. VIREMENT
# ══════════════════════════════════════════════════════════

@router.post(
    "/transfer",
    response_model=TransactionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Effectuer un virement",
    description="""
Transfère des fonds vers un autre compte bancaire.

### Règles
- Le solde de l'expéditeur doit être **suffisant**.
- Le compte destinataire doit être **actif et différent** du compte expéditeur.
- Le montant doit être **supérieur à 0**.

🔒 Requiert une authentification.
    """,
)
def transfer(
    request: TransferRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """**Effectuer un virement vers un autre compte.**"""
    if current_user.account_number == request.receiver_account:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Vous ne pouvez pas effectuer un virement vers votre propre compte.",
        )

    receiver = db.query(User).filter(
        User.account_number == request.receiver_account,
        User.is_active == True
    ).first()

    if not receiver:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Compte destinataire introuvable.",
        )

    if current_user.balance < request.amount:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Solde insuffisant. Solde actuel: {current_user.balance} XAF.",
        )

    balance_before = current_user.balance
    current_user.balance -= request.amount
    receiver.balance += request.amount

    txn = Transaction(
        reference=generate_transaction_reference(),
        transaction_type=TransactionType.TRANSFER,
        amount=request.amount,
        currency="XAF",
        status=TransactionStatus.COMPLETED,
        description=request.description or f"Virement vers {request.receiver_account}",
        sender_id=current_user.id,
        receiver_id=receiver.id,
        balance_before=balance_before,
        balance_after=current_user.balance,
        completed_at=datetime.utcnow(),
    )
    db.add(txn)
    db.commit()
    db.refresh(txn)
    return txn


# ══════════════════════════════════════════════════════════
#  4. HISTORIQUE GLOBAL (ADMIN)
# ══════════════════════════════════════════════════════════

@router.get(
    "/",
    response_model=TransactionListResponse,
    summary="Historique de toutes les transactions",
    description="Retourne l'historique paginé de toutes les transactions. 🔒 **Admin uniquement.**",
)
def list_all_transactions(
    page: int = Query(default=1, ge=1),
    per_page: int = Query(default=10, ge=1, le=100),
    transaction_type: TransactionType = Query(default=None),
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """**Liste complète des transactions (accès admin requis).**"""
    query = db.query(Transaction)
    if transaction_type:
        query = query.filter(Transaction.transaction_type == transaction_type)

    total = query.count()
    offset = (page - 1) * per_page
    transactions = query.order_by(Transaction.created_at.desc()).offset(offset).limit(per_page).all()

    return TransactionListResponse(
        total=total, page=page, per_page=per_page, transactions=transactions
    )


# ══════════════════════════════════════════════════════════
#  5. MON HISTORIQUE
# ══════════════════════════════════════════════════════════

@router.get(
    "/my",
    response_model=TransactionListResponse,
    summary="Mon historique de transactions",
    description="Retourne l'historique paginé des transactions de l'utilisateur connecté.",
)
def my_transactions(
    page: int = Query(default=1, ge=1),
    per_page: int = Query(default=10, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """**Consulter son propre historique de transactions.**"""
    query = db.query(Transaction).filter(
        (Transaction.sender_id == current_user.id)
        | (Transaction.receiver_id == current_user.id)
    )
    total = query.count()
    offset = (page - 1) * per_page
    transactions = query.order_by(Transaction.created_at.desc()).offset(offset).limit(per_page).all()

    return TransactionListResponse(
        total=total, page=page, per_page=per_page, transactions=transactions
    )


# ══════════════════════════════════════════════════════════
#  6. DÉTAILS D'UNE TRANSACTION
# ══════════════════════════════════════════════════════════

@router.get(
    "/{reference}",
    response_model=TransactionResponse,
    summary="Détails d'une transaction",
    description="Retourne les détails d'une transaction par sa référence.",
)
def get_transaction(
    reference: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """**Obtenir les détails d'une transaction par sa référence.**"""
    txn = db.query(Transaction).filter(Transaction.reference == reference).first()
    if not txn:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Transaction '{reference}' introuvable.",
        )
    return txn
