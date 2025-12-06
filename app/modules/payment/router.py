from fastapi import APIRouter, Depends, HTTPException, Request, Header
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.core.db import get_db
from app.core.security import get_current_user
from app.modules.auth.models import User
from app.modules.payment.schemas import (
    PaymentInitiate,
    PaymentResponse,
    TransactionResponse,
)
from app.modules.payment.service import PaystackService
from app.modules.payment.models import Transaction

router = APIRouter(prefix="/payments", tags=["Payments"])


@router.post("/paystack/initiate", response_model=PaymentResponse)
async def initiate_payment(
    payload: PaymentInitiate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if payload.amount <= 0:
        raise HTTPException(status_code=400, detail="Amount must be positive")

    txn = await PaystackService.initiate_transaction(
        db=db, user=current_user, amount_kobo=payload.amount
    )

    return {
        "data": {
            "reference": txn.reference,
            "authorization_url": txn.paystack_authorization_url,
        }
    }


@router.post("/paystack/webhook")
async def paystack_webhook(
    request: Request,
    x_paystack_signature: str = Header(None),
    db: AsyncSession = Depends(get_db),
):
    payload_bytes = await request.body()

    is_valid = PaystackService.verify_webhook_signature(
        payload_bytes, x_paystack_signature
    )
    if not is_valid:
        raise HTTPException(status_code=400, detail="Invalid Signature")

    try:
        event_data = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid JSON")

    await PaystackService.process_webhook(db, event_data)
    return {"data": {"status": True}}


@router.get("/paystack/callback", response_model=TransactionResponse)
async def payment_callback(
    reference: str, trxref: str = None, db: AsyncSession = Depends(get_db)
):
    """
    Handles the redirect from Paystack.
    """
    if not reference:
        raise HTTPException(status_code=400, detail="No reference provided")

    txn = await PaystackService.verify_transaction(db, reference)

    if not txn:
        raise HTTPException(status_code=404, detail="Transaction not found")

    return {"data": txn}


@router.get("/history", response_model=TransactionResponse)
async def list_transactions(
    current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)
):
    """
    Returns all transactions for the logged-in user.
    """
    stmt = (
        select(Transaction)
        .where(Transaction.user_id == current_user.id)
        .order_by(Transaction.created_at.desc())
    )
    result = await db.execute(stmt)
    transactions = result.scalars().all()

    return {"data": transactions}


@router.get("/{reference}/status", response_model=TransactionResponse)
async def check_status(
    reference: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(Transaction).where(Transaction.reference == reference)
    result = await db.execute(stmt)
    txn = result.scalar_one_or_none()

    if not txn:
        raise HTTPException(status_code=404, detail="Transaction not found")

    if txn.user_id != current_user.id:
        raise HTTPException(
            status_code=403, detail="Not authorized to view this transaction"
        )

    return {"data": txn}
