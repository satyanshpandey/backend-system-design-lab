import argparse
import getpass

from sqlalchemy import select

from app.core.security import hash_password
from app.db import SessionLocal
from app.models import User


def create_admin(email: str) -> None:
    email = email.strip().lower()
    password = getpass.getpass("Admin password (12+ characters): ")
    if len(password) < 12:
        raise SystemExit("Password must contain at least 12 characters.")

    with SessionLocal.begin() as db:
        user = db.scalar(select(User).where(User.email == email))
        if user is None:
            user = User(email=email, password_hash=hash_password(password), role="admin")
            db.add(user)
        else:
            user.password_hash = hash_password(password)
            user.role = "admin"
            user.is_active = True
    print(f"Admin account ready for {email}")


def main() -> None:
    parser = argparse.ArgumentParser(description="ShopSphere administration commands")
    subparsers = parser.add_subparsers(dest="command", required=True)
    admin_parser = subparsers.add_parser("create-admin", help="Create or promote an admin account")
    admin_parser.add_argument("email")
    args = parser.parse_args()

    if args.command == "create-admin":
        create_admin(args.email)


if __name__ == "__main__":
    main()
