from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    DATABASE_URL: str
    JWT_SECRET: str
    SESSION_SECRET: str
    FRONTEND_URL: str
    BACKEND_URL: str
    GOOGLE_CLIENT_ID: str = ""
    GOOGLE_CLIENT_SECRET: str = ""
    GMAIL_TOKEN_ENCRYPTION_KEY: str = ""
    VIRUSTOTAL_API_KEY: str = ""
    GOOGLE_SAFE_BROWSING_API_KEY: str = ""
    ABUSEIPDB_API_KEY: str = ""
    IPINFO_API_KEY: str = ""
    GEMINI_API_KEY: str = ""
    DEMO_PUBLIC: bool = False

    model_config = SettingsConfigDict(env_file="../.env", env_file_encoding="utf-8", extra="ignore")

settings = Settings()
