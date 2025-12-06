import hmac
import hashlib
import uuid
import httpx
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.core.config import settings
from app.modules.payment.models import Transaction
from app.modules.auth.models import User


class PaystackService:
    BASE_URL = settings.PAYSTACK_BASE_URL
    HEADERS = {
        "Authorization": f"Bearer {settings.PAYSTACK_SECRET_KEY}",
        "Content-Type": "application/json",
    }

    @classmethod
    async def initiate_transaction(cls, db: AsyncSession, user: User, amount_kobo: int):
        """
        1. Creates a pending transaction in our DB.
        2. Calls Paystack API to initialize payment.
        3. Updates DB with authorization URL.
        """
        reference = f"txn_{uuid.uuid4().hex[:12]}"

        txn = Transaction(
            user_id=user.id, reference=reference, amount=amount_kobo, status="pending"
        )
        db.add(txn)
        await db.commit()

        # Call Paystack API
        async with httpx.AsyncClient() as client:
            payload = {
                "email": user.email,
                "amount": amount_kobo,
                "reference": reference,
                "callback_url": "http://localhost:8000/payments/paystack/callback",
            }

            try:
                response = await client.post(
                    f"{cls.BASE_URL}/transaction/initialize",
                    json=payload,
                    headers=cls.HEADERS,
                )
                response.raise_for_status()
                data = response.json().get("data", {})
            except httpx.HTTPStatusError as e:
                raise HTTPException(
                    status_code=400, detail=f"Paystack API Error: {e.response.text}"
                )
            except httpx.RequestError:
                raise HTTPException(
                    status_code=500, detail="Failed to connect to payment provider"
                )

        # Update Transaction with the URL provided by Paystack
        txn.paystack_authorization_url = data.get("authorization_url")
        await db.commit()
        await db.refresh(txn)

        return txn

    @classmethod
    def verify_webhook_signature(
        cls, payload_bytes: bytes, signature_header: str
    ) -> bool:
        """
        Verifies that the webhook request actually came from Paystack.
        """
        if not signature_header:
            return False

        hash_object = hmac.new(
            settings.PAYSTACK_SECRET_KEY.encode("utf-8"),
            msg=payload_bytes,
            digestmod=hashlib.sha512,
        )
        expected_signature = hash_object.hexdigest()
        return hmac.compare_digest(expected_signature, signature_header)

    @classmethod
    async def process_webhook(cls, db: AsyncSession, event_data: dict):
        """
        Parses Paystack event and updates transaction status.
        """
        event_type = event_data.get("event")
        data = event_data.get("data", {})
        reference = data.get("reference")

        if not reference:
            return

        stmt = select(Transaction).where(Transaction.reference == reference)
        result = await db.execute(stmt)
        txn = result.scalar_one_or_none()

        if not txn:
            return

        if event_type == "charge.success":
            txn.status = "success"
        elif event_type == "charge.failed":
            txn.status = "failed"

        await db.commit()

    @classmethod
    async def verify_transaction(cls, db: AsyncSession, reference: str):
        """
        Calls Paystack Verify Endpoint to check the actual status of a transaction.
        Updates the local database with the result.
        """
        async with httpx.AsyncClient() as client:
            try:
                response = await client.get(
                    f"{cls.BASE_URL}/transaction/verify/{reference}",
                    headers=cls.HEADERS,
                )
                response.raise_for_status()
                data = response.json().get("data", {})
            except httpx.HTTPError as e:
                # If Paystack says 404 or error, we assume invalid
                raise HTTPException(
                    status_code=400, detail=f"Verification failed: {str(e)}"
                )

        paystack_status = data.get("status")

        stmt = select(Transaction).where(Transaction.reference == reference)
        result = await db.execute(stmt)
        txn = result.scalar_one_or_none()

        if txn:
            if txn.status != paystack_status:
                txn.status = paystack_status
                await db.commit()
                await db.refresh(txn)

        return txn
