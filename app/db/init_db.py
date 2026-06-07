import argparse
import getpass
import importlib

from sqlalchemy import select

from app.access.service import create_default_access_control
from app.db.base import Base
from app.db.session import SessionLocal, engine
from app.users.models import User
from app.users.schemas import UserCreate
from app.users.service import create_user

# Import model modules so SQLAlchemy metadata is complete.
import app.access.models  # noqa: F401
import app.users.models  # noqa: F401


def init_database() -> None:
    try:
        importlib.import_module("app.generated.models")
    except ModuleNotFoundError:
        pass
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        create_default_access_control(db)


def create_first_admin(email: str | None = None, password: str | None = None, full_name: str | None = "Administrator") -> bool:
    with SessionLocal() as db:
        existing = db.scalar(select(User).where(User.is_superuser.is_(True)))
        if existing:
            return False
        if not email:
            email = input("Admin email: ").strip()
        if not password:
            password = getpass.getpass("Admin password: ")
        create_user(db, UserCreate(email=email, password=password, full_name=full_name), is_superuser=True)
        return True


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--admin-email")
    parser.add_argument("--admin-password")
    parser.add_argument("--skip-admin", action="store_true")
    args = parser.parse_args()
    init_database()
    if not args.skip_admin:
        created = create_first_admin(args.admin_email, args.admin_password)
        print("First admin created." if created else "Admin user already exists; skipped.")
    else:
        print("Database initialized; admin creation skipped.")


if __name__ == "__main__":
    main()
