from sqlalchemy import Column, Integer, String, ForeignKey, Uuid
from sqlalchemy.orm import relationship
from app.core.db import BaseModel


class Transaction(BaseModel):
    __tablename__ = "transactions"

    user_id = Column(Uuid(as_uuid=True), ForeignKey("users.id"), nullable=False)

    reference = Column(String, unique=True, index=True, nullable=False)
    amount = Column(Integer, nullable=False)
    status = Column(String, default="pending", nullable=False)
    paystack_authorization_url = Column(String, nullable=True)

    user = relationship("app.modules.auth.models.User", back_populates="transactions")
