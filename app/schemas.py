from pydantic import BaseModel,ConfigDict, EmailStr,Field, field_validator, model_validator

class RegisterForm(BaseModel):
  username:str = Field(pattern=r"^[A-Za-z0-9_]+$", min_length=3, max_length=30)
  email:EmailStr
  password:str = Field(min_length=8, max_length=128)
  confirm_password:str 

  @field_validator("email")
  def lowercase_email(cls, value):
    return value.lower()

  @model_validator(mode="after")
  def password_match(self):
    if self.password != self.confirm_password:
      raise ValueError("Passwords do not match")
    return self

class LoginForm(BaseModel):
  email:EmailStr
  password:str = Field(min_length=1)

  @field_validator("email")
  def lowercase_email(cls, value):
    return value.lower()

class PostForm(BaseModel):
  model_config = ConfigDict(str_strip_whitespace=True)
  title:str = Field(min_length=3, max_length=150)
  is_veg:bool
  ingredients:str = Field(min_length=1, max_length=5000)
  steps:str = Field(min_length=1, max_length=10000)

class CommentForm(BaseModel):
  model_config = ConfigDict(str_strip_whitespace=True)
  body:str = Field(min_length=1, max_length=1000)
