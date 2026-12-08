from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.models import User
from app.schemas import RegisterForm
from app.security import hash_password
from app.templating import templates

router = APIRouter()

@router.get("/register")
async def register_page(request: Request):
  return templates.TemplateResponse(request, "register.html",{})

@router.post("/register")
async def register(
  request: Request,
  username: str = Form(""),
  email: str = Form(""),
  password: str = Form(""),
  confirm_password: str = Form(""),
  db: AsyncSession = Depends(get_db)
):
  try:
    form = RegisterForm(
      username=username, 
      email=email, 
      password=password, 
      confirm_password=confirm_password)
  except ValidationError as e:
    errors = []
    for error in e.errors():
      message = error["msg"]
      if error["loc"]:
        message = f"{error['loc'][-1]}: {message}"
      errors.append(message)
    return templates.TemplateResponse(
      request,
      "register.html",
      {"errors": errors, "username": username, "email": email},
      status_code=400
    )

  existing_username = await db.scalar(select(User).where(User.username == form.username))
  existing_email = await db.scalar(select(User).where(User.email == form.email))

  errors = []
  if existing_username:
    errors.append("Username is already taken")
  if existing_email:
    errors.append("Email is already registered")
  if errors:
    return templates.TemplateResponse(
      request,
      "register.html",
      {"errors": errors, "username": username, "email": email},
      status_code=400
    )

  user = User(
    username=form.username,
    email=form.email,
    password_hash=hash_password(form.password)
  )
  db.add(user)
  await db.commit()
  return RedirectResponse(url="/login", status_code=303)
    