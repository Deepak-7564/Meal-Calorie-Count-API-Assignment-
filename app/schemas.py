from pydantic import BaseModel, EmailStr, Field, field_validator
from typing import Optional


class RegisterRequest(BaseModel):
    """Registration payload. Minimal fields on purpose."""
    firstName: str = Field(min_length=1, max_length=100)
    lastName: str = Field(min_length=1, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)

    @field_validator("password")
    @classmethod
    def validatePassword(cls, v: str) -> str:
        # Simple rule of thumb: avoid all‑lower, all‑upper, only letters, or only numbers.
        if v.lower() == v or v.upper() == v or v.isalpha() or v.isnumeric():
            raise ValueError("Password must include a mix of characters")
        return v


class LoginRequest(BaseModel):
    """Login payload."""
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    """Access token returned after a successful login."""
    accessToken: str
    tokenType: str = "bearer"


class GetCaloriesRequest(BaseModel):
    """Dish name + servings. The endpoint is protected."""
    dishName: str = Field(min_length=2, max_length=200)
    servings: int = Field(ge=1, le=50)


class CaloriesResponse(BaseModel):
    """Return shape for the calories endpoint."""
    dishName: str
    servings: int
    caloriesPerServing: float
    totalCalories: float
    source: str
    matchName: Optional[str] = None


