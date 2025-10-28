from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    debug: bool
    database_url: str
    batch_size: int
    secret_key: str
    algorithm: str
    access_token_expire_minutes: int

    class Config:
        env_file = ".env"
        extra = "allow"


settings = Settings()
