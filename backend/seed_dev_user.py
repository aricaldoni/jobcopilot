import asyncio
from sqlalchemy import select
from app.database import AsyncSessionLocal
from app.models.user import User
from app.models.base_cv import BaseCV
from app.models.application import Application

async def seed():
    async with AsyncSessionLocal() as db:
        # Check if dev user already exists
        result = await db.execute(select(User).where(User.email == "dev@jobcopilot.local"))
        user = result.scalar_one_or_none()
        
        if not user:
            user = User(
                google_id="dev_mock_google_id",
                email="dev@jobcopilot.local",
                name="Dev User"
            )
            db.add(user)
            await db.commit()
            await db.refresh(user)
            print(f"Created new user.")
        else:
            print(f"User already exists.")
            
        print(f"DEV_USER_ID={user.id}")

if __name__ == "__main__":
    asyncio.run(seed())
