from fastapi import Cookie, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.models import User
from app.security import decode_access_token

COOKIE_NAME = "access_token"

async def get_current_user(
    access_token: str = Cookie(default=None), 
    db: AsyncSession = Depends(get_db)
)-> User | None:
  if not access_token :
    return None

  user_id = decode_access_token(access_token)
  if user_id is None:
    return None

  return await db.get(User, user_id)

async def require_user(user = Depends(get_current_user)):
  if user is None:
    raise HTTPException(status_code=303, headers={"Location": "/login"})
  return user
  