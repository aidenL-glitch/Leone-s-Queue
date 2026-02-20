from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', extra='ignore')

    app_name: str = 'Barbershop Queue API'
    database_url: str = 'postgresql+psycopg2://postgres:postgres@db:5432/barbershop'
    jwt_secret: str = 'change-me'
    jwt_algorithm: str = 'HS256'
    access_token_minutes: int = 720

    twilio_account_sid: str = ''
    twilio_auth_token: str = ''
    twilio_from_number: str = ''
    review_link: str = 'https://example.com/review'

    webhook_secret: str = 'ghl-secret'
    public_queue_enabled_default: bool = True


settings = Settings()
