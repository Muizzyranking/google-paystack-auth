from sqlalchemy import Column, String
from sqlalchemy.orm import relationship
from app.core.db import BaseModel


class User(BaseModel):
    __tablename__ = "users"

    email = Column(String, unique=True, index=True, nullable=False)
    name = Column(String, nullable=True)
    google_id = Column(String, unique=True, index=True, nullable=False)
    profile_picture = Column(String, nullable=True)
    transactions = relationship(
        "app.modules.payment.models.Transaction", back_populates="user"
    )
