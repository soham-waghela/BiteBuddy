from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
  model_config = SettingsConfigDict(
    env_file = '.env'
  )
  database_url: str
  secret_key: str
  algorithm: str = 'HS256'
  access_token_expire_minutes: int = 60
  spoonacular_api_key : str = ""

settings = Settings()