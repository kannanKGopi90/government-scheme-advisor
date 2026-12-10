from __future__ import annotations

import asyncio
import os

from app.core.config import get_settings
from app.core.security import hash_password
from app.database.session import AsyncSessionLocal
from app.domain.enums import UserRole
from app.repositories.profile_repo import ProfileRepository
from app.repositories.user_repo import UserRepository


async def seed_admin() -> None:
    settings = get_settings()
    email = os.getenv("ADMIN_EMAIL", "admin@schemeadvisor.in")
    password = os.getenv("ADMIN_PASSWORD")
    name = os.getenv("ADMIN_NAME", "System Administrator")

    if not password:
        if settings.ENVIRONMENT.lower() == "production":
            raise RuntimeError("ADMIN_PASSWORD must be explicitly set in production.")
        password = "Admin@12345"

    async with AsyncSessionLocal() as session:
        user_repo = UserRepository(session)
        profile_repo = ProfileRepository(session)

        user = await user_repo.get_by_email(email)
        if user is None:
            user = await user_repo.create_user(
                email=email,
                password_hash=hash_password(password),
                role=UserRole.ADMIN,
            )
            await profile_repo.upsert(user.id, {"name": name})
            await session.commit()
            print(f"Created admin user: {email}")
        elif user.role != UserRole.ADMIN:
            user.role = UserRole.ADMIN
            await session.commit()
            print(f"Promoted existing user to admin: {email}")
        else:
            print(f"Admin user already exists: {email} (password unchanged)")


if __name__ == "__main__":
    asyncio.run(seed_admin())
