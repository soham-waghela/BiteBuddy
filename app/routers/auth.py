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
from app.config import settings
from app.deps import COOKIE_NAME, get_current_user
from app.schemas import LoginForm
from app.security import verify_password, create_access_token

router = APIRouter(tags=["Auth"])

# REGISTRATION
@router.get("/register")
async def register_page(request: Request, current_user: User | None = Depends(get_current_user)):
  if current_user:
      return RedirectResponse(url="/", status_code=303)
  return templates.TemplateResponse(request, "register.html",{"current_user": current_user})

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

# LOGIN
@router.get("/login")
async def login_page(request: Request, current_user: User | None = Depends(get_current_user)):
  if current_user:
    return RedirectResponse(url="/", status_code=303)
  return templates.TemplateResponse(request, "login.html", {"current_user": current_user})

@router.post("/login")
async def login(
  request: Request,
  email: str = Form(""),
  password: str = Form(""),
  db: AsyncSession = Depends(get_db)
):
  try:
    form = LoginForm(email=email, password=password)
  except ValidationError:
    return templates.TemplateResponse(
      request,
      "login.html",
      {"errors": ["Incorrect email or password"], "email": email},
      status_code=400
    )

  user = await db.scalar(select(User).where(User.email == form.email))
  if user is None or not verify_password(form.password, user.password_hash):
    return templates.TemplateResponse(
      request,
      "login.html",
      {"errors": ["Incorrect email or password"], "email": email},
      status_code=400
    )

  token = create_access_token(user.id)
  response = RedirectResponse(url="/", status_code=303)
  response.set_cookie(
    key=COOKIE_NAME,
    value=token,
    httponly=True,
    samesite="lax",
    max_age=settings.access_token_expire_minutes * 60
  )
  return response

# LOGOUT
@router.post("/logout")
async def logout():
  response = RedirectResponse(url="/", status_code=303)
  response.delete_cookie(COOKIE_NAME)
  return response
