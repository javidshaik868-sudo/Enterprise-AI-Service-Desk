from __future__ import annotations

import os

from pydantic import EmailStr, TypeAdapter, ValidationError

from backend.core.config import load_app_environment
from backend.core.security import hash_password
from database.connection import run_migrations
from database.repositories.service_desk import create_user, get_user_by_email


def main() -> None:
    load_app_environment()
    email = os.environ.get("INITIAL_ADMIN_EMAIL", "").strip()
    password = os.environ.get("INITIAL_ADMIN_PASSWORD", "")
    if not email or len(password) < 12 or not password.strip():
        raise SystemExit(
            "Set INITIAL_ADMIN_EMAIL and an INITIAL_ADMIN_PASSWORD of at least "
            "12 characters."
        )
    try:
        email = str(TypeAdapter(EmailStr).validate_python(email)).lower()
    except ValidationError:
        raise SystemExit("INITIAL_ADMIN_EMAIL must be a valid email address.") from None

    run_migrations()
    if get_user_by_email(email) is not None:
        raise SystemExit(f"An account already exists for {email}.")

    create_user(email, hash_password(password), "admin")
    print(f"Created administrator account for {email}.")


if __name__ == "__main__":
    main()
