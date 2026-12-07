import re

from fastapi import APIRouter, HTTPException, Depends, Request
from pydantic import BaseModel, EmailStr, Field, field_validator

from backend.services.user_service import create_user
from backend.services.database import db
from backend.services.security import verify_password
from backend.services.token_service import create_access_token
from backend.services.auth_service import get_current_user
from backend.services.rate_limiter import limiter


router = APIRouter(tags=["Utilisateurs"])


class RegisterRequest(BaseModel):
    username: str = Field(min_length=3, max_length=30)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)

    @field_validator("username")
    @classmethod
    def validate_username(cls, value):
        value = " ".join(value.split())

        if not re.fullmatch(r"[a-zA-Z0-9_-]+(?: [a-zA-Z0-9_-]+)*", value):
            raise ValueError(
                "Le nom doit contenir entre 3 et 30 caractères et ne peut pas contenir de caractères spéciaux."
            )

        if not 3 <= len(value) <= 30:
            raise ValueError("Le nom doit contenir entre 3 et 30 caractères.")
        return value


class LoginRequest(BaseModel):
    identifier: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=1, max_length=128)


@router.post("/register", status_code=201)
def register_user(data: RegisterRequest):
    try:
        user = create_user(
            username=data.username,
            email=str(data.email),
            password=data.password
        )

        return {
            "message": "Compte créé avec succès.",
            "user": user
        }

    except ValueError as error:
        raise HTTPException(
            status_code=409,
            detail=str(error)
        )


@router.post("/login")
@limiter.limit("3/3 minutes")
def login_user(request: Request, data: LoginRequest):

    identifier = data.identifier.strip().casefold()

    user = db.users.find_one({
        "$or": [
            {"username_normalized": identifier},
            {"email_normalized": identifier}
        ]
    })

    if not user or not verify_password(
        data.password,
        user["password_hash"]
    ):
        raise HTTPException(
            status_code=401,
            detail="Identifiant ou mot de passe incorrect."
        )

    if user.get("status") != "active":
        raise HTTPException(
            status_code=403,
            detail="Ce compte est désactivé."
        )

    token = create_access_token(str(user["_id"]))

    return {
        "message": "Connexion réussie.",
        "access_token": token,
        "token_type": "bearer",
        "expires_in": 1800,
        "user": {
            "id": str(user["_id"]),
            "username": user["username"],
            "email": user["email"]
        }
    }

@router.get("/me")
def get_my_profile(current_user: dict = Depends(get_current_user)):
    return {
        "message": "Identité vérifiée avec succès.",
        "user": {
            "id": str(current_user["_id"]),
            "username": current_user["username"],
            "email": current_user["email"],
            "status": current_user["status"],
            "role": current_user["role"]
        }
    }