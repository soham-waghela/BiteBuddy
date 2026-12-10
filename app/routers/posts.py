from fastapi import APIRouter, Depends, Form, Request, HTTPException
from fastapi.responses import RedirectResponse
from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select 
from sqlalchemy.orm import selectinload
from sqlalchemy.exc import IntegrityError

from app.database import get_db
from app.deps import require_user, get_current_user
from app.models import Post, User, Comment, Like
from app.schemas import PostForm, CommentForm
from app.templating import templates


router = APIRouter()

# AUTHORIZATION
async def get_owned_post(
    post_id: int,
    user: User,
    db: AsyncSession,
):
  post = await db.get(Post, post_id)
  if not post:
    raise HTTPException(status_code=404, detail="Recipe not found")
  if post.author_id != user.id:
    raise HTTPException(status_code=403, detail="You can only change your own recipes")

  return post

# CREATE POST 
@router.get("/posts/new", tags=["CREATE POST"])
async def new_post_page(request: Request, current_user: User = Depends(require_user)):
  return templates.TemplateResponse(request, "post_form.html", {"current_user": current_user})

@router.post("/posts/new", tags=["CREATE POST"])
async def create_post(
  request: Request,
  title: str = Form(""),
  food_type: str = Form("veg"),
  ingredients: str = Form(""),
  steps: str = Form(""),
  current_user: User = Depends(require_user),
  db: AsyncSession = Depends(get_db)
):
  is_veg = food_type == "veg"
  try:
    form = PostForm(
      title=title, 
      is_veg=is_veg, 
      ingredients=ingredients, 
      steps=steps)
  except ValidationError as e:
    errors = []
    for error in e.errors():
      message = error["msg"]
      if error["loc"]:
        message = f"{error['loc'][-1]}: {message}"
      errors.append(message)
    return templates.TemplateResponse(
      request,
      "post_form.html",
      {
        "current_user": current_user,
        "errors": errors,
        "title": title,
        "ingredients": ingredients,
        "steps": steps,
        "is_veg": is_veg,
      },
      status_code=400
    )
    
  post = Post(
    author_id=current_user.id, 
    title=form.title, 
    is_veg=form.is_veg, 
    ingredients=form.ingredients, 
    steps=form.steps
  ) 

  db.add(post)
  await  db.commit()
  await db.refresh(post)
  return RedirectResponse(url=f"/posts/{post.id}", status_code=303)

# VIEW POSTS
@router.get("/posts/{post_id}", tags=["VIEW POST"])
async def view_post(
  request: Request,
  post_id: int,
  current_user: User | None = Depends(get_current_user),
  db: AsyncSession = Depends(get_db)
):
  query=select(Post).where(Post.id == post_id).options(
    selectinload(Post.author),
    selectinload(Post.likes),
    selectinload(Post.comments).selectinload(Comment.user)
  )

  post = await db.scalar(query)
  if not post:
    raise HTTPException(status_code=404, detail="Recipe not found")

  comments = sorted(post.comments, key=lambda c: c.id)

  liked = current_user is not None and any(
    like.user_id == current_user.id for like in post.likes
  )
  
  return templates.TemplateResponse(
    request, "post_detail.html", {
      "current_user": current_user, 
      "post": post, 
      "liked": liked,
      "comments": comments
    }
  )

# EDIT POST
@router.get("/posts/{post_id}/edit", tags=["UPDATE POST"])
async def edit_post_page(
  request: Request,
  post_id: int,
  current_user: User = Depends(require_user),
  db: AsyncSession = Depends(get_db),
):
  post = await get_owned_post(post_id, current_user, db)
  return templates.TemplateResponse(
    request,
    "post_form.html",{
      "current_user": current_user,
      "page_title": "Edit recipe",
      "action": f"/posts/{post.id}/edit",
      "submit_label": "Save changes",
      "title": post.title,
      "is_veg": post.is_veg,
      "ingredients": post.ingredients,
      "steps": post.steps
    }
  )

@router.post("/posts/{post_id}/edit", tags=["UPDATE POST"])
async def update_post(
  request: Request,
  post_id: int,
  title: str = Form(""),
  food_type: str = Form("veg"),
  ingredients: str = Form(""),
  steps: str = Form(""),
  current_user: User = Depends(require_user),
  db: AsyncSession = Depends(get_db),
):
  post = await get_owned_post(post_id, current_user, db)
  is_veg = food_type == "veg"
  try:
    form = PostForm(
      title=title, 
      is_veg=is_veg, 
      ingredients=ingredients, 
      steps=steps
    )
  except ValidationError as e:
    errors = []
    for error in e.errors():
      message = error["msg"]
      if error["loc"]:
        message = f"{error['loc'][-1]}: {message}"
      errors.append(message)
    return templates.TemplateResponse(
      request,
      "post_form.html",
      {
        "current_user": current_user,
        "errors": errors,
        "page_title": "Edit recipe",
        "action": f"/posts/{post.id}/edit",
        "submit_label": "Save changes",
        "title": title,
        "is_veg": is_veg,
        "ingredients": ingredients,
        "steps": steps
      },
      status_code=400
    )

  post.title = form.title
  post.is_veg = form.is_veg
  post.ingredients = form.ingredients
  post.steps = form.steps

  await db.commit()
  return RedirectResponse(url=f"/posts/{post.id}", status_code=303)

# DELETE POST
@router.post("/posts/{post_id}/delete", tags=["DELETE POST"])
async def delete_post(
  post_id: int, 
  current_user: User = Depends(require_user), 
  db: AsyncSession = Depends(get_db)
):
  post = await get_owned_post(post_id, current_user, db)
  await db.delete(post)
  await db.commit()
  return RedirectResponse(url="/", status_code=303)

# LIKE POST
@router.post("/posts/{post_id}/like", tags=["INTERACTION WITH POST"])
async def toggle_like(
  post_id: int,
  current_user: User = Depends(require_user),
  db: AsyncSession = Depends(get_db),
):
  post = await db.get(Post, post_id)
  if not post:
    raise HTTPException(status_code=404, detail="Recipe not found")

  existing = await db.scalar(
    select(Like).where(Like.user_id == current_user.id, Like.post_id == post_id)
    )
  if existing:
    await db.delete(existing)
    await db.commit()
  else:
    db.add(Like(user_id=current_user.id, post_id=post_id))
    try:
      await db.commit()
    except IntegrityError:
      await db.rollback()

  return RedirectResponse(url=f"/posts/{post_id}", status_code=303)

# COMMENT POST
@router.post("/posts/{post_id}/comments", tags=["INTERACTION WITH POST"])
async def add_comment(
  post_id: int,
  body: str = Form(""),
  current_user: User = Depends(require_user),
  db: AsyncSession = Depends(get_db),
):
  post = await db.get(Post, post_id)

  if not post:
    raise HTTPException(status_code=404, detail="Recipe not found")
  
  try:
    form = CommentForm(body=body)
  except ValidationError:
    return RedirectResponse(
      url=f"/posts/{post_id}#comments", 
      status_code=303
    )

  comment = Comment(
    user_id=current_user.id, 
    post_id=post_id, 
    body=form.body
  )

  db.add(comment)
  await db.commit()

  return RedirectResponse(
    url=f"/posts/{post_id}#comments", 
    status_code=303
  )