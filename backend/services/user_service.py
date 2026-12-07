from datetime import datetime, timezone

from pymongo.errors import DuplicateKeyError

from backend.services.database import db
from backend.services.security import hash_password


def create_user(username: str, email: str, password: str):
    """Crée un compte utilisateur dans MongoDB."""

    username = username.strip()
    email = email.strip()

    if len(username) < 3:
        raise ValueError(
            "Le nom d'utilisateur doit contenir au moins 3 caractères."
        )

    if len(password) < 8:
        raise ValueError(
            "Le mot de passe doit contenir au moins 8 caractères."
        )

    user_document = {
        "username": username,
        "username_normalized": username.casefold(),

        "email": email,
        "email_normalized": email.casefold(),

        "password_hash": hash_password(password),

        "created_at": datetime.now(timezone.utc),

        "status": "active",
        "role": "user"
    }

    try:
        result = db.users.insert_one(user_document)

        return {
            "id": str(result.inserted_id),
            "username": username,
            "email": email,
            "status": "active"
        }

    except DuplicateKeyError:
        raise ValueError(
            "Ce nom d'utilisateur ou cette adresse e-mail est déjà utilisé."
        )