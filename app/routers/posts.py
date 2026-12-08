from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse
from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.deps import require_user
from app.models import Post, User
from app.schemas import PostForm
from app.templating import templates

router = APIRouter()

# CREATE POST 
@router.get("/posts/new")
async def new_post_page(request: Request, current_user: User = Depends(require_user)):
  return templates.TemplateResponse(request, "post_form.html", {"current_user": current_user})

@router.post("/posts/new")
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