from .app import AppConfig


class Settings:
    app: AppConfig = AppConfig()


settings = Settings()
