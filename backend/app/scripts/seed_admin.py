from __future__ import annotations

import asyncio
import os

from app.core.security import hash_password
from app.database.session import AsyncSessionLocal
from app.domain.enums import UserRole
from app.repositories.profile_repo import ProfileRepository
from app.repositories.user_repo import UserRepository


async def seed_admin() -> None:
    email = os.getenv("ADMIN_EMAIL", "admin@schemeadvisor.in")
    password = os.getenv("ADMIN_PASSWORD", "Admin@12345")
    name = os.getenv("ADMIN_NAME", "System Administrator")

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
        else:
            user.role = UserRole.ADMIN
            user.password_hash = hash_password(password)
            await session.commit()
            print(f"Updated existing user to admin: {email}")


if __name__ == "__main__":
    asyncio.run(seed_admin())
