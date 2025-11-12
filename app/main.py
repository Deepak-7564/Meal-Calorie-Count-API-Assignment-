"""Main FastAPI app: auth + a small calories endpoint.

The homepage serves a tiny HTML page for quick manual testing.
"""

from fastapi import FastAPI, Depends, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from pathlib import Path

from .config import getSettings
from .database import Base, engine, getDb
from .models import User
from .security import hashPassword, verifyPassword, createAccessToken, getCurrentUser
from .schemas import RegisterRequest, LoginRequest, TokenResponse, GetCaloriesRequest, CaloriesResponse
from .usda import getCaloriesForDish
from .rate_limit import checkRateLimit


settings = getSettings()
app = FastAPI(title=settings.appName)

# Allow all origins for convenience during local testing.
# Consider restricting this before deploying.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"]
    ,allow_headers=["*"]
)

# Resolve the templates folder in a cross‑platform way.
templates_dir = Path(__file__).resolve().parent / "templates"
templates = Jinja2Templates(directory=str(templates_dir))


# Create tables once on startup (simple demo setup)
Base.metadata.create_all(bind=engine)


@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@app.post("/auth/register")
def register(body: RegisterRequest, request: Request, db: Session = Depends(getDb)) -> dict:
    checkRateLimit(request, keySuffix="register")
    exists = db.query(User).filter(User.email == str(body.email)).first()
    if exists:
        raise HTTPException(status_code=409, detail="Email already registered")
    newUser = User(
        firstName=body.firstName.strip(),
        lastName=body.lastName.strip(),
        email=str(body.email).lower(),
        passwordHash=hashPassword(body.password),
    )
    db.add(newUser)
    db.commit()
    db.refresh(newUser)
    return {"id": newUser.id, "email": newUser.email, "firstName": newUser.firstName, "lastName": newUser.lastName}


@app.post("/auth/login", response_model=TokenResponse)
def login(body: LoginRequest, request: Request, db: Session = Depends(getDb)) -> TokenResponse:
    checkRateLimit(request, keySuffix="login")
    user = db.query(User).filter(User.email == str(body.email).lower()).first()
    if not user or not verifyPassword(body.password, user.passwordHash):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    token = createAccessToken({"sub": str(user.id)})
    return TokenResponse(accessToken=token)


@app.post("/get-calories", response_model=CaloriesResponse)
def getCalories(body: GetCaloriesRequest, request: Request, currentUser: User = Depends(getCurrentUser)) -> CaloriesResponse:
    checkRateLimit(request, keySuffix="get-calories")
    cps, matchName = getCaloriesForDish(body.dishName)
    total = cps * body.servings
    return CaloriesResponse(
        dishName=body.dishName,
        servings=body.servings,
        caloriesPerServing=round(cps, 2),
        totalCalories=round(total, 2),
        source="USDA FoodData Central" if not settings.useFakeUsda else "Sample Data",
        matchName=matchName,
    )


