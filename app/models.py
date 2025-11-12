from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import Integer, String, DateTime, func
from .database import Base


class User(Base):
    """Basic user record. Kept intentionally small."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    firstName: Mapped[str] = mapped_column(String(100), nullable=False)
    lastName: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    passwordHash: Mapped[str] = mapped_column(String(255), nullable=False)
    createdAt: Mapped[str] = mapped_column(DateTime(timezone=True), server_default=func.now())


