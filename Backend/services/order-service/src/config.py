from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "Order Service"
    DATABASE_URL_ORDER: str
    JWT_SECRET_KEY: str
    JWT_EXPIRE_MINUTES: int = 60
    PRODUCT_SERVICE_URL: str = "http://host.docker.internal:8002"

    model_config = SettingsConfigDict(
        env_file="../.env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()