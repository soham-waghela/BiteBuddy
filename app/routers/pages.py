import math
from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.deps import get_current_user
from app.models import Post, User
from app.templating import templates

router = APIRouter()

PAGE_SIZE = 9

@router.get("/")
async def home(
  request: Request,
  page: int = Query(1, ge=1),
  current_user: User | None = Depends(get_current_user),
  db: AsyncSession = Depends(get_db)

):
  total = await db.scalar(select(func.count()).select_from(Post))
  total_pages = max(1,math.ceil(total / PAGE_SIZE))

  if page > total_pages:
    page = total_pages

  query = (
    select(Post)
    .options(
      selectinload(Post.author),
      selectinload(Post.likes),
      selectinload(Post.comments),
    )
    .order_by(Post.id.desc())
    .limit(PAGE_SIZE)
    .offset((page - 1) * PAGE_SIZE)
  )
  posts = (await db.scalars(query)).all()

  return templates.TemplateResponse(
    request,
    "home.html",
    {
      "current_user": current_user,
      "posts": posts,
      "page": page,
      "total_pages": total_pages,
    },
  )

